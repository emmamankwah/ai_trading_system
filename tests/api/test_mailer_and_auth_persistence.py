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
