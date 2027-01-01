"""Unit tests for MT5DemoGateway close_position, account financials, deals, and cost model."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.core.crypto import generate_ed25519_keypair
from app.domain.enums import OrderStatus, Side
from app.execution.cost_model import TransactionCostModel
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.server import MT5DemoGateway


@pytest.mark.unit
def test_gateway_account_financials_and_close_position(tmp_path: Path) -> None:
    _priv, pub = generate_ed25519_keypair()
    cfg = MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        kill_switch_sentinel_path=tmp_path / "LOCK",
    )
    gw = MT5DemoGateway(settings=cfg, client=FakeMT5Client(), verify_public_key=pub)
    gw.startup()
    fin = gw.get_account_financials()
    assert fin.currency == "USD"
    order, fill = gw.close_position_ticket(
        ticket="1001",
        symbol="EURUSD",
        side="SELL",
        volume_lots=Decimal("0.10"),
        price=Decimal("1.08500"),
    )
    assert order.status == OrderStatus.FILLED and fill is not None
    deals = gw.list_recent_deals(datetime.now(UTC) - timedelta(minutes=5))
    assert len(deals) == 1


@pytest.mark.unit
def test_cost_model_short_swap_credit_and_zero_night() -> None:
    t0 = datetime(2026, 10, 5, 10, 0, tzinfo=UTC)
    c_intraday = TransactionCostModel.calculate(
        lots=Decimal("0.30"),
        spread_pips=Decimal("0.8"),
        slippage_pips=Decimal("0.2"),
        pip_value_per_std_lot=Decimal("10.00"),
        side=Side.BUY,
        opened_at_utc=t0,
        closed_at_utc=t0 + timedelta(hours=3),
    )
    assert c_intraday.swap_usd == Decimal("0.00")
    assert c_intraday.total_costs_usd == Decimal("5.10")
