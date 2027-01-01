"""Tests for CandleBuilder UTC alignment, rollover closing, and OHLC aggregation."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.domain.enums import Timeframe
from app.domain.market import TickEvent
from app.market_data.candle_builder import CandleBuilder, floor_candle_time


def test_floor_candle_time_aligns_m15_boundaries() -> None:
    ts = datetime(2026, 10, 5, 14, 14, 59, tzinfo=UTC)
    assert floor_candle_time(ts, Timeframe.M15) == datetime(2026, 10, 5, 14, 0, tzinfo=UTC)


def test_candle_builder_emits_closed_bar_on_rollover() -> None:
    cb = CandleBuilder(Timeframe.M15)
    t1 = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10800"),
        ask=Decimal("1.10808"),
        spread_pips=Decimal("0.8"),
        ts_utc=datetime(2026, 10, 5, 14, 1, 0, tzinfo=UTC),
    )
    t2 = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10850"),
        ask=Decimal("1.10860"),
        spread_pips=Decimal("1.0"),
        ts_utc=datetime(2026, 10, 5, 14, 10, 0, tzinfo=UTC),
    )
    t3 = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10820"),
        ask=Decimal("1.10828"),
        spread_pips=Decimal("0.8"),
        ts_utc=datetime(2026, 10, 5, 14, 15, 0, tzinfo=UTC),
    )
    assert cb.ingest_tick(t1) is None
    assert cb.ingest_tick(t2) is None
    closed = cb.ingest_tick(t3)
    assert closed is not None
    assert closed.is_complete is True
    assert closed.open == Decimal("1.10800")
    assert closed.high == Decimal("1.10850")
    assert closed.low == Decimal("1.10800")
    assert closed.close == Decimal("1.10850")
    assert closed.tick_volume == 2
