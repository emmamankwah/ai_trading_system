"""Contract test: MT5DemoGateway FastAPI app exposes /v1/health with strict DEMO lock."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.crypto import generate_ed25519_keypair
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


def test_mt5_gateway_health_contract(tmp_path: Path) -> None:
    _, pub = generate_ed25519_keypair()
    settings = MT5GatewaySettings(
        _env_file=None,  # type: ignore[call-arg]
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    gw = MT5DemoGateway(
        settings=settings,
        client=FakeMT5Client(),
        verify_public_key=pub,
    )
    app = create_gateway_app(gw)
    client = TestClient(app)
    resp = client.get("/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "DEMO_MT5"
    assert "status" in body
