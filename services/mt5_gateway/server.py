"""Isolated MT5DemoGateway service enforcing all 6 Demo-Only and Ed25519 execution gates."""

from __future__ import annotations

import hmac
from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from pydantic import BaseModel

if TYPE_CHECKING:
    from fastapi import FastAPI

from app.core.crypto import verify_payload
from app.domain.enums import ExecutionMode, OrderStatus, Side
from app.domain.execution import OrderDTO, OrderFill, OrderRequest
from app.domain.risk import RiskApprovalToken
from services.mt5_gateway.bridge import SingleThreadMT5Bridge
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.demo_guard import DemoGuard, DemoGuardError, DemoGuardReport
from services.mt5_gateway.protocol import (
    TRADE_RETCODE_DONE,
    TRADE_RETCODE_DONE_PARTIAL,
    TRADE_RETCODE_PLACED,
    BrokerAccountFinancials,
    BrokerBar,
    BrokerDeal,
    BrokerPosition,
    BrokerSymbolSpec,
    BrokerTick,
    MT5ClientProtocol,
)
from services.mt5_gateway.reconciler import MT5Reconciler, ReconciliationReport
from services.mt5_gateway.replay_ledger import TokenReplayError, TokenReplayLedger


class MT5DemoGateway:
    """Sole runtime component authorized to hold demo credentials and invoke MT5 order_send()."""

    def __init__(
        self,
        *,
        settings: MT5GatewaySettings,
        client: MT5ClientProtocol,
        verify_public_key: Ed25519PublicKey,
        replay_ledger: TokenReplayLedger | None = None,
    ) -> None:
        self._settings = settings
        self._client = client
        self._public_key = verify_public_key
        self._guard = DemoGuard(settings)
        self._bridge = SingleThreadMT5Bridge()
        self._ledger = replay_ledger or TokenReplayLedger()
        self._started = False
        self._last_guard_report: DemoGuardReport | None = None

    @property
    def last_guard_report(self) -> DemoGuardReport | None:
        return self._last_guard_report

    @property
    def expected_margin_mode(self) -> str:
        return self._settings.expected_margin_mode

    def startup(self, *, symbol_specs_match: bool = True) -> DemoGuardReport:
        """Initialize MT5 terminal and execute mandatory 6-point Demo-Only handshake."""
        ok = self._bridge.run(self._client.initialize)
        if not ok:
            raise DemoGuardError("MT5 initialize() returned False")
        account = self._bridge.run(self._client.get_account_snapshot)
        try:
            report = self._guard.assert_demo(account, symbol_specs_match=symbol_specs_match)
        except DemoGuardError:
            self._bridge.run(self._client.shutdown)
            raise
        self._last_guard_report = report
        self._started = True
        return report

    def shutdown(self) -> None:
        if self._started:
            self._bridge.run(self._client.shutdown)
            self._started = False
        self._bridge.close()

    def reconcile(self, *, known_tickets: set[str]) -> ReconciliationReport:
        positions = self._bridge.run(self._client.list_positions)
        return MT5Reconciler.reconcile(broker_positions=positions, known_tickets=known_tickets)

    def get_account_financials(self) -> BrokerAccountFinancials:
        if not self._started:
            raise DemoGuardError("MT5DemoGateway is not started")
        account = self._bridge.run(self._client.get_account_snapshot)
        guard_report = self._guard.verify(account)
        self._last_guard_report = guard_report
        if not guard_report.passed:
            self._bridge.run(self._client.shutdown)
            self._started = False
            raise DemoGuardError(f"DemoGuard failed: {'; '.join(guard_report.failure_reasons)}")
        return self._bridge.run(self._client.get_account_financials)

    def list_recent_deals(self, since_utc: datetime) -> list[BrokerDeal]:
        if not self._started:
            raise DemoGuardError("MT5DemoGateway is not started")
        return self._bridge.run(lambda: self._client.list_recent_deals(since_utc))

    def list_positions(self) -> list[BrokerPosition]:
        if not self._started:
            raise DemoGuardError("MT5DemoGateway is not started")
        account = self._bridge.run(self._client.get_account_snapshot)
        guard_report = self._guard.verify(account)
        self._last_guard_report = guard_report
        if not guard_report.passed:
            self._bridge.run(self._client.shutdown)
            self._started = False
            raise DemoGuardError(f"DemoGuard failed: {'; '.join(guard_report.failure_reasons)}")
        return self._bridge.run(self._client.list_positions)

    def get_symbol_spec(self, symbol: str) -> BrokerSymbolSpec | None:
        if not self._started:
            raise DemoGuardError("MT5DemoGateway is not started")
        account = self._bridge.run(self._client.get_account_snapshot)
        guard_report = self._guard.verify(account)
        self._last_guard_report = guard_report
        if not guard_report.passed:
            self._bridge.run(self._client.shutdown)
            self._started = False
            raise DemoGuardError(f"DemoGuard failed: {'; '.join(guard_report.failure_reasons)}")
        return self._bridge.run(lambda: self._client.get_symbol_spec(symbol))

    def close_position_ticket(
        self,
        *,
        ticket: str,
        symbol: str,
        side: str,
        volume_lots: Decimal,
        price: Decimal,
        reason: str = "manual_close",
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None]:
        """Close-only risk-reducing broker close gated by DemoGuard and OS sentinel."""
        from uuid import uuid4

        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        order_id = uuid4()
        order_side = Side.BUY if side == "BUY" else Side.SELL

        def status_order(st: OrderStatus, retcode: int | None = None) -> OrderDTO:
            return OrderDTO(
                order_id=order_id,
                client_order_id=f"CLS-{ticket[:12]}",
                correlation_id=uuid4(),
                execution_mode=ExecutionMode.DEMO_MT5,
                symbol=symbol,
                side=order_side,
                volume_lots=volume_lots,
                status=st,
                broker_retcode=retcode,
                updated_at_utc=now,
            )

        if not self._started or self._settings.kill_switch_sentinel_path.exists():
            return status_order(OrderStatus.GATEWAY_REJECTED), None
        account = self._bridge.run(self._client.get_account_snapshot)
        guard_report = self._guard.verify(account)
        self._last_guard_report = guard_report
        if not guard_report.passed:
            self._bridge.run(self._client.shutdown)
            self._started = False
            return status_order(OrderStatus.GATEWAY_REJECTED), None
        try:
            res = self._bridge.run(
                lambda: self._client.close_position(
                    ticket=ticket,
                    symbol=symbol,
                    side=side,
                    volume_lots=volume_lots,
                    price=price,
                    magic=self._settings.magic_number,
                    comment=f"AIFX-CLS:{reason[:12]}",
                )
            )
        except TimeoutError:
            return status_order(OrderStatus.UNKNOWN_RECONCILING), None

        if res.retcode == TRADE_RETCODE_DONE and res.deal_ticket and res.fill_price:
            fill = OrderFill(
                order_id=order_id,
                execution_mode=ExecutionMode.DEMO_MT5,
                broker_deal_ticket=res.deal_ticket,
                fill_price=res.fill_price,
                fill_lot=volume_lots,
                filled_at_utc=now,
            )
            return status_order(OrderStatus.FILLED, res.retcode), fill
        return status_order(OrderStatus.BROKER_REJECTED, res.retcode), None

    def get_tick(self, symbol: str) -> BrokerTick | None:
        """Fetch latest quote tick for `symbol` (read-only, demo-guard gated)."""
        if not self._started:
            raise DemoGuardError("MT5DemoGateway is not started")
        account = self._bridge.run(self._client.get_account_snapshot)
        guard_report = self._guard.verify(account)
        self._last_guard_report = guard_report
        if not guard_report.passed:
            self._bridge.run(self._client.shutdown)
            self._started = False
            reasons = "; ".join(guard_report.failure_reasons)
            raise DemoGuardError(f"DemoGuard check failed: {reasons}")
        return self._bridge.run(lambda: self._client.get_tick(symbol))

    def get_rates(self, symbol: str, timeframe: str, count: int) -> list[BrokerBar]:
        """Fetch completed historical Bid OHLC bars for `symbol` (read-only, demo-guard gated)."""
        if not self._started:
            raise DemoGuardError("MT5DemoGateway is not started")
        account = self._bridge.run(self._client.get_account_snapshot)
        guard_report = self._guard.verify(account)
        self._last_guard_report = guard_report
        if not guard_report.passed:
            self._bridge.run(self._client.shutdown)
            self._started = False
            reasons = "; ".join(guard_report.failure_reasons)
            raise DemoGuardError(f"DemoGuard check failed: {reasons}")
        return self._bridge.run(lambda: self._client.get_rates(symbol, timeframe, count))

    def execute_order(
        self,
        *,
        request: OrderRequest,
        token: RiskApprovalToken,
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None]:
        """Pre-flight check -> Ed25519 verify -> replay reserve -> order_check -> order_send."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)

        def status_order(status: OrderStatus, retcode: int | None = None) -> OrderDTO:
            return OrderDTO(
                order_id=request.order_id,
                client_order_id=request.client_order_id,
                correlation_id=request.correlation_id,
                execution_mode=ExecutionMode.DEMO_MT5,
                symbol=request.symbol,
                side=request.side,
                volume_lots=request.volume_lots,
                status=status,
                broker_retcode=retcode,
                updated_at_utc=now,
            )

        if not self._started:
            return status_order(OrderStatus.GATEWAY_REJECTED), None

        # 1. OS sentinel check (fail-closed)
        if self._settings.kill_switch_sentinel_path.exists():
            return status_order(OrderStatus.GATEWAY_REJECTED), None

        # 2. Re-assert DEMO mode per order
        account = self._bridge.run(self._client.get_account_snapshot)
        guard_report = self._guard.verify(account)
        self._last_guard_report = guard_report
        if not guard_report.passed:
            self._bridge.run(self._client.shutdown)
            self._started = False
            return status_order(OrderStatus.GATEWAY_REJECTED), None

        # 3. Mode & TTL <= 5s check
        if token.execution_mode != ExecutionMode.DEMO_MT5:
            return status_order(OrderStatus.GATEWAY_REJECTED), None
        if token.expires_at_utc.astimezone(UTC) < now:
            return status_order(OrderStatus.EXPIRED), None

        # 4. Canonical Ed25519 signature verification
        canonical = {
            "token_id": str(token.token_id),
            "decision_id": str(request.risk_decision_id),
            "proposal_id": str(token.proposal_id),
            "evaluation_id": str(token.evaluation_id),
            "idempotency_key": token.idempotency_key,
            "correlation_id": str(request.correlation_id),
            "execution_mode": request.execution_mode.value,
            "account_login": str(account.login),
            "symbol": request.symbol,
            "side": request.side.value,
            "approved_volume_lots": str(request.volume_lots),
            "entry_ref_price": str(request.entry_ref_price),
            "stop_loss": str(request.stop_loss),
            "take_profit": str(request.take_profit),
            "max_slippage_pips": str(request.max_slippage_pips),
            "policy_version": token.policy_version,
            "issued_at_utc": token.issued_at_utc.isoformat(),
            "expires_at_utc": token.expires_at_utc.isoformat(),
        }
        if not verify_payload(self._public_key, canonical, token.signature_b64):
            return status_order(OrderStatus.GATEWAY_REJECTED), None

        # 5. Atomic replay reservation BEFORE order_send
        try:
            self._ledger.reserve(
                token_id=str(token.token_id),
                idempotency_key=token.idempotency_key,
            )
        except TokenReplayError:
            return status_order(OrderStatus.GATEWAY_REJECTED), None

        # 6. Pre-order broker check
        check_ok = self._bridge.run(
            lambda: self._client.order_check(
                symbol=request.symbol,
                side=request.side.value,
                volume_lots=request.volume_lots,
                price=request.entry_ref_price,
                stop_loss=request.stop_loss,
                take_profit=request.take_profit,
            )
        )
        if not check_ok:
            return status_order(OrderStatus.BROKER_REJECTED), None

        # 7. Send order — NEVER blind-retry on timeout -> UNKNOWN_RECONCILING
        comment = f"AIFX:{request.client_order_id[:20]}"
        try:
            result = self._bridge.run(
                lambda: self._client.order_send(
                    symbol=request.symbol,
                    side=request.side.value,
                    volume_lots=request.volume_lots,
                    price=request.entry_ref_price,
                    stop_loss=request.stop_loss,
                    take_profit=request.take_profit,
                    magic=self._settings.magic_number,
                    comment=comment,
                )
            )
        except TimeoutError:
            return status_order(OrderStatus.UNKNOWN_RECONCILING), None

        if result.retcode == TRADE_RETCODE_DONE and result.deal_ticket and result.fill_price:
            fill = OrderFill(
                order_id=request.order_id,
                execution_mode=ExecutionMode.DEMO_MT5,
                broker_deal_ticket=result.deal_ticket,
                broker_position_ticket=result.position_ticket or result.order_ticket,
                fill_price=result.fill_price,
                fill_lot=request.volume_lots,
                filled_at_utc=now,
            )
            return status_order(OrderStatus.FILLED, result.retcode), fill
        if result.retcode == TRADE_RETCODE_DONE_PARTIAL:
            return status_order(OrderStatus.PARTIALLY_FILLED, result.retcode), None
        if result.retcode == TRADE_RETCODE_PLACED:
            return status_order(OrderStatus.ACCEPTED_PENDING, result.retcode), None
        return status_order(OrderStatus.BROKER_REJECTED, result.retcode), None


class _ExecutePayload(BaseModel):
    request: OrderRequest
    token: RiskApprovalToken


class _ClosePayload(BaseModel):
    symbol: str
    side: str
    volume_lots: Decimal
    price: Decimal
    reason: str = "manual_close"


def create_gateway_app(
    gateway: MT5DemoGateway,
    *,
    execution_enabled: bool = False,
    ipc_auth_token: str | None = None,
) -> FastAPI:
    """Create the loopback-only FastAPI app for Trust Zone 4.

    Execution endpoints are NOT registered unless `execution_enabled=True` AND
    a non-empty `ipc_auth_token` is supplied.
    """
    from fastapi import FastAPI, Header, HTTPException, Query, status

    app = FastAPI(title="MT5 Demo Gateway", version="0.1.0")
    allowed_tf = {"M1", "M5", "M15", "H1", "H4", "D1"}

    def _require_ipc_auth(x_gateway_auth: str | None) -> None:
        if (
            not ipc_auth_token
            or not x_gateway_auth
            or not hmac.compare_digest(x_gateway_auth, ipc_auth_token)
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid IPC auth token"
            )

    @app.get("/v1/health")
    def health() -> dict[str, object]:
        report = gateway.last_guard_report
        return {
            "status": "ok" if report and report.passed else "not_ready",
            "mode": "DEMO_MT5",
            "account_login_masked": report.account_login_masked if report else None,
            "margin_mode": gateway.expected_margin_mode,
            "checks": [
                {"check": name, "passed": passed}
                for name, passed in (report.checks.items() if report else ())
            ],
            "failure_reasons": report.failure_reasons if report else [],
        }

    @app.get("/v1/market/tick")
    def market_tick(symbol: str = Query(..., min_length=1, max_length=20)) -> dict[str, object]:
        try:
            tick = gateway.get_tick(symbol)
        except DemoGuardError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
            ) from exc
        if tick is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail=f"No tick available for {symbol}"
            )
        return {
            "symbol": tick.symbol,
            "bid": str(tick.bid),
            "ask": str(tick.ask),
            "ts_utc": tick.ts_utc.isoformat(),
        }

    @app.get("/v1/market/rates")
    def market_rates(
        symbol: str = Query(..., min_length=1, max_length=20),
        timeframe: str = Query(default="M15"),
        count: int = Query(default=250, ge=1, le=1000),
    ) -> list[dict[str, object]]:
        if timeframe not in allowed_tf:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unsupported timeframe: {timeframe}",
            )
        try:
            bars = gateway.get_rates(symbol, timeframe, count)
        except DemoGuardError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
            ) from exc
        return [
            {
                "symbol": bar.symbol,
                "timeframe": bar.timeframe,
                "open_time_utc": bar.open_time_utc.isoformat(),
                "open": str(bar.open),
                "high": str(bar.high),
                "low": str(bar.low),
                "close": str(bar.close),
                "tick_volume": bar.tick_volume,
                "spread_pts": bar.spread_pts,
            }
            for bar in bars
        ]

    if execution_enabled and ipc_auth_token:

        @app.get("/v1/account")
        def get_account(
            x_gateway_auth: str | None = Header(default=None, alias="X-Gateway-Auth"),
        ) -> dict[str, object]:
            _require_ipc_auth(x_gateway_auth)
            fin = gateway.get_account_financials()
            return {
                "balance": str(fin.balance),
                "equity": str(fin.equity),
                "margin": str(fin.margin),
                "free_margin": str(fin.free_margin),
                "margin_level": str(fin.margin_level) if fin.margin_level is not None else None,
                "currency": fin.currency,
                "leverage": fin.leverage,
                "account_login": fin.account_login,
            }

        @app.get("/v1/positions")
        def get_positions(
            x_gateway_auth: str | None = Header(default=None, alias="X-Gateway-Auth"),
        ) -> list[dict[str, object]]:
            _require_ipc_auth(x_gateway_auth)
            positions = gateway.list_positions()
            return [
                {
                    "ticket": p.ticket,
                    "symbol": p.symbol,
                    "side": p.side,
                    "volume_lots": str(p.volume_lots),
                    "entry_price": str(p.entry_price),
                }
                for p in positions
            ]

        @app.get("/v1/deals")
        def get_deals(
            since_utc: str | None = Query(default=None),
            x_gateway_auth: str | None = Header(default=None, alias="X-Gateway-Auth"),
        ) -> list[dict[str, object]]:
            from datetime import timedelta

            _require_ipc_auth(x_gateway_auth)
            cutoff = (
                datetime.fromisoformat(since_utc).astimezone(UTC)
                if since_utc
                else datetime.now(UTC) - timedelta(hours=24)
            )
            deals = gateway.list_recent_deals(cutoff)
            return [
                {
                    "deal_ticket": d.deal_ticket,
                    "order_ticket": d.order_ticket,
                    "position_ticket": d.position_ticket,
                    "symbol": d.symbol,
                    "side": d.side,
                    "volume_lots": str(d.volume_lots),
                    "price": str(d.price),
                    "profit": str(d.profit),
                    "commission": str(d.commission),
                    "swap": str(d.swap),
                    "time_utc": d.time_utc.isoformat(),
                }
                for d in deals
            ]

        @app.get("/v1/symbol-spec")
        def get_symbol_spec(
            symbol: str = Query(..., pattern=r"^[A-Za-z0-9._-]{3,16}$"),
            x_gateway_auth: str | None = Header(default=None, alias="X-Gateway-Auth"),
        ) -> dict[str, object]:
            _require_ipc_auth(x_gateway_auth)
            spec = gateway.get_symbol_spec(symbol)
            if spec is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Symbol spec not found for {symbol}",
                )
            return {
                "symbol": spec.symbol,
                "point": str(spec.point),
                "digits": spec.digits,
                "contract_size": str(spec.contract_size),
                "volume_min": str(spec.volume_min),
                "volume_max": str(spec.volume_max),
                "volume_step": str(spec.volume_step),
                "stops_level": spec.stops_level,
            }

        @app.post("/v1/orders/execute")
        def execute_order(
            body: _ExecutePayload,
            x_gateway_auth: str | None = Header(default=None, alias="X-Gateway-Auth"),
        ) -> dict[str, object]:
            _require_ipc_auth(x_gateway_auth)
            order, fill = gateway.execute_order(request=body.request, token=body.token)
            return {
                "order": order.model_dump(mode="json"),
                "fill": fill.model_dump(mode="json") if fill is not None else None,
            }

        @app.post("/v1/positions/{ticket}/close")
        def close_position(
            ticket: str,
            body: _ClosePayload,
            x_gateway_auth: str | None = Header(default=None, alias="X-Gateway-Auth"),
        ) -> dict[str, object]:
            _require_ipc_auth(x_gateway_auth)
            order, fill = gateway.close_position_ticket(
                ticket=ticket,
                symbol=body.symbol,
                side=body.side,
                volume_lots=body.volume_lots,
                price=body.price,
                reason=body.reason,
            )
            return {
                "order": order.model_dump(mode="json"),
                "fill": fill.model_dump(mode="json") if fill is not None else None,
            }

    return app
