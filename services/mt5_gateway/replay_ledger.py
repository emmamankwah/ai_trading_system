"""Durable single-use RiskApprovalToken replay ledger (Harmonized C1 & G1)."""

from __future__ import annotations

import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path


class TokenReplayError(RuntimeError):
    """Raised when a RiskApprovalToken or idempotency key is replayed."""


class TokenReplayLedger:
    """Thread-safe atomic replay guard (in-memory for fast CI unit tests)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._token_ids: set[str] = set()
        self._idempotency_keys: set[str] = set()

    def reserve(self, *, token_id: str, idempotency_key: str) -> None:
        """Atomically record token_id and idempotency_key before calling mt5.order_send()."""
        with self._lock:
            if token_id in self._token_ids:
                raise TokenReplayError(f"Replayed token_id={token_id}")
            if idempotency_key in self._idempotency_keys:
                raise TokenReplayError(f"Replayed idempotency_key={idempotency_key}")
            self._token_ids.add(token_id)
            self._idempotency_keys.add(idempotency_key)


class PersistentTokenReplayLedger:
    """SQLite-backed durable replay ledger surviving gateway process restarts."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self._db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS executed_tokens (
                    token_id TEXT PRIMARY KEY,
                    idempotency_key TEXT UNIQUE NOT NULL,
                    consumed_at_utc TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def reserve(self, *, token_id: str, idempotency_key: str) -> None:
        with self._lock:
            try:
                with sqlite3.connect(self._db_path) as conn:
                    conn.execute(
                        "INSERT INTO executed_tokens (token_id, idempotency_key, consumed_at_utc) "
                        "VALUES (?, ?, ?)",
                        (token_id, idempotency_key, datetime.now(UTC).isoformat()),
                    )
                    conn.commit()
            except sqlite3.IntegrityError as exc:
                raise TokenReplayError(
                    f"Replayed token_id={token_id} or idempotency_key={idempotency_key}"
                ) from exc
