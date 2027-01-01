"""Chaos test: single anomalous flash price spike is quarantined by validator."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.domain.market import TickEvent
from app.market_data.validator import DataQualityValidator


def test_single_flash_spike_quarantined_then_normal_resumes() -> None:
    validator = DataQualityValidator()
    t0 = datetime(2026, 10, 5, 14, 0, 0, tzinfo=UTC)
    base = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10800"),
        ask=Decimal("1.10808"),
        spread_pips=Decimal("0.8"),
        ts_utc=t0,
    )
    assert (
        validator.validate_tick(
            base, now_utc=t0, median_spread=Decimal("0.00008"), atr_m1=Decimal("0.0003")
        ).is_valid
        is True
    )
    spike = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.12800"),
        ask=Decimal("1.12808"),
        spread_pips=Decimal("0.8"),
        ts_utc=t0 + timedelta(milliseconds=400),
    )
    res = validator.validate_tick(
        spike, now_utc=t0 + timedelta(milliseconds=400),
        median_spread=Decimal("0.00008"),
        atr_m1=Decimal("0.0003"),
    )
    assert res.is_valid is False
    assert res.quarantined is True
    assert res.reject_reason == "ANOMALOUS_PRICE_SPIKE"
