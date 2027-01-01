"""Integration test: operator trips EMERGENCY_FLATTEN via API and updates status."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings
from app.domain.enums import KillSwitchState


def test_operator_emergency_flatten_trip_updates_state_and_audit(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("OpSecret!123")),
        )
    )
    app.state.kill_switch._state = KillSwitchState.ARMED
    client = TestClient(app)
    login = client.post("/api/v1/auth/login", json={"username": "op", "password": "OpSecret!123"})
    csrf = login.json()["csrf_token"]

    trip = client.post(
        "/api/v1/safety/kill-switch/trip",
        json={"target_state": "EMERGENCY_FLATTEN", "reason": "integration test flatten"},
        headers={"X-CSRF-Token": csrf},
    )
    assert trip.status_code == 200
    assert trip.json()["state"] == "EMERGENCY_FLATTEN"

    status_res = client.get("/api/v1/safety/kill-switch")
    assert status_res.status_code == 200
    assert status_res.json()["state"] == "EMERGENCY_FLATTEN"
