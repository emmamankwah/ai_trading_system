"""Property invariants for TokenReplayLedger idempotency key deduplication."""

from __future__ import annotations

import pytest

from services.mt5_gateway.replay_ledger import TokenReplayError, TokenReplayLedger


@pytest.mark.parametrize("count", [1, 5, 15])
def test_replay_ledger_accepts_first_and_rejects_all_duplicates(count: int) -> None:
    ledger = TokenReplayLedger()
    for i in range(count):
        ledger.reserve(token_id=f"tok-{i}", idempotency_key=f"idem-{i}")
        with pytest.raises(TokenReplayError):
            ledger.reserve(token_id=f"tok-{i}", idempotency_key=f"idem-new-{i}")
        with pytest.raises(TokenReplayError):
            ledger.reserve(token_id=f"tok-new-{i}", idempotency_key=f"idem-{i}")


def test_replay_ledger_allows_new_keys_independently() -> None:
    ledger = TokenReplayLedger()
    ledger.reserve(token_id="t1", idempotency_key="k1")
    ledger.reserve(token_id="t2", idempotency_key="k2")
    with pytest.raises(TokenReplayError):
        ledger.reserve(token_id="t1", idempotency_key="k3")
