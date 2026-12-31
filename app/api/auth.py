"""In-memory session, RBAC, CSRF, single-use step-up reauth, and WS ticket manager."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import Depends, Header, HTTPException, Request, status

from app.db.auth_repo import AuthRepository, StoredOtpChallenge, StoredSession, StoredUser
from app.domain.enums import Role

SESSION_COOKIE_NAME = "aifx_access_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
OTP_TTL_SECONDS = 600
OTP_RESEND_COOLDOWN_SECONDS = 30
OTP_MAX_ATTEMPTS = 5
RESET_TOKEN_TTL_SECONDS = 900
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_password_strength(password: str) -> list[str]:
    """Return unmet password policy requirements (empty list when strong)."""
    errors: list[str] = []
    if len(password) < 10:
        errors.append("Password must be at least 10 characters long")
    if not any(ch.isupper() for ch in password):
        errors.append("Password must include at least one uppercase letter")
    if not any(ch.islower() for ch in password):
        errors.append("Password must include at least one lowercase letter")
    if not any(ch.isdigit() for ch in password):
        errors.append("Password must include at least one digit")
    if not any(not ch.isalnum() for ch in password):
        errors.append("Password must include at least one special character")
    return errors


def mask_email(email: str) -> str:
    """Mask an email address for safe display without leaking full PII."""
    normalized = email.strip()
    if "@" not in normalized:
        return "***@***.demo"
    local, domain = normalized.split("@", 1)
    if len(local) <= 1:
        masked_local = "*"
    elif len(local) == 2:
        masked_local = f"{local[0]}*"
    else:
        masked_local = f"{local[0]}{'*' * min(len(local) - 2, 4)}{local[-1]}"
    domain_parts = domain.split(".")
    if len(domain_parts) >= 2 and domain_parts[0]:
        root = domain_parts[0]
        masked_root = f"{root[0]}***" if len(root) > 1 else "*"
        masked_domain = ".".join([masked_root, *domain_parts[1:]])
    else:
        masked_domain = "***"
    return f"{masked_local}@{masked_domain}"


def generate_otp_code() -> str:
    """Generate a cryptographically random 6-digit OTP code."""
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(code: str, salt: bytes | None = None) -> str:
    """Hash a 6-digit OTP using salted SHA-256 (`sha256$salt$digest`)."""
    use_salt = salt if salt is not None else secrets.token_bytes(16)
    digest = hashlib.sha256(use_salt + code.encode("utf-8")).hexdigest()
    return f"sha256${use_salt.hex()}${digest}"


def verify_otp_hash(code: str, stored_hash: str) -> bool:
    """Verify an OTP code against `sha256$salt$digest` in constant time."""
    try:
        scheme, salt_hex, expected_hex = stored_hash.split("$", 2)
        if scheme != "sha256":
            return False
        salt = bytes.fromhex(salt_hex)
        computed = hashlib.sha256(salt + code.encode("utf-8")).hexdigest()
        return hmac.compare_digest(computed, expected_hex)
    except ValueError:
        return False


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Hash a password using stdlib scrypt (zero extra dependencies)."""
    use_salt = salt if salt is not None else secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=use_salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${use_salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a `scrypt$salt$digest` string in constant time."""
    try:
        scheme, salt_hex, digest_hex = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(dk, expected)
    except ValueError:
        return False


@dataclass
class UserRecord:
    user_id: str
    username: str
    role: Role
    password_hash: str
    email: str | None = None
    full_name: str | None = None
    is_verified: bool = True


@dataclass
class SessionRecord:
    session_id: str
    user: UserRecord
    csrf_token: str
    expires_at_utc: datetime
    reauth_valid_until_utc: datetime | None = None


@dataclass
class WsTicketRecord:
    ticket: str
    user: UserRecord
    channel: str
    expires_at_utc: datetime


OtpPurpose = Literal["signup", "password_reset"]


@dataclass
class OtpChallengeRecord:
    challenge_id: str
    purpose: OtpPurpose
    username: str | None
    masked_email: str
    code_hash: str
    expires_at_utc: datetime
    resend_available_at_utc: datetime
    attempts: int = 0
    max_attempts: int = OTP_MAX_ATTEMPTS
    consumed: bool = False
    is_decoy: bool = False


@dataclass
class PasswordResetTokenRecord:
    token: str
    username: str
    expires_at_utc: datetime


class AuthService:
    """Manages cookie sessions, CSRF tokens, OTP challenges, resets, and WS tickets."""

    def __init__(
        self,
        users: dict[str, UserRecord] | None = None,
        repo: AuthRepository | None = None,
    ) -> None:
        self._repo = repo
        self._users: dict[str, UserRecord] = users if users is not None else {}
        self._sessions: dict[str, SessionRecord] = {}
        self._ws_tickets: dict[str, WsTicketRecord] = {}
        self._otp_challenges: dict[str, OtpChallengeRecord] = {}
        self._reset_tokens: dict[str, PasswordResetTokenRecord] = {}

    @staticmethod
    def _user_to_stored(user: UserRecord) -> StoredUser:
        return StoredUser(
            user_id=user.user_id,
            username=user.username,
            role=user.role,
            password_hash=user.password_hash,
            email=user.email,
            full_name=user.full_name,
            is_verified=user.is_verified,
        )

    @staticmethod
    def _stored_to_user(stored: StoredUser) -> UserRecord:
        return UserRecord(
            user_id=stored.user_id,
            username=stored.username,
            role=stored.role,
            password_hash=stored.password_hash,
            email=stored.email,
            full_name=stored.full_name,
            is_verified=stored.is_verified,
        )

    @staticmethod
    def _stored_to_session(stored: StoredSession) -> SessionRecord:
        return SessionRecord(
            session_id=stored.session_id,
            user=AuthService._stored_to_user(stored.user),
            csrf_token=stored.csrf_token,
            expires_at_utc=stored.expires_at_utc,
            reauth_valid_until_utc=stored.reauth_valid_until_utc,
        )

    @staticmethod
    def _stored_to_otp(stored: StoredOtpChallenge) -> OtpChallengeRecord:
        return OtpChallengeRecord(
            challenge_id=stored.challenge_id,
            purpose=stored.purpose,
            username=stored.username,
            masked_email=stored.masked_email,
            code_hash=stored.code_hash,
            expires_at_utc=stored.expires_at_utc,
            resend_available_at_utc=stored.resend_available_at_utc,
            attempts=stored.attempts,
            max_attempts=stored.max_attempts,
            consumed=stored.consumed,
            is_decoy=stored.is_decoy,
        )

    def register_user(self, user: UserRecord) -> None:
        self._users[user.username] = user

    def _find_user_by_identifier(self, identifier: str) -> UserRecord | None:
        normalized = identifier.strip()
        user = self._users.get(normalized)
        if user is not None:
            return user
        lower_id = normalized.lower()
        for candidate in self._users.values():
            if candidate.email and candidate.email.lower() == lower_id:
                return candidate
        return None

    def authenticate(self, username: str, password: str) -> UserRecord | None:
        user = self._find_user_by_identifier(username)
        if user is None:
            return None
        if not user.is_verified:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    def create_session(self, user: UserRecord, ttl_minutes: int = 60) -> SessionRecord:
        session_id = secrets.token_urlsafe(32)
        csrf_token = secrets.token_urlsafe(24)
        rec = SessionRecord(
            session_id=session_id,
            user=user,
            csrf_token=csrf_token,
            expires_at_utc=datetime.now(UTC) + timedelta(minutes=ttl_minutes),
        )
        self._sessions[session_id] = rec
        return rec

    def get_session(self, session_id: str | None) -> SessionRecord | None:
        if not session_id:
            return None
        rec = self._sessions.get(session_id)
        if rec is None:
            return None
        if datetime.now(UTC) >= rec.expires_at_utc:
            self._sessions.pop(session_id, None)
            return None
        return rec

    def revoke_session(self, session_id: str | None) -> None:
        if session_id:
            self._sessions.pop(session_id, None)

    def revoke_user_sessions(self, username: str) -> int:
        """Revoke all active sessions belonging to a user account."""
        stale_ids = [sid for sid, rec in self._sessions.items() if rec.user.username == username]
        for sid in stale_ids:
            self._sessions.pop(sid, None)
        return len(stale_ids)

    def grant_stepup_reauth(self, session: SessionRecord, password: str) -> datetime:
        """Verify password again and issue a single-use 120s step-up grant."""
        if not verify_password(password, session.user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid password for step-up re-authentication",
            )
        session.reauth_valid_until_utc = datetime.now(UTC) + timedelta(seconds=120)
        return session.reauth_valid_until_utc

    def consume_stepup_reauth(self, session: SessionRecord) -> bool:
        """Consume single-use step-up grant atomically (Security P1-3)."""
        valid_until = session.reauth_valid_until_utc
        session.reauth_valid_until_utc = None
        if valid_until is None:
            return False
        return datetime.now(UTC) <= valid_until

    def mint_ws_ticket(self, user: UserRecord, channel: str) -> WsTicketRecord:
        ticket = secrets.token_urlsafe(32)
        rec = WsTicketRecord(
            ticket=ticket,
            user=user,
            channel=channel,
            expires_at_utc=datetime.now(UTC) + timedelta(seconds=30),
        )
        self._ws_tickets[ticket] = rec
        return rec

    async def aregister_user(self, user: UserRecord) -> None:
        if self._repo is not None:
            await self._repo.upsert_user(self._user_to_stored(user))
            return
        self.register_user(user)

    async def aauthenticate(self, identifier: str, password: str) -> UserRecord | None:
        if self._repo is None:
            return self.authenticate(identifier, password)
        norm = identifier.strip()
        stored = await self._repo.get_user_by_username(norm)
        if stored is None and "@" in norm:
            stored = await self._repo.get_user_by_email(norm)
        if stored is None or not stored.is_verified:
            return None
        if not verify_password(password, stored.password_hash):
            return None
        return self._stored_to_user(stored)

    async def acreate_session(self, user: UserRecord, ttl_minutes: int = 60) -> SessionRecord:
        rec = SessionRecord(
            session_id=secrets.token_urlsafe(32),
            user=user,
            csrf_token=secrets.token_urlsafe(24),
            expires_at_utc=datetime.now(UTC) + timedelta(minutes=ttl_minutes),
        )
        if self._repo is not None:
            await self._repo.create_session(
                StoredSession(
                    session_id=rec.session_id,
                    user=self._user_to_stored(user),
                    csrf_token=rec.csrf_token,
                    expires_at_utc=rec.expires_at_utc,
                )
            )
            return rec
        self._sessions[rec.session_id] = rec
        return rec

    async def aget_session(self, session_id: str | None) -> SessionRecord | None:
        if not session_id:
            return None
        if self._repo is None:
            return self.get_session(session_id)
        stored = await self._repo.get_session(session_id)
        return self._stored_to_session(stored) if stored is not None else None

    async def arevoke_session(self, session_id: str | None) -> None:
        if not session_id:
            return
        if self._repo is None:
            self.revoke_session(session_id)
            return
        await self._repo.revoke_session(session_id)

    async def agrant_stepup_reauth(self, session: SessionRecord, password: str) -> datetime:
        if not verify_password(password, session.user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid password for step-up re-authentication",
            )
        valid_until = datetime.now(UTC) + timedelta(seconds=120)
        session.reauth_valid_until_utc = valid_until
        if self._repo is not None:
            await self._repo.set_stepup_reauth(session.session_id, valid_until)
        return valid_until

    async def aconsume_stepup_reauth(self, session: SessionRecord) -> bool:
        if self._repo is None:
            return self.consume_stepup_reauth(session)
        session.reauth_valid_until_utc = None
        return await self._repo.consume_stepup_reauth(session.session_id, datetime.now(UTC))

    def consume_ws_ticket(self, ticket: str, channel: str) -> WsTicketRecord | None:
        rec = self._ws_tickets.pop(ticket, None)
        if rec is None:
            return None
        if rec.channel != channel:
            return None
        if datetime.now(UTC) > rec.expires_at_utc:
            return None
        return rec

    def _create_otp_challenge(
        self,
        *,
        purpose: OtpPurpose,
        username: str | None,
        masked_email: str,
        is_decoy: bool = False,
    ) -> tuple[OtpChallengeRecord, str]:
        now = datetime.now(UTC)
        code = generate_otp_code()
        challenge = OtpChallengeRecord(
            challenge_id=secrets.token_urlsafe(24),
            purpose=purpose,
            username=username,
            masked_email=masked_email,
            code_hash=hash_otp(code),
            expires_at_utc=now + timedelta(seconds=OTP_TTL_SECONDS),
            resend_available_at_utc=now + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS),
            is_decoy=is_decoy,
        )
        self._otp_challenges[challenge.challenge_id] = challenge
        return challenge, code

    def initiate_signup(
        self,
        *,
        username: str,
        email: str,
        full_name: str,
        password: str,
        accepted_demo_terms: bool,
    ) -> tuple[OtpChallengeRecord, str, UserRecord]:
        """Register an unverified demo viewer account and issue a signup OTP."""
        if not accepted_demo_terms:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You must accept demo-only trading terms to register",
            )
        norm_username = username.strip()
        norm_email = email.strip().lower()
        if not _EMAIL_RE.match(norm_email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please provide a valid email address",
            )
        pwd_errors = validate_password_strength(password)
        if pwd_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="; ".join(pwd_errors),
            )
        if norm_username in self._users:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already registered",
            )
        for existing in self._users.values():
            if existing.email and existing.email.lower() == norm_email:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email address is already registered",
                )
        user = UserRecord(
            user_id=f"usr_{secrets.token_hex(6)}",
            username=norm_username,
            role=Role.VIEWER,
            password_hash=hash_password(password),
            email=norm_email,
            full_name=full_name.strip(),
            is_verified=False,
        )
        self._users[user.username] = user
        challenge, code = self._create_otp_challenge(
            purpose="signup",
            username=user.username,
            masked_email=mask_email(norm_email),
        )
        return challenge, code, user

    def initiate_password_reset(self, identifier: str) -> tuple[OtpChallengeRecord, str | None]:
        """Start a password reset OTP challenge without leaking account existence."""
        user = self._find_user_by_identifier(identifier)
        if user is None:
            masked = mask_email(identifier) if "@" in identifier else "u***@***.demo"
            challenge, _ = self._create_otp_challenge(
                purpose="password_reset",
                username=None,
                masked_email=masked,
                is_decoy=True,
            )
            return challenge, None
        masked = mask_email(user.email) if user.email else f"{user.username[:1]}***@local.demo"
        challenge, code = self._create_otp_challenge(
            purpose="password_reset",
            username=user.username,
            masked_email=masked,
            is_decoy=False,
        )
        return challenge, code

    def verify_otp(
        self, challenge_id: str, code: str
    ) -> tuple[OtpChallengeRecord, UserRecord | None, str | None]:
        """Verify an OTP challenge with expiry, lockout, and single-use guarantees."""
        challenge = self._otp_challenges.get(challenge_id)
        if challenge is None or challenge.consumed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already used verification challenge",
            )
        now = datetime.now(UTC)
        if now >= challenge.expires_at_utc:
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Verification code has expired. Please request a new code.",
            )
        if challenge.attempts >= challenge.max_attempts:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum verification attempts exceeded. Request a new code.",
            )
        if challenge.is_decoy or not verify_otp_hash(code, challenge.code_hash):
            challenge.attempts += 1
            remaining = max(challenge.max_attempts - challenge.attempts, 0)
            if remaining == 0:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Maximum verification attempts exceeded. Request a new code.",
                )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid verification code. {remaining} attempts remaining.",
            )
        challenge.consumed = True
        user = self._users.get(challenge.username) if challenge.username else None
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Associated account could not be found",
            )
        if challenge.purpose == "signup":
            user.is_verified = True
            return challenge, user, None
        token = secrets.token_urlsafe(32)
        self._reset_tokens[token] = PasswordResetTokenRecord(
            token=token,
            username=user.username,
            expires_at_utc=now + timedelta(seconds=RESET_TOKEN_TTL_SECONDS),
        )
        return challenge, user, token

    def resend_otp(self, challenge_id: str) -> tuple[OtpChallengeRecord, str | None]:
        """Rotate an unconsumed OTP challenge after the resend cooldown elapses."""
        challenge = self._otp_challenges.get(challenge_id)
        if challenge is None or challenge.consumed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already completed verification challenge",
            )
        now = datetime.now(UTC)
        if now < challenge.resend_available_at_utc:
            wait_sec = max(int((challenge.resend_available_at_utc - now).total_seconds()) + 1, 1)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {wait_sec}s before requesting another code.",
            )
        new_code = generate_otp_code()
        challenge.code_hash = hash_otp(new_code)
        challenge.attempts = 0
        challenge.expires_at_utc = now + timedelta(seconds=OTP_TTL_SECONDS)
        challenge.resend_available_at_utc = now + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS)
        return challenge, (None if challenge.is_decoy else new_code)

    def complete_password_reset(self, reset_token: str, new_password: str) -> UserRecord:
        """Atomically consume a single-use reset token, update password, and revoke sessions."""
        pwd_errors = validate_password_strength(new_password)
        if pwd_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="; ".join(pwd_errors),
            )
        rec = self._reset_tokens.pop(reset_token, None)
        if rec is None or datetime.now(UTC) >= rec.expires_at_utc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token",
            )
        user = self._users.get(rec.username)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Associated account could not be found",
            )
        user.password_hash = hash_password(new_password)
        self.revoke_user_sessions(user.username)
        return user

    async def ainitiate_signup(
        self,
        *,
        username: str,
        email: str,
        full_name: str,
        password: str,
        accepted_demo_terms: bool,
    ) -> tuple[OtpChallengeRecord, str, UserRecord, str]:
        if self._repo is None:
            challenge, code, user = self.initiate_signup(
                username=username,
                email=email,
                full_name=full_name,
                password=password,
                accepted_demo_terms=accepted_demo_terms,
            )
            return challenge, code, user, email.strip().lower()
        if not accepted_demo_terms:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You must accept demo-only trading terms to register",
            )
        norm_username = username.strip()
        norm_email = email.strip().lower()
        if not _EMAIL_RE.match(norm_email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please provide a valid email address",
            )
        pwd_errors = validate_password_strength(password)
        if pwd_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="; ".join(pwd_errors),
            )
        if await self._repo.get_user_by_username(norm_username) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already registered",
            )
        if await self._repo.get_user_by_email(norm_email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email address is already registered",
            )
        user = UserRecord(
            user_id=f"usr_{secrets.token_hex(6)}",
            username=norm_username,
            role=Role.VIEWER,
            password_hash=hash_password(password),
            email=norm_email,
            full_name=full_name.strip(),
            is_verified=False,
        )
        await self._repo.create_user(self._user_to_stored(user))
        now = datetime.now(UTC)
        code = generate_otp_code()
        stored_challenge = StoredOtpChallenge(
            challenge_id=secrets.token_urlsafe(24),
            purpose="signup",
            username=user.username,
            masked_email=mask_email(norm_email),
            code_hash=hash_otp(code),
            expires_at_utc=now + timedelta(seconds=OTP_TTL_SECONDS),
            resend_available_at_utc=now + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS),
            is_decoy=False,
        )
        await self._repo.create_otp_challenge(stored_challenge)
        return self._stored_to_otp(stored_challenge), code, user, norm_email

    async def ainitiate_password_reset(
        self, identifier: str
    ) -> tuple[OtpChallengeRecord, str | None, str | None]:
        if self._repo is None:
            user = self._find_user_by_identifier(identifier)
            challenge, code = self.initiate_password_reset(identifier)
            recipient = user.email if user is not None else None
            return challenge, code, recipient
        norm = identifier.strip()
        stored_user = await self._repo.get_user_by_username(norm)
        if stored_user is None and "@" in norm:
            stored_user = await self._repo.get_user_by_email(norm)
        now = datetime.now(UTC)
        code = generate_otp_code()
        if stored_user is None:
            masked = mask_email(norm) if "@" in norm else "u***@***.demo"
            decoy = StoredOtpChallenge(
                challenge_id=secrets.token_urlsafe(24),
                purpose="password_reset",
                username=None,
                masked_email=masked,
                code_hash=hash_otp(code),
                expires_at_utc=now + timedelta(seconds=OTP_TTL_SECONDS),
                resend_available_at_utc=now + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS),
                is_decoy=True,
            )
            await self._repo.create_otp_challenge(decoy)
            return self._stored_to_otp(decoy), None, None
        masked = (
            mask_email(stored_user.email)
            if stored_user.email
            else f"{stored_user.username[:1]}***@local.demo"
        )
        stored_challenge = StoredOtpChallenge(
            challenge_id=secrets.token_urlsafe(24),
            purpose="password_reset",
            username=stored_user.username,
            masked_email=masked,
            code_hash=hash_otp(code),
            expires_at_utc=now + timedelta(seconds=OTP_TTL_SECONDS),
            resend_available_at_utc=now + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS),
            is_decoy=False,
        )
        await self._repo.create_otp_challenge(stored_challenge)
        return self._stored_to_otp(stored_challenge), code, stored_user.email

    async def averify_otp(
        self, challenge_id: str, code: str
    ) -> tuple[OtpChallengeRecord, UserRecord | None, str | None]:
        if self._repo is None:
            return self.verify_otp(challenge_id, code)
        challenge = await self._repo.get_otp_challenge(challenge_id)
        if challenge is None or challenge.consumed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already used verification challenge",
            )
        now = datetime.now(UTC)
        if now >= challenge.expires_at_utc:
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Verification code has expired. Please request a new code.",
            )
        if challenge.attempts >= challenge.max_attempts:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Maximum verification attempts exceeded. Request a new code.",
            )
        if challenge.is_decoy or not verify_otp_hash(code, challenge.code_hash):
            attempts = await self._repo.increment_otp_attempts(challenge_id)
            remaining = max(challenge.max_attempts - attempts, 0)
            if remaining == 0:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Maximum verification attempts exceeded. Request a new code.",
                )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid verification code. {remaining} attempts remaining.",
            )
        await self._repo.consume_otp_challenge(challenge_id)
        stored_user = (
            await self._repo.get_user_by_username(challenge.username)
            if challenge.username
            else None
        )
        if stored_user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Associated account could not be found",
            )
        if challenge.purpose == "signup":
            await self._repo.mark_user_verified(stored_user.username)
            stored_user.is_verified = True
            return self._stored_to_otp(challenge), self._stored_to_user(stored_user), None
        token = secrets.token_urlsafe(32)
        await self._repo.store_reset_token(
            raw_token=token,
            username=stored_user.username,
            expires_at_utc=now + timedelta(seconds=RESET_TOKEN_TTL_SECONDS),
        )
        return self._stored_to_otp(challenge), self._stored_to_user(stored_user), token

    async def aresend_otp(
        self, challenge_id: str
    ) -> tuple[OtpChallengeRecord, str | None, str | None]:
        if self._repo is None:
            challenge, code = self.resend_otp(challenge_id)
            user = self._users.get(challenge.username) if challenge.username else None
            recipient = user.email if user is not None else None
            return challenge, code, recipient
        stored_challenge = await self._repo.get_otp_challenge(challenge_id)
        if stored_challenge is None or stored_challenge.consumed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or already completed verification challenge",
            )
        now = datetime.now(UTC)
        if now < stored_challenge.resend_available_at_utc:
            wait_sec = max(
                int((stored_challenge.resend_available_at_utc - now).total_seconds()) + 1, 1
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {wait_sec}s before requesting another code.",
            )
        new_code = generate_otp_code()
        await self._repo.rotate_otp_challenge(
            challenge_id,
            code_hash=hash_otp(new_code),
            expires_at_utc=now + timedelta(seconds=OTP_TTL_SECONDS),
            resend_available_at_utc=now + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS),
        )
        if stored_challenge.is_decoy or not stored_challenge.username:
            return self._stored_to_otp(stored_challenge), None, None
        stored_user = await self._repo.get_user_by_username(stored_challenge.username)
        recipient = stored_user.email if stored_user is not None else None
        return self._stored_to_otp(stored_challenge), new_code, recipient

    async def acomplete_password_reset(self, reset_token: str, new_password: str) -> UserRecord:
        if self._repo is None:
            return self.complete_password_reset(reset_token, new_password)
        pwd_errors = validate_password_strength(new_password)
        if pwd_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="; ".join(pwd_errors),
            )
        username = await self._repo.consume_reset_token(reset_token, datetime.now(UTC))
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token",
            )
        stored_user = await self._repo.get_user_by_username(username)
        if stored_user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Associated account could not be found",
            )
        new_hash = hash_password(new_password)
        await self._repo.update_user_password(username, new_hash)
        await self._repo.revoke_user_sessions(username)
        stored_user.password_hash = new_hash
        return self._stored_to_user(stored_user)


async def get_current_session(request: Request) -> SessionRecord:
    """FastAPI dependency returning authenticated SessionRecord or 401."""
    auth_service: AuthService = request.app.state.auth_service
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    session = await auth_service.aget_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return session


def require_csrf(
    session: SessionRecord = Depends(get_current_session),  # noqa: B008
    x_csrf_token: str | None = Header(default=None, alias=CSRF_HEADER_NAME),
) -> SessionRecord:
    """Require matching in-memory X-CSRF-Token on all mutating endpoints."""
    if not x_csrf_token or not hmac.compare_digest(x_csrf_token, session.csrf_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing or invalid X-CSRF-Token header",
        )
    return session


def require_operator(
    session: SessionRecord = Depends(require_csrf),  # noqa: B008
) -> SessionRecord:
    """Enforce operator role + CSRF on safety-mutating endpoints."""
    if session.user.role != Role.OPERATOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operator role required",
        )
    return session
