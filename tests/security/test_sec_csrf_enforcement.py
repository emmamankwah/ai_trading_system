"""Security test: authenticated mutations fail closed without valid X-CSRF-Token."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings
from app.domain.enums import KillSwitchState


def test_missing_or_wrong_csrf_token_is_rejected_with_403(tmp_path: Path) -> None:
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
    client.post("/api/v1/auth/login", json={"username": "op", "password": "OpSecret!123"})

    no_csrf = client.post(
        "/api/v1/safety/kill-switch/trip",
        json={"target_state": "HALT_NEW_ENTRIES", "reason": "csrf test"},
    )
    assert no_csrf.status_code == 403

    bad_csrf = client.post(
        "/api/v1/safety/kill-switch/trip",
        json={"target_state": "HALT_NEW_ENTRIES", "reason": "csrf test"},
        headers={"X-CSRF-Token": "forged-token"},
    )
    assert bad_csrf.status_code == 403
