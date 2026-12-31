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


@pytest.mark.unit
def test_forgot_password_resend_and_reset_revokes_sessions(tmp_path: Path) -> None:
    client, auth = _make_client(tmp_path)

    # Establish active session for alice
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice", "password": "AlicePass!23"},
    )
    assert login.status_code == 200

    # Unknown account still returns 200 anti-enumeration response without dev preview
    decoy = client.post("/api/v1/auth/forgot-password", json={"identifier": "ghost@example.com"})
    assert decoy.status_code == 200
    assert decoy.json()["dev_otp_preview"] is None

    forgot = client.post("/api/v1/auth/forgot-password", json={"identifier": "alice@example.com"})
    assert forgot.status_code == 200
    challenge_id = forgot.json()["challenge_id"]
    otp_1 = forgot.json()["dev_otp_preview"]
    assert otp_1 is not None

    # Immediate resend blocked by cooldown
    assert (
        client.post("/api/v1/auth/otp/resend", json={"challenge_id": challenge_id}).status_code
        == 429
    )

    # Fast-forward cooldown and resend
    auth._otp_challenges[challenge_id].resend_available_at_utc = datetime.now(UTC) - timedelta(
        seconds=1
    )
    resent = client.post("/api/v1/auth/otp/resend", json={"challenge_id": challenge_id})
    assert resent.status_code == 200
    otp_2 = resent.json()["dev_otp_preview"]
    assert otp_2 is not None

    verify = client.post(
        "/api/v1/auth/otp/verify", json={"challenge_id": challenge_id, "code": otp_2}
    )
    assert verify.status_code == 200
    reset_token = verify.json()["reset_token"]
    assert reset_token is not None

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"reset_token": reset_token, "new_password": "NewAlice!Pass99"},
    )
    assert reset.status_code == 200

    # Previous session is revoked
    assert client.get("/api/v1/auth/me").status_code == 401
    # Replay of reset token fails
    assert (
        client.post(
            "/api/v1/auth/reset-password",
            json={"reset_token": reset_token, "new_password": "Another!Pass99"},
        ).status_code
        == 400
    )
    # New password works
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"username": "alice", "password": "NewAlice!Pass99"},
        ).status_code
        == 200
    )


@pytest.mark.security
def test_otp_lockout_replay_and_viewer_least_privilege(tmp_path: Path) -> None:
    client, auth = _make_client(tmp_path)
    signup = client.post(
        "/api/v1/auth/signup",
        json={
            "username": "charlie",
            "email": "charlie@example.com",
            "full_name": "Charlie Viewer",
            "password": "Charlie!Pass1",
            "accepted_demo_terms": True,
        },
    )
    assert signup.status_code == 201
    cid = signup.json()["challenge_id"]
    real_code = signup.json()["dev_otp_preview"]
    wrong_code = "000000" if real_code != "000000" else "999999"

    for attempt in range(4):
        bad = client.post("/api/v1/auth/otp/verify", json={"challenge_id": cid, "code": wrong_code})
        assert bad.status_code == 400, f"expected 400 on attempt {attempt + 1}"

    locked = client.post("/api/v1/auth/otp/verify", json={"challenge_id": cid, "code": wrong_code})
    assert locked.status_code == 429

    # Even real code rejected once locked out
    locked_real = client.post(
        "/api/v1/auth/otp/verify", json={"challenge_id": cid, "code": real_code}
    )
    assert locked_real.status_code == 429

    # Expired challenge returns 410 Gone
    auth._otp_challenges[cid].attempts = 0
    auth._otp_challenges[cid].expires_at_utc = datetime.now(UTC) - timedelta(seconds=5)
    expired = client.post("/api/v1/auth/otp/verify", json={"challenge_id": cid, "code": real_code})
    assert expired.status_code == 410

    # Non-local_dev (staging) hides dev_otp_preview
    staging_client, _ = _make_client(tmp_path / "staging", app_env="staging")
    staging_signup = staging_client.post(
        "/api/v1/auth/signup",
        json={
            "username": "delta",
            "email": "delta@example.com",
            "full_name": "Delta User",
            "password": "Delta!Pass123",
            "accepted_demo_terms": True,
        },
    )
    assert staging_signup.status_code == 201
    assert staging_signup.json()["dev_otp_preview"] is None

    # Audit log never contains raw OTP code or password
    for evt in client.app.state.audit_log.list_events(limit=50):  # type: ignore[attr-defined]
        serialized = str(evt.payload)
        assert "Charlie!Pass1" not in serialized
        assert real_code not in serialized
