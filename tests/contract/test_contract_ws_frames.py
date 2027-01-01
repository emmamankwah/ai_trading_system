"""Contract test: AuthService mints single-use channel-bound WebSocket tickets."""

from __future__ import annotations

from app.api.auth import AuthService, UserRecord, hash_password
from app.domain.enums import Role


def test_ws_ticket_mint_and_single_use_consume() -> None:
    user = UserRecord(
        user_id="op-1",
        username="operator",
        role=Role.OPERATOR,
        password_hash=hash_password("DemoPass123!"),
    )
    auth = AuthService(users={"operator": user})
    rec = auth.mint_ws_ticket(user, "dashboard")
    assert len(rec.ticket) >= 32
    assert auth.consume_ws_ticket(rec.ticket, "market") is None  # popped on first attempt
    rec2 = auth.mint_ws_ticket(user, "dashboard")
    consumed = auth.consume_ws_ticket(rec2.ticket, "dashboard")
    assert consumed is not None
    assert consumed.user.username == "operator"
    assert auth.consume_ws_ticket(rec2.ticket, "dashboard") is None
