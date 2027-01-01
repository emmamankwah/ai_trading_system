"""Unit tests for MT5DemoAdapter close_position success and rejection paths."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest

from app.domain.enums import ExecutionMode, OrderStatus, Side
from app.domain.portfolio import PositionDTO
from app.execution.mt5_adapter import MT5DemoAdapter


@pytest.mark.contract
def test_mt5_adapter_close_position_handles_500_and_timeout() -> None:
    pos = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.DEMO_MT5,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.10"),
        remaining_lot=Decimal("0.10"),
        entry_price=Decimal("1.08500"),
        current_sl=Decimal("1.08300"),
        current_tp=Decimal("1.08900"),
    )
    c500 = httpx.Client(
        transport=httpx.MockTransport(lambda _r: httpx.Response(500, json={"error": "boom"}))
    )
    a500 = MT5DemoAdapter(ipc_auth_token="s", http_client=c500)
    o1, f1 = a500.close_position(
        position=pos, exit_price=Decimal("1.08600"), reason="manual", now_utc=datetime.now(UTC)
    )
    assert o1.status == OrderStatus.GATEWAY_REJECTED and f1 is None

    def _drop(_r: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("lost")

    cdrop = httpx.Client(transport=httpx.MockTransport(_drop))
    adrop = MT5DemoAdapter(ipc_auth_token="s", http_client=cdrop)
    o2, f2 = adrop.close_position(
        position=pos, exit_price=Decimal("1.08600"), reason="manual", now_utc=datetime.now(UTC)
    )
    assert o2.status == OrderStatus.UNKNOWN_RECONCILING and f2 is None
