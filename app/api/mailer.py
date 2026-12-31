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


def build_otp_email_message(
    *,
    from_name: str,
    from_email: str,
    to_email: str,
    code: str,
    purpose: MailPurpose,
    expires_minutes: int = 10,
) -> EmailMessage:
    """Build a multipart plain-text + HTML OTP verification email."""
    is_signup = purpose == "signup"
    action_label = "Verify your Demo Viewer account" if is_signup else "Reset your password"
    subject = (
        "[AI Forex Demo] Your 6-digit verification code"
        if is_signup
        else "[AI Forex Demo] Your password reset verification code"
    )
    text_body = (
        f"{action_label}\n\n"
        f"Your 6-digit verification code is: {code}\n\n"
        f"This code expires in {expires_minutes} minutes.\n"
        "If you did not request this code, you can safely ignore this email.\n\n"
        "DEMO MODE ONLY — NO REAL MONEY"
    )
    html_body = (
        "<!doctype html><html><body style=\"margin:0;padding:24px;background:#0B0F14;"
        "color:#E6EDF3;font-family:Inter,Arial,sans-serif;\">"
        "<div style=\"max-width:480px;margin:0 auto;border:1px solid #2A3444;"
        "border-radius:10px;background:#121821;padding:24px;\">"
        "<div style=\"display:inline-block;background:#F2C94C;color:#1A1300;"
        "font-size:11px;font-weight:800;padding:4px 8px;border-radius:4px;\">"
        "DEMO MODE ONLY &mdash; NO REAL MONEY</div>"
        f"<h1 style=\"font-size:18px;margin:16px 0 8px;\">{action_label}</h1>"
        "<p style=\"font-size:13px;color:#9AA7B4;line-height:1.5;\">"
        "Enter the 6-digit verification code below to continue:</p>"
        f"<div style=\"font-family:monospace;font-size:28px;font-weight:700;"
        "letter-spacing:8px;text-align:center;color:#58A6FF;background:#0B0F14;"
        f"border:1px solid #2A3444;border-radius:8px;padding:16px;margin:16px 0;\">{code}</div>"
        f"<p style=\"font-size:12px;color:#7D8A99;\">"
        f"This code expires in {expires_minutes} minutes. "
        "Never share this code with anyone.</p>"
        "</div></body></html>"
    )
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{from_name} <{from_email}>"
    msg["To"] = to_email
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")
    return msg
