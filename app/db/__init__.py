"""PostgreSQL 16 persistence layer, 22-table schema, and hash-chained audit trail."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

__all__ = [
    "AuditLogProtocol",
    "InMemoryAuditLog",
    "InMemoryTradingRepository",
    "PersistentAuditLog",
    "PersistentTradingRepository",
    "PostgresAuditLog",
    "PostgresTradingRepository",
    "SystemControlRepository",
    "TradingRepository",
    "open_persistent_stores",
]

from app.core.config import resolve_database_url
from app.db.audit import AuditLogProtocol, InMemoryAuditLog
from app.db.audit_repo import PersistentAuditLog, PostgresAuditLog
from app.db.system_control_repo import SystemControlRepository
from app.db.trading_repo import (
    InMemoryTradingRepository,
    PersistentTradingRepository,
    PostgresTradingRepository,
    TradingRepository,
)


@contextmanager
def open_persistent_stores() -> (
    Iterator[tuple[PersistentAuditLog | None, PersistentTradingRepository | None]]
):
    """Open PostgreSQL audit + trading repositories if DB_* or DATABASE_URL is configured."""
    env_path = Path(".env")
    if os.environ.get("AI_FOREX_DISABLE_DOTENV") != "1" and env_path.exists():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            key = k.strip()
            val = v.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val

    explicit = os.environ.get("API_DATABASE_URL") or os.environ.get("DATABASE_URL")
    from pydantic import SecretStr

    url = resolve_database_url(SecretStr(explicit) if explicit else None)
    if url is None:
        yield None, None
        return

    dsn = url.get_secret_value()
    audit = PersistentAuditLog(dsn)
    trading = PersistentTradingRepository(dsn)
    try:
        yield audit, trading
    finally:
        trading.close()
        audit.close()
