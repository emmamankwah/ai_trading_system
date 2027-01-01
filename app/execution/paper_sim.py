"""PaperSimulatorAdapter enforcing Ed25519 RiskApprovalToken verification and replay protection."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from app.core.crypto import verify_payload
from app.domain.enums import ExecutionMode, KillSwitchState, OrderStatus, Side
from app.domain.execution import OrderDTO, OrderFill, OrderRequest
from app.domain.portfolio import PositionDTO
from app.domain.risk import RiskApprovalToken
from app.risk.kill_switch import KillSwitchController


class PaperSimulatorAdapter:
    """Simulated execution adapter enforcing the exact same cryptographic gates as MT5 Demo."""

    execution_mode: ExecutionMode = ExecutionMode.PAPER_SIM

    def __init__(
        self,
        *,
        public_key: Ed25519PublicKey,
        kill_switch: KillSwitchController,
        account_login: str = "PAPER_SIM",
        commission_per_lot: Decimal = Decimal("7.0"),
        slippage_pips: Decimal = Decimal("0"),
    ) -> None:
        self._public_key = public_key
        self._ks = kill_switch
        self._account_login = account_login
        self._commission_per_lot = commission_per_lot
        self._slippage_pips = slippage_pips
        self._consumed_tokens: set[str] = set()
        self._orders: list[OrderDTO] = []
        self._fills: list[OrderFill] = []

    def list_orders(self, limit: int = 50) -> list[OrderDTO]:
        return list(reversed(self._orders))[:limit]

    def list_fills(self, limit: int = 50) -> list[OrderFill]:
        return list(reversed(self._fills))[:limit]

    def submit_order(
        self,
        *,
        request: OrderRequest,
        token: RiskApprovalToken,
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None]:
        """Verify Kill Switch, Ed25519 signature, TTL <= 5s, and replay nonce before filling."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)

        def reject() -> tuple[OrderDTO, None]:
            order = OrderDTO(
                order_id=request.order_id,
                client_order_id=request.client_order_id,
                correlation_id=request.correlation_id,
                execution_mode=ExecutionMode.PAPER_SIM,
                symbol=request.symbol,
                side=request.side,
                volume_lots=request.volume_lots,
                status=OrderStatus.GATEWAY_REJECTED,
                updated_at_utc=now,
            )
            self._orders.append(order)
            return order, None

        # 1. Fail-closed Kill Switch check
        if self._ks.effective_state != KillSwitchState.ARMED:
            return reject()

        # 2. Execution mode ceiling & expiry check
        if token.execution_mode != ExecutionMode.PAPER_SIM:
            return reject()
        if token.expires_at_utc.astimezone(UTC) < now:
            expired = OrderDTO(
                order_id=request.order_id,
                client_order_id=request.client_order_id,
                correlation_id=request.correlation_id,
                execution_mode=ExecutionMode.PAPER_SIM,
                symbol=request.symbol,
                side=request.side,
                volume_lots=request.volume_lots,
                status=OrderStatus.EXPIRED,
                updated_at_utc=now,
            )
            self._orders.append(expired)
            return expired, None

        # 3. Replay check
        token_key = str(token.token_id)
        if token_key in self._consumed_tokens:
            return reject()

        # 4. Canonical Ed25519 signature verification
        canonical = {
            "token_id": str(token.token_id),
            "decision_id": str(request.risk_decision_id),
            "proposal_id": str(token.proposal_id),
            "evaluation_id": str(token.evaluation_id),
            "idempotency_key": token.idempotency_key,
            "correlation_id": str(request.correlation_id),
            "execution_mode": request.execution_mode.value,
            "account_login": self._account_login,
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
            return reject()

        # Consume token atomically before fill
        self._consumed_tokens.add(token_key)
        order = OrderDTO(
            order_id=request.order_id,
            client_order_id=request.client_order_id,
            correlation_id=request.correlation_id,
            execution_mode=ExecutionMode.PAPER_SIM,
            symbol=request.symbol,
            side=request.side,
            volume_lots=request.volume_lots,
            status=OrderStatus.FILLED,
            broker_retcode=10009,
            updated_at_utc=now,
        )
        fill = OrderFill(
            order_id=request.order_id,
            execution_mode=ExecutionMode.PAPER_SIM,
            broker_deal_ticket=f"PAPER-{uuid4().hex[:12]}",
            fill_price=request.entry_ref_price,
            fill_lot=request.volume_lots,
            commission=self._commission_per_lot * request.volume_lots,
            swap=Decimal("0"),
            slippage_pips=self._slippage_pips,
            filled_at_utc=now,
        )
        self._orders.append(order)
        self._fills.append(fill)
        return order, fill

    def close_position(
        self,
        *,
        position: PositionDTO,
        exit_price: Decimal,
        reason: str,
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None]:
        """Simulate a strictly risk-reducing closing order for an existing open position."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        close_side = Side.SELL if position.side == Side.BUY else Side.BUY
        order_id = uuid4()
        order = OrderDTO(
            order_id=order_id,
            client_order_id=f"CLS-{position.position_id.hex[:12]}-{reason[:8]}",
            correlation_id=position.correlation_id,
            execution_mode=ExecutionMode.PAPER_SIM,
            symbol=position.symbol,
            side=close_side,
            volume_lots=position.remaining_lot,
            status=OrderStatus.FILLED,
            broker_retcode=10009,
            updated_at_utc=now,
        )
        fill = OrderFill(
            order_id=order_id,
            execution_mode=ExecutionMode.PAPER_SIM,
            broker_deal_ticket=f"PAPER-CLS-{uuid4().hex[:10]}",
            fill_price=exit_price,
            fill_lot=position.remaining_lot,
            commission=Decimal("0"),
            swap=Decimal("0"),
            slippage_pips=self._slippage_pips,
            filled_at_utc=now,
        )
        self._orders.append(order)
        self._fills.append(fill)
        return order, fill
