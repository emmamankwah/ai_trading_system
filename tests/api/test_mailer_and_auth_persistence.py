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
