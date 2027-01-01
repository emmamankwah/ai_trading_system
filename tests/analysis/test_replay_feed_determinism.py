"""Tests for HistoricalReplayFeed warmup silence and EventBus emission counts."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.core.event_bus import AsyncIOEventBus
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.market_data.replay_feed import HistoricalReplayFeed
from app.market_data.store import MarketDataStore


def _make_bars(count: int) -> list[CandleEvent]:
    t0 = datetime(2026, 10, 1, 0, 0, tzinfo=UTC)
    return [
        CandleEvent(
            symbol="EURUSD",
            timeframe=Timeframe.M15,
            open_time_utc=t0 + timedelta(minutes=15 * i),
            open=Decimal("1.10000"),
            high=Decimal("1.10050"),
            low=Decimal("1.09950"),
            close=Decimal("1.10010"),
            tick_volume=100,
            is_complete=True,
        )
        for i in range(count)
    ]


def test_replay_feed_emits_only_post_warmup_completed_bars() -> None:
    store = MarketDataStore()
    bus = AsyncIOEventBus()
    feed = HistoricalReplayFeed(market_store=store, event_bus=bus)
    bars = _make_bars(15)
    emitted = asyncio.run(feed.replay_bars(bars, warmup_bars=10))
    assert emitted == 5
    assert len(store.get_candles("EURUSD", Timeframe.M15, limit=50)) == 15
