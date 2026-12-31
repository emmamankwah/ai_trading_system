"""Tests for Gmail SMTP OTP delivery and persisted auth repository integration."""

from __future__ import annotations

import smtplib
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.api.auth import AuthService
from app.api.mailer import GmailSmtpMailer, MailDeliveryError, MailPurpose, create_otp_mailer
from app.core.config import ApiControlSettings
from app.db.auth_repo import StoredOtpChallenge, StoredSession, StoredUser


@pytest.mark.unit
@pytest.mark.asyncio
async def test_gmail_smtp_mailer_starttls_ssl_and_error() -> None:
    mailer = GmailSmtpMailer(
        host="smtp.gmail.com",
        port=587,
        use_tls=True,
        username="sender@gmail.com",
        password="app-password-16ch",
        from_email="sender@gmail.com",
        from_name="AI Forex Demo",
    )
    mock_smtp = MagicMock()
    mock_smtp.__enter__.return_value = mock_smtp
    with patch("app.api.mailer.smtplib.SMTP", return_value=mock_smtp) as smtp_cls:
        await mailer.send_otp(to_email="user@example.com", code="482910", purpose="signup")
        smtp_cls.assert_called_once()
        mock_smtp.starttls.assert_called_once()
        mock_smtp.login.assert_called_once_with("sender@gmail.com", "app-password-16ch")
        sent_msg = mock_smtp.send_message.call_args.args[0]
        assert sent_msg["To"] == "user@example.com"
        assert "482910" in sent_msg.get_body(preferencelist=("plain",)).get_content()
        assert "DEMO MODE ONLY" in sent_msg.get_body(preferencelist=("plain",)).get_content()

    ssl_mailer = GmailSmtpMailer(
        host="smtp.gmail.com",
        port=465,
        use_tls=True,
        username="sender@gmail.com",
        password="app-password-16ch",
        from_email="sender@gmail.com",
        from_name="AI Forex Demo",
    )
    mock_ssl = MagicMock()
    mock_ssl.__enter__.return_value = mock_ssl
    with patch("app.api.mailer.smtplib.SMTP_SSL", return_value=mock_ssl) as ssl_cls:
        await ssl_mailer.send_otp(
            to_email="user@example.com", code="112233", purpose="password_reset"
        )
        ssl_cls.assert_called_once()
        mock_ssl.login.assert_called_once()

    with patch("app.api.mailer.smtplib.SMTP", side_effect=smtplib.SMTPException("auth failed")):
        with pytest.raises(MailDeliveryError):
            await mailer.send_otp(to_email="user@example.com", code="482910", purpose="signup")

    cfg = ApiControlSettings(
        smtp_enabled=True,
        smtp_username="sender@gmail.com",
        smtp_password=SecretStr("app-password-16ch"),
    )
    assert create_otp_mailer(cfg).is_smtp_enabled is True


class _FakeMailer:
    is_smtp_enabled = True

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.sent: list[tuple[str, str, MailPurpose]] = []

    async def send_otp(
        self,
        *,
        to_email: str,
        code: str,
        purpose: MailPurpose,
        expires_minutes: int = 10,
    ) -> None:
        del expires_minutes
        if self.fail:
            raise MailDeliveryError("SMTP unreachable")
        self.sent.append((to_email, code, purpose))


@pytest.mark.unit
def test_signup_and_forgot_password_dispatch_via_smtp_and_hide_preview(tmp_path: Path) -> None:
    fake = _FakeMailer()
    settings = ApiControlSettings(
        app_env="local_dev",
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        operator_username="op",
        operator_password_hash=SecretStr(create_dev_demo_user_hash("OpPass!2345")),
    )
    client = TestClient(create_app(settings=settings, otp_mailer=fake))

    signup = client.post(
        "/api/v1/auth/signup",
        json={
            "username": "gmail_user",
            "email": "gmail.user@gmail.com",
            "full_name": "Gmail User",
            "password": "Gmail!Pass123",
            "accepted_demo_terms": True,
        },
    )
    assert signup.status_code == 201
    body = signup.json()
    assert body["delivery_channel"] == "email"
    assert body["dev_otp_preview"] is None
    assert len(fake.sent) == 1
    recipient, otp_code, purpose = fake.sent[0]
    assert recipient == "gmail.user@gmail.com"
    assert purpose == "signup"

    # Unknown forgot-password sends ZERO emails (anti-enumeration)
    decoy = client.post("/api/v1/auth/forgot-password", json={"identifier": "nobody@gmail.com"})
    assert decoy.status_code == 200
    assert decoy.json()["delivery_channel"] == "email"
    assert decoy.json()["dev_otp_preview"] is None
    assert len(fake.sent) == 1

    # Verify with the code delivered via SMTP
    verify = client.post(
        "/api/v1/auth/otp/verify",
        json={"challenge_id": body["challenge_id"], "code": otp_code},
    )
    assert verify.status_code == 200
    assert verify.json()["verified"] is True

    # MailDeliveryError maps to 503
    failing_client = TestClient(create_app(settings=settings, otp_mailer=_FakeMailer(fail=True)))
    err = failing_client.post(
        "/api/v1/auth/signup",
        json={
            "username": "fail_user",
            "email": "fail@gmail.com",
            "full_name": "Fail User",
            "password": "Fail!Pass123",
            "accepted_demo_terms": True,
        },
    )
    assert err.status_code == 503


