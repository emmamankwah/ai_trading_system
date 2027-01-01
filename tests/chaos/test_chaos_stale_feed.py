"""Chaos test: stale feed ticks are deterministically rejected by Zone 1 validator."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.domain.market import TickEvent
from app.market_data.validator import DataQualityValidator


def test_stale_tick_burst_rejects_every_stale_quote() -> None:
    validator = DataQualityValidator()
    now = datetime(2026, 10, 5, 14, 0, 10, tzinfo=UTC)
    for age_s in (6, 10, 60, 3600):
        tick = TickEvent(
            symbol="EURUSD",
            bid=Decimal("1.10800"),
            ask=Decimal("1.10808"),
            spread_pips=Decimal("0.8"),
            ts_utc=now - timedelta(seconds=age_s),
        )
        res = validator.validate_tick(tick, now_utc=now, max_age_seconds=5)
        assert res.is_valid is False
        assert res.reject_reason == "STALE_TICK"


def test_feed_recovery_after_outage_accepts_fresh_tick() -> None:
    validator = DataQualityValidator()
    now = datetime(2026, 10, 5, 14, 0, 10, tzinfo=UTC)
    stale = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10800"),
        ask=Decimal("1.10808"),
        spread_pips=Decimal("0.8"),
        ts_utc=now - timedelta(seconds=30),
    )
    assert validator.validate_tick(stale, now_utc=now).is_valid is False
    fresh = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10810"),
        ask=Decimal("1.10818"),
        spread_pips=Decimal("0.8"),
        ts_utc=now - timedelta(seconds=1),
    )
    assert validator.validate_tick(fresh, now_utc=now).is_valid is True
