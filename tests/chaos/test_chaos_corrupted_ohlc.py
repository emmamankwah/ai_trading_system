"""Chaos test: corrupted ticks (crossed, zero, future, non-monotonic) fail closed."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.market import TickEvent
from app.market_data.validator import DataQualityValidator


@pytest.mark.parametrize(
    "bid,ask,offset_s,expected",
    [
        ("1.10810", "1.10800", 0, "CROSSED_QUOTE"),
        ("0", "1.10800", 0, "INVALID_PRICE"),
        ("-1.1000", "1.10800", 0, "INVALID_PRICE"),
        ("1.10800", "1.10808", 15, "FUTURE_TIMESTAMP"),
    ],
)
def test_corrupted_ticks_are_rejected(
    bid: str, ask: str, offset_s: int, expected: str
) -> None:
    validator = DataQualityValidator()
    now = datetime(2026, 10, 5, 14, 0, 0, tzinfo=UTC)
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal(bid),
        ask=Decimal(ask),
        spread_pips=Decimal("0.8"),
        ts_utc=now + timedelta(seconds=offset_s),
    )
    res = validator.validate_tick(tick, now_utc=now)
    assert res.is_valid is False
    assert res.reject_reason == expected


def test_non_monotonic_timestamp_rejected() -> None:
    validator = DataQualityValidator()
    t0 = datetime(2026, 10, 5, 14, 0, 5, tzinfo=UTC)
    first = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.10800"),
        ask=Decimal("1.10808"),
        spread_pips=Decimal("0.8"),
        ts_utc=t0,
    )
    replay = first.model_copy(update={"ts_utc": t0 - timedelta(seconds=1)})
    assert validator.validate_tick(first, now_utc=t0).is_valid is True
    res = validator.validate_tick(replay, now_utc=t0)
    assert res.is_valid is False
    assert res.reject_reason == "NON_MONOTONIC_TIMESTAMP"
