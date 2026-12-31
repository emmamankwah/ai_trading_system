"""OTP email delivery protocol and Gmail SMTP adapter (stdlib only, zero hardcoded creds)."""

from __future__ import annotations

import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from typing import Literal, Protocol

from app.core.config import ApiControlSettings

MailPurpose = Literal["signup", "password_reset"]


class MailDeliveryError(RuntimeError):
    """Raised when outbound OTP email delivery fails."""


class OtpMailer(Protocol):
    """Outbound OTP email delivery abstraction."""

    is_smtp_enabled: bool

    async def send_otp(
        self,
        *,
        to_email: str,
        code: str,
        purpose: MailPurpose,
        expires_minutes: int = 10,
    ) -> None: ...


class NoopDevMailer:
    """No-op mailer used in local development when SMTP is disabled."""

    is_smtp_enabled = False

    async def send_otp(
        self,
        *,
        to_email: str,
        code: str,
        purpose: MailPurpose,
        expires_minutes: int = 10,
    ) -> None:
        del to_email, code, purpose, expires_minutes