class _InMemoryAuthRepo:
    def __init__(self) -> None:
        self.users: dict[str, StoredUser] = {}
        self.sessions: dict[str, StoredSession] = {}
        self.otps: dict[str, StoredOtpChallenge] = {}
        self.resets: dict[str, tuple[str, datetime, bool]] = {}

    async def upsert_user(self, user: StoredUser) -> None:
        self.users[user.username] = user

    async def create_user(self, user: StoredUser) -> None:
        self.users[user.username] = user

    async def get_user_by_username(self, username: str) -> StoredUser | None:
        return self.users.get(username)

    async def get_user_by_email(self, email: str) -> StoredUser | None:
        lower = email.strip().lower()
        return next(
            (u for u in self.users.values() if u.email and u.email.lower() == lower),
            None,
        )

    async def mark_user_verified(self, username: str) -> None:
        if username in self.users:
            self.users[username].is_verified = True

    async def update_user_password(self, username: str, password_hash: str) -> None:
        if username in self.users:
            self.users[username].password_hash = password_hash

    async def create_session(self, session: StoredSession) -> None:
        self.sessions[session.session_id] = session

    async def get_session(self, session_id: str) -> StoredSession | None:
        return self.sessions.get(session_id)

    async def revoke_session(self, session_id: str) -> None:
        self.sessions.pop(session_id, None)

    async def revoke_user_sessions(self, username: str) -> int:
        ids = [sid for sid, s in self.sessions.items() if s.user.username == username]
        for sid in ids:
            self.sessions.pop(sid, None)
        return len(ids)

    async def set_stepup_reauth(self, session_id: str, valid_until_utc: datetime) -> None:
        if session_id in self.sessions:
            self.sessions[session_id].reauth_valid_until_utc = valid_until_utc

    async def consume_stepup_reauth(self, session_id: str, now_utc: datetime) -> bool:
        s = self.sessions.get(session_id)
        if s is None or s.reauth_valid_until_utc is None:
            return False
        ok = now_utc <= s.reauth_valid_until_utc
        s.reauth_valid_until_utc = None
        return ok

    async def create_otp_challenge(self, challenge: StoredOtpChallenge) -> None:
        self.otps[challenge.challenge_id] = challenge

    async def get_otp_challenge(self, challenge_id: str) -> StoredOtpChallenge | None:
        return self.otps.get(challenge_id)

    async def increment_otp_attempts(self, challenge_id: str) -> int:
        self.otps[challenge_id].attempts += 1
        return self.otps[challenge_id].attempts

    async def consume_otp_challenge(self, challenge_id: str) -> None:
        self.otps[challenge_id].consumed = True

    async def rotate_otp_challenge(
        self,
        challenge_id: str,
        *,
        code_hash: str,
        expires_at_utc: datetime,
        resend_available_at_utc: datetime,
    ) -> None:
        c = self.otps[challenge_id]
        c.code_hash = code_hash
        c.attempts = 0
        c.expires_at_utc = expires_at_utc
        c.resend_available_at_utc = resend_available_at_utc

    async def store_reset_token(
        self, *, raw_token: str, username: str, expires_at_utc: datetime
    ) -> None:
        self.resets[raw_token] = (username, expires_at_utc, False)

    async def consume_reset_token(self, raw_token: str, now_utc: datetime) -> str | None:
        rec = self.resets.get(raw_token)
        if rec is None or rec[2] or now_utc >= rec[1]:
            return None
        self.resets[raw_token] = (rec[0], rec[1], True)
        return rec[0]


@pytest.mark.unit
@pytest.mark.asyncio
async def test_auth_service_persists_across_simulated_restart() -> None:
    repo = _InMemoryAuthRepo()
    svc_before_restart = AuthService(repo=repo)
    challenge, code, user, _ = await svc_before_restart.ainitiate_signup(
        username="persist_user",
        email="persist@gmail.com",
        full_name="Persist User",
        password="Persist!Pass1",
        accepted_demo_terms=True,
    )
    assert user.is_verified is False

    # Simulate FastAPI process restart with brand-new AuthService instance
    svc_after_restart = AuthService(repo=repo)
    _, verified_user, _ = await svc_after_restart.averify_otp(challenge.challenge_id, code)
    assert verified_user is not None and verified_user.is_verified is True

    authed = await svc_after_restart.aauthenticate("persist@gmail.com", "Persist!Pass1")
    assert authed is not None and authed.username == "persist_user"
    session = await svc_after_restart.acreate_session(authed)

    # Second restart still preserves the active session
    svc_third = AuthService(repo=repo)
    loaded = await svc_third.aget_session(session.session_id)
    assert loaded is not None and loaded.user.username == "persist_user"

    # Reset password revokes prior session across restarts
    fp_challenge, fp_code, _ = await svc_third.ainitiate_password_reset("persist_user")
    assert fp_code is not None
    _, _, reset_tok = await svc_third.averify_otp(fp_challenge.challenge_id, fp_code)
    assert reset_tok is not None
    await svc_third.acomplete_password_reset(reset_tok, "NewPersist!Pass9")
    assert await svc_third.aget_session(session.session_id) is None
    assert await svc_third.aauthenticate("persist_user", "NewPersist!Pass9") is not None
