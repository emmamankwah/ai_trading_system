"""Async PostgreSQL repository protocol and implementation for auth persistence."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal, Protocol

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import (
    AuthOtpChallengeORM,
    AuthResetTokenORM,
    AuthSessionORM,
    AuthUserORM,
)
from app.domain.enums import Role

OtpPurpose = Literal["signup", "password_reset"]


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@dataclass
class StoredUser:
    user_id: str
    username: str
    role: Role
    password_hash: str
    email: str | None = None
    full_name: str | None = None
    is_verified: bool = True


@dataclass
class StoredSession:
    session_id: str
    user: StoredUser
    csrf_token: str
    expires_at_utc: datetime
    reauth_valid_until_utc: datetime | None = None


@dataclass
class StoredOtpChallenge:
    challenge_id: str
    purpose: OtpPurpose
    username: str | None
    masked_email: str
    code_hash: str
    expires_at_utc: datetime
    resend_available_at_utc: datetime
    attempts: int = 0
    max_attempts: int = 5
    consumed: bool = False
    is_decoy: bool = False


class AuthRepository(Protocol):
    """Abstract async persistence contract for users, sessions, OTPs, and resets."""

    async def upsert_user(self, user: StoredUser) -> None: ...
    async def create_user(self, user: StoredUser) -> None: ...
    async def get_user_by_username(self, username: str) -> StoredUser | None: ...
    async def get_user_by_email(self, email: str) -> StoredUser | None: ...
    async def mark_user_verified(self, username: str) -> None: ...
    async def update_user_password(self, username: str, password_hash: str) -> None: ...
    async def create_session(self, session: StoredSession) -> None: ...
    async def get_session(self, session_id: str) -> StoredSession | None: ...
    async def revoke_session(self, session_id: str) -> None: ...
    async def revoke_user_sessions(self, username: str) -> int: ...
    async def set_stepup_reauth(self, session_id: str, valid_until_utc: datetime) -> None: ...
    async def consume_stepup_reauth(self, session_id: str, now_utc: datetime) -> bool: ...
    async def create_otp_challenge(self, challenge: StoredOtpChallenge) -> None: ...
    async def get_otp_challenge(self, challenge_id: str) -> StoredOtpChallenge | None: ...
    async def increment_otp_attempts(self, challenge_id: str) -> int: ...
    async def consume_otp_challenge(self, challenge_id: str) -> None: ...
    async def rotate_otp_challenge(
        self,
        challenge_id: str,
        *,
        code_hash: str,
        expires_at_utc: datetime,
        resend_available_at_utc: datetime,
    ) -> None: ...
    async def store_reset_token(
        self, *, raw_token: str, username: str, expires_at_utc: datetime
    ) -> None: ...
    async def consume_reset_token(self, raw_token: str, now_utc: datetime) -> str | None: ...


def _to_stored_user(row: AuthUserORM) -> StoredUser:
    return StoredUser(
        user_id=row.user_id,
        username=row.username,
        role=Role(row.role),
        password_hash=row.password_hash,
        email=row.email,
        full_name=row.full_name,
        is_verified=row.is_verified,
    )


class PostgresAuthRepository:
    """SQLAlchemy 2.0 async PostgreSQL implementation of `AuthRepository`."""

    def __init__(self, session_maker: async_sessionmaker[AsyncSession]) -> None:
        self._session_maker = session_maker

    async def upsert_user(self, user: StoredUser) -> None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            existing = await db.scalar(
                select(AuthUserORM).where(AuthUserORM.username == user.username)
            )
            if existing is None:
                db.add(
                    AuthUserORM(
                        user_id=user.user_id,
                        username=user.username,
                        email=user.email,
                        full_name=user.full_name,
                        role=user.role.value,
                        password_hash=user.password_hash,
                        is_verified=user.is_verified,
                        created_at_utc=now,
                        updated_at_utc=now,
                    )
                )
            else:
                existing.role = user.role.value
                existing.password_hash = user.password_hash
                existing.email = user.email
                existing.full_name = user.full_name
                existing.is_verified = user.is_verified
                existing.updated_at_utc = now
            await db.commit()

    async def create_user(self, user: StoredUser) -> None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            db.add(
                AuthUserORM(
                    user_id=user.user_id,
                    username=user.username,
                    email=user.email,
                    full_name=user.full_name,
                    role=user.role.value,
                    password_hash=user.password_hash,
                    is_verified=user.is_verified,
                    created_at_utc=now,
                    updated_at_utc=now,
                )
            )
            await db.commit()

    async def get_user_by_username(self, username: str) -> StoredUser | None:
        async with self._session_maker() as db:
            row = await db.scalar(select(AuthUserORM).where(AuthUserORM.username == username))
            return _to_stored_user(row) if row is not None else None

    async def get_user_by_email(self, email: str) -> StoredUser | None:
        lower = email.strip().lower()
        async with self._session_maker() as db:
            row = await db.scalar(
                select(AuthUserORM).where(func.lower(AuthUserORM.email) == lower)
            )
            return _to_stored_user(row) if row is not None else None

    async def mark_user_verified(self, username: str) -> None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            await db.execute(
                update(AuthUserORM)
                .where(AuthUserORM.username == username)
                .values(is_verified=True, updated_at_utc=now)
            )
            await db.commit()

    async def update_user_password(self, username: str, password_hash: str) -> None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            await db.execute(
                update(AuthUserORM)
                .where(AuthUserORM.username == username)
                .values(password_hash=password_hash, updated_at_utc=now)
            )
            await db.commit()

    async def create_session(self, session: StoredSession) -> None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            db.add(
                AuthSessionORM(
                    session_id=session.session_id,
                    user_id=session.user.user_id,
                    csrf_token=session.csrf_token,
                    expires_at_utc=session.expires_at_utc,
                    reauth_valid_until_utc=session.reauth_valid_until_utc,
                    created_at_utc=now,
                )
            )
            await db.commit()

    async def get_session(self, session_id: str) -> StoredSession | None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            stmt = (
                select(AuthSessionORM, AuthUserORM)
                .join(AuthUserORM, AuthSessionORM.user_id == AuthUserORM.user_id)
                .where(AuthSessionORM.session_id == session_id)
            )
            pair = (await db.execute(stmt)).first()
            if pair is None:
                return None
            sess_row, user_row = pair
            if now >= sess_row.expires_at_utc:
                await db.execute(
                    delete(AuthSessionORM).where(AuthSessionORM.session_id == session_id)
                )
                await db.commit()
                return None
            return StoredSession(
                session_id=sess_row.session_id,
                user=_to_stored_user(user_row),
                csrf_token=sess_row.csrf_token,
                expires_at_utc=sess_row.expires_at_utc,
                reauth_valid_until_utc=sess_row.reauth_valid_until_utc,
            )

    async def revoke_session(self, session_id: str) -> None:
        async with self._session_maker() as db:
            await db.execute(delete(AuthSessionORM).where(AuthSessionORM.session_id == session_id))
            await db.commit()

    async def revoke_user_sessions(self, username: str) -> int:
        async with self._session_maker() as db:
            user_id = await db.scalar(
                select(AuthUserORM.user_id).where(AuthUserORM.username == username)
            )
            if user_id is None:
                return 0
            result = await db.execute(
                delete(AuthSessionORM).where(AuthSessionORM.user_id == user_id)
            )
            await db.commit()
            return int(result.rowcount or 0)  # type: ignore[attr-defined]

    async def set_stepup_reauth(self, session_id: str, valid_until_utc: datetime) -> None:
        async with self._session_maker() as db:
            await db.execute(
                update(AuthSessionORM)
                .where(AuthSessionORM.session_id == session_id)
                .values(reauth_valid_until_utc=valid_until_utc)
            )
            await db.commit()

    async def consume_stepup_reauth(self, session_id: str, now_utc: datetime) -> bool:
        async with self._session_maker() as db:
            row = await db.scalar(
                select(AuthSessionORM).where(AuthSessionORM.session_id == session_id)
            )
            if row is None:
                return False
            valid_until = row.reauth_valid_until_utc
            row.reauth_valid_until_utc = None
            await db.commit()
            return valid_until is not None and now_utc <= valid_until

    async def create_otp_challenge(self, challenge: StoredOtpChallenge) -> None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            db.add(
                AuthOtpChallengeORM(
                    challenge_id=challenge.challenge_id,
                    purpose=challenge.purpose,
                    username=challenge.username,
                    masked_email=challenge.masked_email,
                    code_hash=challenge.code_hash,
                    expires_at_utc=challenge.expires_at_utc,
                    resend_available_at_utc=challenge.resend_available_at_utc,
                    attempts=challenge.attempts,
                    max_attempts=challenge.max_attempts,
                    consumed=challenge.consumed,
                    is_decoy=challenge.is_decoy,
                    created_at_utc=now,
                )
            )
            await db.commit()

    async def get_otp_challenge(self, challenge_id: str) -> StoredOtpChallenge | None:
        async with self._session_maker() as db:
            row = await db.scalar(
                select(AuthOtpChallengeORM).where(
                    AuthOtpChallengeORM.challenge_id == challenge_id
                )
            )
            if row is None:
                return None
            purpose: OtpPurpose = "signup" if row.purpose == "signup" else "password_reset"
            return StoredOtpChallenge(
                challenge_id=row.challenge_id,
                purpose=purpose,
                username=row.username,
                masked_email=row.masked_email,
                code_hash=row.code_hash,
                expires_at_utc=row.expires_at_utc,
                resend_available_at_utc=row.resend_available_at_utc,
                attempts=row.attempts,
                max_attempts=row.max_attempts,
                consumed=row.consumed,
                is_decoy=row.is_decoy,
            )

    async def increment_otp_attempts(self, challenge_id: str) -> int:
        async with self._session_maker() as db:
            row = await db.scalar(
                select(AuthOtpChallengeORM).where(
                    AuthOtpChallengeORM.challenge_id == challenge_id
                )
            )
            if row is None:
                return 0
            row.attempts += 1
            count = row.attempts
            await db.commit()
            return count

    async def consume_otp_challenge(self, challenge_id: str) -> None:
        async with self._session_maker() as db:
            await db.execute(
                update(AuthOtpChallengeORM)
                .where(AuthOtpChallengeORM.challenge_id == challenge_id)
                .values(consumed=True)
            )
            await db.commit()

    async def rotate_otp_challenge(
        self,
        challenge_id: str,
        *,
        code_hash: str,
        expires_at_utc: datetime,
        resend_available_at_utc: datetime,
    ) -> None:
        async with self._session_maker() as db:
            await db.execute(
                update(AuthOtpChallengeORM)
                .where(AuthOtpChallengeORM.challenge_id == challenge_id)
                .values(
                    code_hash=code_hash,
                    attempts=0,
                    expires_at_utc=expires_at_utc,
                    resend_available_at_utc=resend_available_at_utc,
                )
            )
            await db.commit()

    async def store_reset_token(
        self, *, raw_token: str, username: str, expires_at_utc: datetime
    ) -> None:
        now = datetime.now(UTC)
        async with self._session_maker() as db:
            db.add(
                AuthResetTokenORM(
                    token_hash=_hash_reset_token(raw_token),
                    username=username,
                    expires_at_utc=expires_at_utc,
                    consumed_at_utc=None,
                    created_at_utc=now,
                )
            )
            await db.commit()

    async def consume_reset_token(self, raw_token: str, now_utc: datetime) -> str | None:
        digest = _hash_reset_token(raw_token)
        async with self._session_maker() as db:
            row = await db.scalar(
                select(AuthResetTokenORM).where(AuthResetTokenORM.token_hash == digest)
            )
            if row is None or row.consumed_at_utc is not None:
                return None
            if now_utc >= row.expires_at_utc:
                return None
            row.consumed_at_utc = now_utc
            username = row.username
            await db.commit()
            return username
