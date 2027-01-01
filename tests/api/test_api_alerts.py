"""API and RBAC tests for /api/v1/alerts and operator acknowledgement endpoint."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings


@pytest.mark.security
def test_alerts_list_and_operator_ack_rbac(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("op-pass-123")),
            viewer_username="vw",
            viewer_password_hash=SecretStr(create_dev_demo_user_hash("vw-pass-123")),
        )
    )
    alert = app.state.alert_manager.emit(
        severity="WARNING", code="DEMO_TEST", message="Test alert"
    )
    client = TestClient(app)

    listed = client.get("/api/v1/alerts")
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == alert.id

    vw = client.post("/api/v1/auth/login", json={"username": "vw", "password": "vw-pass-123"})
    assert (
        client.post(
            f"/api/v1/alerts/{alert.id}/ack",
            headers={"X-CSRF-Token": vw.json()["csrf_token"]},
        ).status_code
        == 403
    )

    op = client.post("/api/v1/auth/login", json={"username": "op", "password": "op-pass-123"})
    acked = client.post(
        f"/api/v1/alerts/{alert.id}/ack",
        headers={"X-CSRF-Token": op.json()["csrf_token"]},
    )
    assert acked.status_code == 200
    assert acked.json()["acked_by"] == "op"
