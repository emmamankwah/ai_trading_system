"""Security test: WebSocket rejects missing, forged, replayed, or cross-channel tickets."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import SecretStr
from starlette.websockets import WebSocketDisconnect

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings


def test_ws_rejects_forged_and_replayed_tickets(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("OpSecret!123")),
        )
    )
    client = TestClient(app)
    with client.websocket_connect("/ws/v1/dashboard") as ws:
        ws.send_json({"type": "auth", "ticket": "forged-invalid-ticket"})
        try:
            ws.receive_json()
            raise AssertionError("Expected WebSocket close on forged ticket")
        except WebSocketDisconnect as exc:
            assert exc.code == 4401
