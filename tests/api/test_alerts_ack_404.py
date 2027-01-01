"""API test verifying /api/v1/alerts/{id}/ack returns 404 for unknown alert IDs."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings


@pytest.mark.unit
def test_alerts_ack_unknown_id_returns_404(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("op-pass-123")),
        )
    )
    client = TestClient(app)
    login = client.post("/api/v1/auth/login", json={"username": "op", "password": "op-pass-123"})
    res = client.post(
        "/api/v1/alerts/nonexistent/ack",
        headers={"X-CSRF-Token": login.json()["csrf_token"]},
    )
    assert res.status_code == 404
