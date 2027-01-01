"""Security test: step-up re-authentication token is strictly single-use."""

from __future__ import annotations

from app.api.auth import AuthService, UserRecord, hash_password
from app.domain.enums import Role


def test_stepup_reauth_is_consumed_after_first_use() -> None:
    user = UserRecord(
        user_id="op-1",
        username="op",
        role=Role.OPERATOR,
        password_hash=hash_password("OpSecret!123"),
    )
    auth = AuthService(users={"op": user})
    session = auth.create_session(user)
    assert auth.consume_stepup_reauth(session) is False

    auth.grant_stepup_reauth(session, "OpSecret!123")
    assert auth.consume_stepup_reauth(session) is True
    assert auth.consume_stepup_reauth(session) is False
