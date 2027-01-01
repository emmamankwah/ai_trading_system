"""Unit tests for MarketDataStore median_spread_pips rolling calculation."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.domain.market import TickEvent
from app.market_data.store import MarketDataStore


@pytest.mark.unit
def test_market_store_computes_rolling_median_spread() -> None:
    store = MarketDataStore()
    assert store.median_spread_pips("EURUSD") is None
    now = datetime.now(UTC)
    for sp in ("0.8", "1.0", "1.2", "5.0", "0.9"):
        store.record_tick(
            TickEvent(
                symbol="EURUSD",
                bid=Decimal("1.08500"),
                ask=Decimal("1.08510"),
                spread_pips=Decimal(sp),
                ts_utc=now,
            )
        )
    assert store.median_spread_pips("EURUSD") == Decimal("1.0")
