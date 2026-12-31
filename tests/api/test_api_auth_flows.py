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


@pytest.mark.unit
def test_signup_and_otp_verification_provisions_viewer_session(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)

    # Terms rejected when false
    bad_terms = client.post(
        "/api/v1/auth/signup",
        json={
            "username": "bob_demo",
            "email": "bob@example.com",
            "full_name": "Bob Demo",
            "password": "BobPassword!1",
            "accepted_demo_terms": False,
        },
    )
    assert bad_terms.status_code == 400

    res = client.post(
        "/api/v1/auth/signup",
        json={
            "username": "bob_demo",
            "email": "bob@example.com",
            "full_name": "Bob Demo",
            "password": "BobPassword!1",
            "accepted_demo_terms": True,
        },
    )
    assert res.status_code == 201
    payload = res.json()
    assert payload["purpose"] == "signup"
    assert payload["dev_otp_preview"] is not None
    assert payload["masked_email"] == "b*b@e***.com"

    # Unverified account cannot sign in yet
    premature_login = client.post(
        "/api/v1/auth/login",
        json={"username": "bob_demo", "password": "BobPassword!1"},
    )
    assert premature_login.status_code == 401

    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"challenge_id": payload["challenge_id"], "code": payload["dev_otp_preview"]},
    )
    assert verify.status_code == 200
    body = verify.json()
    assert body["verified"] is True
    assert body["session"]["role"] == "viewer"
    assert body["session"]["username"] == "bob_demo"
    assert client.get("/api/v1/auth/me").status_code == 200
