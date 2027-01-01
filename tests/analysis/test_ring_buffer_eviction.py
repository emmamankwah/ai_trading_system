"""Tests for MarketDataStore ring-buffer eviction and completed-candle invariant."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.market_data.store import MarketDataStore


def test_ring_buffer_keeps_only_most_recent_max_candles() -> None:
    store = MarketDataStore(max_candles=5)
    t0 = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
    for i in range(9):
        store.record_candle(
            CandleEvent(
                symbol="EURUSD",
                timeframe=Timeframe.M15,
                open_time_utc=t0 + timedelta(minutes=15 * i),
                open=Decimal("1.10000"),
                high=Decimal("1.10050"),
                low=Decimal("1.09950"),
                close=Decimal(f"1.100{i}0"),
                tick_volume=100,
                is_complete=True,
            )
        )
    bars = store.get_candles("EURUSD", Timeframe.M15, limit=20)
    assert len(bars) == 5
    assert bars[0].close == Decimal("1.10040")
    assert bars[-1].close == Decimal("1.10080")


def test_incomplete_candle_rejected_by_store() -> None:
    store = MarketDataStore()
    with pytest.raises(ValueError, match="completed"):
        store.record_candle(
            CandleEvent(
                symbol="EURUSD",
                timeframe=Timeframe.M15,
                open_time_utc=datetime(2026, 10, 5, 12, 0, tzinfo=UTC),
                open=Decimal("1.10000"),
                high=Decimal("1.10010"),
                low=Decimal("1.09990"),
                close=Decimal("1.10005"),
                tick_volume=5,
                is_complete=False,
            )
        )
