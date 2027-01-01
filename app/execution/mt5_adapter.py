"""Loopback HTTP client adapter targeting isolated Windows `services/mt5_gateway`."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import httpx

from app.domain.enums import ExecutionMode, OrderStatus, Side
from app.domain.execution import OrderDTO, OrderFill, OrderRequest
from app.domain.portfolio import PositionDTO
from app.domain.risk import RiskApprovalToken


class MT5DemoAdapter:
    """ExecutionAdapter calling isolated MT5 Demo Gateway over authenticated loopback IPC."""

    execution_mode: ExecutionMode = ExecutionMode.DEMO_MT5

    def __init__(
        self,
        *,
        gateway_url: str = "http://127.0.0.1:8787",
        ipc_auth_token: str,
        timeout_seconds: float = 3.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        if not (
            gateway_url.startswith("http://127.0.0.1")
            or gateway_url.startswith("http://localhost")
            or gateway_url.startswith("http://[::1]")
        ):
            raise ValueError("MT5DemoAdapter gateway_url must be loopback")
        self._url = gateway_url.rstrip("/")
        self._headers = {"X-Gateway-Auth": ipc_auth_token}
        self._timeout = timeout_seconds
        self._client = http_client
        self._orders: list[OrderDTO] = []
        self._fills: list[OrderFill] = []

    def list_orders(self, limit: int = 50) -> list[OrderDTO]:
        return list(reversed(self._orders))[:limit]

    def list_fills(self, limit: int = 50) -> list[OrderFill]:
        return list(reversed(self._fills))[:limit]

    def _get(self, path: str, params: dict[str, str | int] | None = None) -> httpx.Response:
        if self._client is not None:
            return self._client.get(
                f"{self._url}{path}",
                params=params,
                headers=self._headers,
                timeout=self._timeout,
            )
        with httpx.Client(timeout=self._timeout) as client:
            return client.get(f"{self._url}{path}", params=params, headers=self._headers)

    def get_health(self) -> dict[str, object]:
        resp = self._get("/v1/health")
        resp.raise_for_status()
        data = resp.json()
        return dict(data) if isinstance(data, dict) else {}

    def get_account(self) -> dict[str, object]:
        resp = self._get("/v1/account")
        resp.raise_for_status()
        data = resp.json()
        return dict(data) if isinstance(data, dict) else {}

    def list_positions(self) -> list[dict[str, object]]:
        resp = self._get("/v1/positions")
        resp.raise_for_status()
        data = resp.json()
        return [dict(item) for item in data] if isinstance(data, list) else []

    def list_recent_deals(self, since_utc: datetime | None = None) -> list[dict[str, object]]:
        params: dict[str, str | int] | None = (
            {"since_utc": since_utc.astimezone(UTC).isoformat()}
            if since_utc is not None
            else None
        )
        resp = self._get("/v1/deals", params=params)
        resp.raise_for_status()
        data = resp.json()
        return [dict(item) for item in data] if isinstance(data, list) else []

    def get_symbol_spec(self, symbol: str) -> dict[str, object] | None:
        resp = self._get("/v1/symbol-spec", params={"symbol": symbol})
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        data = resp.json()
        return dict(data) if isinstance(data, dict) else None

    def get_tick(self, symbol: str) -> dict[str, object] | None:
        resp = self._get("/v1/market/tick", params={"symbol": symbol})
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        data = resp.json()
        return dict(data) if isinstance(data, dict) else None

    def get_rates(self, symbol: str, timeframe: str, count: int) -> list[dict[str, object]]:
        resp = self._get(
            "/v1/market/rates",
            params={"symbol": symbol, "timeframe": timeframe, "count": count},
        )
        resp.raise_for_status()
        data = resp.json()
        return [dict(item) for item in data] if isinstance(data, list) else []

    def _post(self, path: str, payload: dict[str, object]) -> httpx.Response:
        if self._client is not None:
            return self._client.post(
                f"{self._url}{path}",
                json=payload,
                headers=self._headers,
                timeout=self._timeout,
            )
        with httpx.Client(timeout=self._timeout) as client:
            return client.post(f"{self._url}{path}", json=payload, headers=self._headers)

    def submit_order(
        self,
        *,
        request: OrderRequest,
        token: RiskApprovalToken,
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None]:
        """Submit order with strict timeout; NEVER blind-retry -> UNKNOWN_RECONCILING."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        try:
            resp = self._post(
                "/v1/orders/execute",
                {
                    "request": request.model_dump(mode="json"),
                    "token": token.model_dump(mode="json"),
                },
            )
        except (httpx.TimeoutException, httpx.TransportError):
            unknown = OrderDTO(
                order_id=request.order_id,
                client_order_id=request.client_order_id,
                correlation_id=request.correlation_id,
                execution_mode=ExecutionMode.DEMO_MT5,
                symbol=request.symbol,
                side=request.side,
                volume_lots=request.volume_lots,
                status=OrderStatus.UNKNOWN_RECONCILING,
                updated_at_utc=now,
            )
            self._orders.append(unknown)
            return unknown, None

        if resp.status_code != 200:
            rejected = OrderDTO(
                order_id=request.order_id,
                client_order_id=request.client_order_id,
                correlation_id=request.correlation_id,
                execution_mode=ExecutionMode.DEMO_MT5,
                symbol=request.symbol,
                side=request.side,
                volume_lots=request.volume_lots,
                status=OrderStatus.GATEWAY_REJECTED,
                updated_at_utc=now,
            )
            self._orders.append(rejected)
            return rejected, None

        data = resp.json()
        order = OrderDTO.model_validate(data["order"])
        fill = OrderFill.model_validate(data["fill"]) if data.get("fill") is not None else None
        self._orders.append(order)
        if fill is not None:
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
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        close_side = Side.SELL if position.side == Side.BUY else Side.BUY
        ticket = position.broker_position_ticket or str(position.position_id)
        try:
            resp = self._post(
                f"/v1/positions/{ticket}/close",
                {
                    "symbol": position.symbol,
                    "side": close_side.value,
                    "volume_lots": str(position.remaining_lot),
                    "price": str(exit_price),
                    "reason": reason,
                },
            )
        except (httpx.TimeoutException, httpx.TransportError):
            unknown = OrderDTO(
                order_id=uuid4(),
                client_order_id=f"CLS-{position.position_id.hex[:12]}",
                correlation_id=position.correlation_id,
                execution_mode=ExecutionMode.DEMO_MT5,
                symbol=position.symbol,
                side=close_side,
                volume_lots=position.remaining_lot,
                status=OrderStatus.UNKNOWN_RECONCILING,
                updated_at_utc=now,
            )
            self._orders.append(unknown)
            return unknown, None

        if resp.status_code != 200:
            rejected = OrderDTO(
                order_id=uuid4(),
                client_order_id=f"CLS-{position.position_id.hex[:12]}",
                correlation_id=position.correlation_id,
                execution_mode=ExecutionMode.DEMO_MT5,
                symbol=position.symbol,
                side=close_side,
                volume_lots=position.remaining_lot,
                status=OrderStatus.GATEWAY_REJECTED,
                updated_at_utc=now,
            )
            self._orders.append(rejected)
            return rejected, None

        data = resp.json()
        order = OrderDTO.model_validate(data["order"])
        fill = OrderFill.model_validate(data["fill"]) if data.get("fill") is not None else None
        self._orders.append(order)
        if fill is not None:
            self._fills.append(fill)
        return order, fill
