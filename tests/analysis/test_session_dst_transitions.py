"""Tests for DST-safe SessionCalendar active regimes and Friday/weekend cutoffs."""

from __future__ import annotations

from datetime import UTC, datetime

from app.market_data.sessions import SessionCalendar


def test_london_ny_overlap_uses_active_5s_regime() -> None:
    cal = SessionCalendar()
    overlap = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    state = cal.evaluate(overlap)
    assert "LONDON" in state.active_sessions
    assert "NEW_YORK" in state.active_sessions
    assert state.stale_regime == "ACTIVE_5S"
    assert cal.stale_threshold_seconds(overlap) == 5
    assert state.active_blackout is None


def test_saturday_reports_weekend_session_blackout() -> None:
    cal = SessionCalendar()
    sat = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)
    state = cal.evaluate(sat)
    assert state.active_blackout is not None
    assert state.active_blackout.kind == "SESSION"
