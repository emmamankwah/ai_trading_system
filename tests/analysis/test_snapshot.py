"""Tests for build_technical_snapshot (live technical analysis on /markets)."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.analysis.snapshot import build_technical_snapshot
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent


def _make_bars(count: int) -> list[CandleEvent]:
    start = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)
    bars: list[CandleEvent] = []
    for i in range(count):
        base = 1.0800 + i * 0.0001 + math.sin(i / 4.0) * 0.0012
        o = Decimal(f"{base:.5f}")
        c = Decimal(f"{base + 0.00008:.5f}")
        h = Decimal(f"{max(base, base + 0.00008) + 0.00025:.5f}")
        low = Decimal(f"{min(base, base + 0.00008) - 0.00025:.5f}")
        bars.append(
            CandleEvent(
                symbol="EURUSD",
                timeframe=Timeframe.M15,
                open_time_utc=start + timedelta(minutes=15 * i),
                open=o,
                high=h,
                low=low,
                close=c,
                tick_volume=25,
                is_complete=True,
            )
        )
    return bars


def test_snapshot_insufficient_data_fails_closed() -> None:
    snap = build_technical_snapshot("EURUSD", Timeframe.M15, _make_bars(50))
    assert snap.status == "insufficient_data"
    assert snap.bars_available == 50
    assert snap.bars_required == 200
    assert snap.checklist == []
    assert snap.sr_zones == []


def test_snapshot_computes_trend_volatility_checklist_and_sr_zones() -> None:
    bars = _make_bars(250)
    snap = build_technical_snapshot("EURUSD", Timeframe.M15, bars)
    assert snap.status == "ok"
    assert snap.bars_available == 250
    assert snap.trend is not None
    assert snap.trend_strength is not None
    assert snap.volatility_class is not None
    assert snap.market_condition is not None
    assert len(snap.checklist) == 5
    keys = {item.key for item in snap.checklist}
    assert "ema_20_above_50" in keys
    assert "close_above_ema_200" in keys
    assert "rsi_neutral_zone" in keys
    assert "macd_bullish_hist" in keys
    assert "volatility_tradable" in keys
    assert snap.candle_open_time_utc == bars[-1].open_time_utc
