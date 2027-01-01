"""Security test proving MT5DemoGateway close_position_ticket obeys OS sentinel lockfile."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from app.core.crypto import generate_ed25519_keypair
from app.domain.enums import OrderStatus
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.server import MT5DemoGateway


@pytest.mark.security
def test_gateway_close_ticket_rejected_when_sentinel_present(tmp_path: Path) -> None:
    sentinel = tmp_path / "KILL_SWITCH.LOCK"
    _priv, pub = generate_ed25519_keypair()
    cfg = MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        kill_switch_sentinel_path=sentinel,
    )
    gw = MT5DemoGateway(settings=cfg, client=FakeMT5Client(), verify_public_key=pub)
    gw.startup()
    sentinel.write_text("LOCK", encoding="utf-8")

    order, fill = gw.close_position_ticket(
        ticket="1001",
        symbol="EURUSD",
        side="SELL",
        volume_lots=Decimal("0.10"),
        price=Decimal("1.08500"),
    )
    assert order.status == OrderStatus.GATEWAY_REJECTED and fill is None
