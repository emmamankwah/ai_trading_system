"""Unit test verifying ClockSkewWatchdog boundary right at exact 2000ms limit."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.monitoring.clock_watchdog import ClockSkewWatchdog


@pytest.mark.unit
def test_clock_skew_watchdog_accepts_exact_boundary() -> None:
    now = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)
    wd = ClockSkewWatchdog(max_skew_ms=2000)
    assert wd.check(host_utc=now, reference_utc=now + timedelta(milliseconds=2000)).ok is True
    assert wd.check(host_utc=now, reference_utc=now - timedelta(milliseconds=2000)).ok is True
    assert wd.check(host_utc=now, reference_utc=now + timedelta(milliseconds=2001)).ok is False
