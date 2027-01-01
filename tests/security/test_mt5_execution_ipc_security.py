"""Security tests verifying MT5 gateway IPC auth and execution-disabled default."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.crypto import generate_ed25519_keypair
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.replay_ledger import PersistentTokenReplayLedger, TokenReplayError
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


@pytest.mark.security
def test_gateway_execution_routes_disabled_by_default_and_require_ipc_auth(tmp_path: Path) -> None:
    _priv, pub = generate_ed25519_keypair()
    cfg = MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        kill_switch_sentinel_path=tmp_path / "LOCK",
    )
    gw = MT5DemoGateway(settings=cfg, client=FakeMT5Client(), verify_public_key=pub)
    gw.startup()

    ro_client = TestClient(create_gateway_app(gw))
    assert ro_client.post("/v1/orders/execute", json={}).status_code == 404
    assert ro_client.get("/v1/account").status_code == 404

    rw_client = TestClient(
        create_gateway_app(gw, execution_enabled=True, ipc_auth_token="strong-secret")
    )
    assert rw_client.get("/v1/account").status_code == 401
    assert rw_client.get("/v1/account", headers={"X-Gateway-Auth": "wrong"}).status_code == 401
    assert (
        rw_client.get("/v1/account", headers={"X-Gateway-Auth": "strong-secret"}).status_code
        == 200
    )


@pytest.mark.security
def test_persistent_replay_ledger_blocks_replay_across_restarts(tmp_path: Path) -> None:
    db_file = tmp_path / "replay.sqlite"
    l1 = PersistentTokenReplayLedger(db_file)
    l1.reserve(token_id="tok-1", idempotency_key="idem-1")

    l2 = PersistentTokenReplayLedger(db_file)
    with pytest.raises(TokenReplayError):
        l2.reserve(token_id="tok-1", idempotency_key="idem-2")
    with pytest.raises(TokenReplayError):
        l2.reserve(token_id="tok-2", idempotency_key="idem-1")
