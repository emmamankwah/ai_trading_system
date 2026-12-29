"""Unit tests for DST-safe sessions, DataQualityValidator, CandleBuilder, and CalendarGuard."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.enums import Timeframe
from app.domain.market import EconomicEventDTO, TickEvent
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.candle_builder import CandleBuilder
from app.market_data.sessions import SessionCalendar
from app.market_data.validator import DataQualityValidator


@pytest.mark.unit
def test_session_calendar_dst_safe_rollover() -> None:
    cal = SessionCalendar()
    # Winter (EST, UTC-5): 17:00 NY == 22:00 UTC
    winter_roll = datetime(2026, 1, 14, 22, 0, tzinfo=UTC)
    ws = cal.evaluate(winter_roll)
    assert ws.active_blackout is not None
    assert ws.active_blackout.kind == "ROLLOVER"

    # Summer (EDT, UTC-4): 17:00 NY == 21:00 UTC
    summer_roll = datetime(2026, 7, 15, 21, 0, tzinfo=UTC)
    ss = cal.evaluate(summer_roll)
    assert ss.active_blackout is not None
    assert ss.active_blackout.kind == "ROLLOVER"

    # Friday 15:30 NY (EDT -> 19:30 UTC) -> FRIDAY_CUTOFF
    fri = datetime(2026, 7, 17, 19, 30, tzinfo=UTC)
    fs = cal.evaluate(fri)
    assert fs.active_blackout is not None
    assert fs.active_blackout.kind == "FRIDAY_CUTOFF"

    # Active London/NY overlap -> 5s threshold
    ldn_ny = datetime(2026, 7, 15, 14, 0, tzinfo=UTC)
    assert cal.stale_threshold_seconds(ldn_ny) == 5


@pytest.mark.unit
def test_data_quality_validator_checks_and_flash_spike_quarantine() -> None:
    now = datetime(2026, 7, 15, 14, 0, 10, tzinfo=UTC)
    v = DataQualityValidator()

    # Crossed quote rejected
    bad = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1005"),
        ask=Decimal("1.1000"),
        spread_pips=Decimal("-5"),
        ts_utc=now,
    )
    assert v.validate_tick(bad, now_utc=now).reject_reason == "CROSSED_QUOTE"

    # Stale tick rejected
    stale = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1000"),
        ask=Decimal("1.1001"),
        spread_pips=Decimal("1.0"),
        ts_utc=now - timedelta(seconds=10),
    )
    assert v.validate_tick(stale, now_utc=now, max_age_seconds=5).reject_reason == "STALE_TICK"

    # Valid baseline tick
    t1 = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1000"),
        ask=Decimal("1.1001"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    assert v.validate_tick(t1, now_utc=now).is_valid is True

    # Duplicate/non-monotonic timestamp rejected
    assert v.validate_tick(t1, now_utc=now).reject_reason == "NON_MONOTONIC_TIMESTAMP"

    # Flash spike quarantined on first tick, accepted on confirming 2nd tick within 1s
    t_spike_1 = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1500"),
        ask=Decimal("1.1501"),
        spread_pips=Decimal("1.0"),
        ts_utc=now + timedelta(milliseconds=200),
    )
    r1 = v.validate_tick(
        t_spike_1,
        now_utc=now + timedelta(milliseconds=200),
        median_spread=Decimal("0.0001"),
        atr_m1=Decimal("0.0005"),
    )
    assert r1.is_valid is False
    assert r1.quarantined is True
    assert r1.reject_reason == "ANOMALOUS_PRICE_SPIKE"

    t_spike_2 = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1501"),
        ask=Decimal("1.1502"),
        spread_pips=Decimal("1.0"),
        ts_utc=now + timedelta(milliseconds=800),
    )
    r2 = v.validate_tick(
        t_spike_2,
        now_utc=now + timedelta(milliseconds=800),
        median_spread=Decimal("0.0001"),
        atr_m1=Decimal("0.0005"),
    )
    assert r2.is_valid is True


@pytest.mark.unit
def test_candle_builder_completed_bar_invariant() -> None:
    cb = CandleBuilder(Timeframe.M1, point_size=Decimal("0.00001"))
    t0 = datetime(2026, 7, 15, 14, 0, 5, tzinfo=UTC)
    assert (
        cb.ingest_tick(
            TickEvent(
                symbol="EURUSD",
                bid=Decimal("1.10000"),
                ask=Decimal("1.10010"),
                spread_pips=Decimal("1.0"),
                ts_utc=t0,
            )
        )
        is None
    )
    forming = cb.get_forming("EURUSD")
    assert forming is not None and forming.is_complete is False

    # Tick in next minute rolls over and emits closed bar
    t1 = datetime(2026, 7, 15, 14, 1, 2, tzinfo=UTC)
    closed = cb.ingest_tick(
        TickEvent(
            symbol="EURUSD",
            bid=Decimal("1.10050"),
            ask=Decimal("1.10065"),
            spread_pips=Decimal("1.5"),
            ts_utc=t1,
        )
    )
    assert closed is not None
    assert closed.is_complete is True
    assert closed.open == Decimal("1.10000")
    assert closed.spread_max_pts == 10


@pytest.mark.unit
def test_economic_calendar_anti_look_ahead_and_tiered_blackout() -> None:
    sched = datetime(2026, 7, 15, 18, 0, tzinfo=UTC)
    ev = EconomicEventDTO(
        event_id="fomc-1",
        provider="fred",
        currency="USD",
        category="CENTRAL_BANK",
        impact="HIGH",
        title="FOMC Rate Decision",
        scheduled_time_utc=sched,
        released_time_utc=sched + timedelta(seconds=5),
        ingested_at_utc=sched + timedelta(seconds=10),
        actual="5.25%",
        forecast="5.25%",
        previous="5.25%",
    )
    guard = EconomicCalendarGuard()
    guard.add_event(ev)

    # Before ingestion -> actual must be redacted (no look-ahead)
    before = guard.list_events(as_of_utc=sched)
    assert before[0].actual is None

    # After ingestion -> actual visible
    after = guard.list_events(as_of_utc=sched + timedelta(seconds=30))
    assert after[0].actual == "5.25%"

    # Central bank blackout: -30/+60 minutes
    assert guard.is_blackout_active("USD", sched - timedelta(minutes=25)) is not None
    assert guard.is_blackout_active("USD", sched + timedelta(minutes=55)) is not None
    assert guard.is_blackout_active("USD", sched + timedelta(minutes=65)) is None
    assert guard.is_blackout_active("EUR", sched) is None
