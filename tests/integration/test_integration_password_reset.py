"""Integration test: anti-enumeration forgot-password OTP reset end-to-end flow."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.api.auth import UserRecord
from app.core.config import ApiControlSettings
from app.domain.enums import Role


def test_forgot_password_anti_enumeration_and_otp_reset(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("OpSecret!123")),
        )
    )
    app.state.auth_service.register_user(
        UserRecord(
            user_id="u-bob",
            username="bob",
            email="bob@example.com",
            full_name="Bob Trader",
            role=Role.VIEWER,
            password_hash=create_dev_demo_user_hash("OldPass!1234"),
            is_verified=True,
        )
    )
    client = TestClient(app)
    known = client.post("/api/v1/auth/forgot-password", json={"identifier": "bob"})
    unknown = client.post("/api/v1/auth/forgot-password", json={"identifier": "ghost_user"})
    assert known.status_code == 200
    assert unknown.status_code == 200
    assert known.json()["message"] == unknown.json()["message"]
    otp = known.json()["dev_otp_preview"]
    assert otp and len(otp) == 6
    verified = client.post(
        "/api/v1/auth/otp/verify",
        json={"challenge_id": known.json()["challenge_id"], "code": otp},
    )
    assert verified.status_code == 200
    reset_tok = verified.json()["reset_token"]
    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"reset_token": reset_tok, "new_password": "NewStrong!Pass9"},
    )
    assert reset.status_code == 200
    relogin = client.post(
        "/api/v1/auth/login", json={"username": "bob", "password": "NewStrong!Pass9"}
    )
    assert relogin.status_code == 200
