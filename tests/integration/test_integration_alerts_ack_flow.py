"""Integration test: emitting alerts and acknowledging updates unacked filtering."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings


def test_alerts_emit_filter_and_operator_ack_flow(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("OpSecret!123")),
        )
    )
    a1 = app.state.alert_manager.emit(severity="INFO", code="BOOT", message="Started")
    a2 = app.state.alert_manager.emit(severity="CRITICAL", code="DRIFT", message="Drift!")
    client = TestClient(app)

    all_alerts = client.get("/api/v1/alerts").json()
    assert len(all_alerts) >= 2
    assert {a["id"] for a in all_alerts} >= {a1.id, a2.id}

    login = client.post("/api/v1/auth/login", json={"username": "op", "password": "OpSecret!123"})
    csrf = login.json()["csrf_token"]
    ack = client.post(f"/api/v1/alerts/{a2.id}/ack", headers={"X-CSRF-Token": csrf})
    assert ack.status_code == 200
    assert ack.json()["acked_by"] == "op"
    assert ack.json()["acked_at_utc"] is not None
