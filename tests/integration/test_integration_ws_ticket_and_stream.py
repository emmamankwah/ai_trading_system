"""Integration test: WebSocket ticket endpoint and first-frame auth handshake."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings


def test_ws_ticket_endpoint_and_dashboard_handshake(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("OpSecret!123")),
        )
    )
    client = TestClient(app)
    login = client.post("/api/v1/auth/login", json={"username": "op", "password": "OpSecret!123"})
    csrf = login.json()["csrf_token"]
    ticket_res = client.post(
        "/api/v1/auth/ws-ticket",
        json={"channel": "dashboard"},
        headers={"X-CSRF-Token": csrf},
    )
    assert ticket_res.status_code == 200
    ticket = ticket_res.json()["ticket"]
    with client.websocket_connect("/ws/v1/dashboard") as ws:
        ws.send_json({"type": "auth", "ticket": ticket})
        hello = ws.receive_json()
        assert hello["type"] == "hello"
        assert hello["channel"] == "dashboard"
        assert hello["payload"]["user"] == "op"
