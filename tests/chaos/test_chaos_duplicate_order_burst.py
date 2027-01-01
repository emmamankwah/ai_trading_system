"""Chaos test: burst of duplicate idempotency keys admits exactly one execution."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from services.mt5_gateway.replay_ledger import TokenReplayError, TokenReplayLedger


def test_concurrent_duplicate_token_burst_allows_only_one_winner() -> None:
    ledger = TokenReplayLedger()

    def attempt(idx: int) -> bool:
        try:
            ledger.reserve(token_id="tok-same", idempotency_key=f"idem-{idx}")
            return True
        except TokenReplayError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(16)))
    assert sum(results) == 1
