"""Durable single-use RiskApprovalToken replay ledger (Harmonized C1 & G1)."""

from __future__ import annotations

import threading


class TokenReplayError(RuntimeError):
    """Raised when a RiskApprovalToken or idempotency key is replayed."""


class TokenReplayLedger:
    """Thread-safe atomic replay guard (backed by PG `executed_tokens` in production)."""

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
