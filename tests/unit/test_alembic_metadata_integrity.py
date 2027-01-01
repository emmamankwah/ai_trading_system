"""Unit test validating SQLAlchemy Base metadata registers core trading and audit tables."""

from __future__ import annotations

from app.db import models  # noqa: F401
from app.db.base import Base


def test_sqlalchemy_metadata_registers_required_tables() -> None:
    tables = set(Base.metadata.tables.keys())
    expected = {"audit_log", "system_control", "orders", "positions", "executed_tokens"}
    assert expected.issubset(tables)
    assert len(tables) >= 27
