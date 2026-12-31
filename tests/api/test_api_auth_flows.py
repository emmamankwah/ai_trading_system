"""API and security tests for signup, forgot-password, OTP, and password reset flows."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.api.auth import (
    AuthService,
    UserRecord,
    hash_otp,
    mask_email,
    validate_password_strength,
    verify_otp_hash,
)
from app.core.config import ApiControlSettings
from app.domain.enums import Role


def _make_client(tmp_path: Path, app_env: str = "local_dev") -> tuple[TestClient, AuthService]:
    settings = ApiControlSettings(
        app_env=app_env,
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        operator_username="op",
        operator_password_hash=SecretStr(create_dev_demo_user_hash("OpPass!2345")),
    )
    app = create_app(settings=settings)
    auth: AuthService = app.state.auth_service
    auth.register_user(
        UserRecord(
            user_id="usr_alice",
            username="alice",
            email="alice@example.com",
            full_name="Alice Trader",
            role=Role.VIEWER,
            password_hash=create_dev_demo_user_hash("AlicePass!23"),
            is_verified=True,
        )
    )
    return TestClient(app), auth


@pytest.mark.unit
def test_password_strength_and_email_masking_helpers() -> None:
    assert validate_password_strength("Strong!Pass1") == []
    weak = validate_password_strength("short")
    assert len(weak) >= 3
    assert mask_email("alice@example.com") == "a***e@e***.com"
    assert mask_email("ab@test.io") == "a*@t***.io"
    digest = hash_otp("482910")
    assert verify_otp_hash("482910", digest) is True
    assert verify_otp_hash("000000", digest) is False
