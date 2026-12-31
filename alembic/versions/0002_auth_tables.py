"""Add persisted auth, session, OTP challenge, and reset token tables.

Revision ID: 0002_auth_tables
Revises: 0001_initial_schema
Create Date: 2026-12-31
"""

from __future__ import annotations

from alembic import op
from app.db import models  # noqa: F401
from app.db.base import Base

revision = "0002_auth_tables"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None

_AUTH_TABLES = (
    "auth_users",
    "auth_sessions",
    "auth_otp_challenges",
    "auth_reset_tokens",
)


def upgrade() -> None:
    bind = op.get_bind()
    for table_name in _AUTH_TABLES:
        Base.metadata.tables[table_name].create(bind=bind, checkfirst=True)


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in reversed(_AUTH_TABLES):
        Base.metadata.tables[table_name].drop(bind=bind, checkfirst=True)
