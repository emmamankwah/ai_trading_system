"""Unit and API tests for the live Economic Calendar sanitizer, worker, and blackout routes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings
from app.domain.market import EconomicEventDTO
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.calendar_feed import CalendarFeedWorker, parse_faireconomy_events


class _RecordingBroadcaster:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, dict[str, Any]]] = []

    async def broadcast(self, channel: str, event_type: str, payload: dict[str, Any]) -> None:
        self.events.append((channel, event_type, payload))


@pytest.mark.unit
def test_parse_faireconomy_sanitizes_filters_and_classifies() -> None:
    ingested = datetime(2026, 12, 30, 3, 0, tzinfo=UTC)
    raw: list[dict[str, Any]] = [
        {
            "title": "<b>FOMC</b>\nRate Statement\x00",
            "country": "usd",
            "date": "2026-12-30T14:00:00-05:00",
            "impact": "High",
            "forecast": "4.25%<script>",
            "previous": "4.50%",
        },
        {
            "title": "Core CPI m/m",
            "country": "EUR",
            "date": "2026-12-31T08:00:00+00:00",
            "impact": "Medium",
            "forecast": "0.3%",
            "previous": "0.2%",
        },
        {
            "title": "Housing Starts",
            "country": "GBP",
            "date": "2026-12-31T09:30:00+00:00",
            "impact": "Low",
            "forecast": "",
            "previous": "1.2%",
        },
        {
            "title": "Bank Holiday",
            "country": "USD",
            "date": "2026-12-31T00:00:00+00:00",
            "impact": "Holiday",
        },
        {
            "title": "RBA Cash Rate",
            "country": "AUD",
            "date": "2026-12-31T03:30:00+00:00",
            "impact": "High",
        },
        {
            "title": "Naive Timestamp Event",
            "country": "USD",
            "date": "2026-12-31T10:00:00",
            "impact": "High",
        },
    ]

    events = parse_faireconomy_events(
        raw,
        allowed_currencies={"EUR", "GBP", "USD", "JPY"},
        ingested_at_utc=ingested,
    )
    assert len(events) == 3

    # Sorted chronologically: 19:00 UTC (14:00-05:00), 08:00 UTC next day, 09:30 UTC next day
    fomc, cpi, housing = events
    assert fomc.currency == "USD"
    assert fomc.category == "CENTRAL_BANK"
    assert fomc.impact == "HIGH"
    assert fomc.title == "FOMC Rate Statement"
    assert "<" not in fomc.title
    assert "\x00" not in fomc.title
    assert fomc.forecast == "4.25%"
    assert fomc.scheduled_time_utc == datetime(2026, 12, 30, 19, 0, tzinfo=UTC)

    assert cpi.category == "MACRO_T1"
    assert cpi.impact == "MEDIUM"

    assert housing.category == "MACRO_T2"
    assert housing.impact == "LOW"
    assert housing.forecast is None

    # Deterministic event_id across repeated parses
    events_again = parse_faireconomy_events(
        raw,
        allowed_currencies={"EUR", "GBP", "USD", "JPY"},
        ingested_at_utc=ingested + timedelta(minutes=5),
    )
    assert [e.event_id for e in events_again] == [e.event_id for e in events]


@pytest.mark.asyncio
async def test_calendar_worker_tiered_blackouts_and_broadcast_dedupe() -> None:
    payload = [
        {
            "title": "ECB Press Conference",
            "country": "EUR",
            "date": "2026-12-30T13:00:00+00:00",
            "impact": "High",
            "forecast": "",
            "previous": "",
        },
        {
            "title": "US NFP Payrolls",
            "country": "USD",
            "date": "2026-12-30T15:00:00+00:00",
            "impact": "High",
            "forecast": "180K",
            "previous": "175K",
        },
        {
            "title": "JPY Trade Balance",
            "country": "JPY",
            "date": "2026-12-30T23:00:00+00:00",
            "impact": "Low",
            "forecast": "",
            "previous": "",
        },
    ]

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    guard = EconomicCalendarGuard()
    hub = _RecordingBroadcaster()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        worker = CalendarFeedWorker(
            feed_url="https://example.com/calendar.json",
            calendar_guard=guard,
            ws_hub=hub,
            allowed_currencies={"EUR", "USD", "JPY"},
            http_client=client,
        )
        assert await worker.refresh_once(client) == 3
        assert len(hub.events) == 1
        assert hub.events[0][0] == "dashboard"
        assert hub.events[0][1] == "calendar.blackout.updated"

        # Identical payload -> no duplicate broadcast
        assert await worker.refresh_once(client) == 3
        assert len(hub.events) == 1

    # Verify tiered blackout windows
    ecb_time = datetime(2026, 12, 30, 13, 0, tzinfo=UTC)
    nfp_time = datetime(2026, 12, 30, 15, 0, tzinfo=UTC)
    jpy_time = datetime(2026, 12, 30, 23, 0, tzinfo=UTC)

    # CENTRAL_BANK: -30/+60m
    assert guard.is_blackout_active_any({"EUR"}, ecb_time - timedelta(minutes=29)) is not None
    assert guard.is_blackout_active_any({"EUR"}, ecb_time + timedelta(minutes=59)) is not None
    assert guard.is_blackout_active_any({"EUR"}, ecb_time + timedelta(minutes=61)) is None

    # MACRO_T1: -20/+30m
    assert guard.is_blackout_active_any({"USD"}, nfp_time - timedelta(minutes=19)) is not None
    assert guard.is_blackout_active_any({"USD"}, nfp_time + timedelta(minutes=29)) is not None
    assert guard.is_blackout_active_any({"USD"}, nfp_time + timedelta(minutes=31)) is None

    # MACRO_T2: -10/+10m
    assert guard.is_blackout_active_any({"JPY"}, jpy_time - timedelta(minutes=9)) is not None
    assert guard.is_blackout_active_any({"JPY"}, jpy_time + timedelta(minutes=11)) is None

    # next_blackout picks earliest HIGH/MEDIUM upcoming window
    upcoming = guard.next_blackout({"EUR", "USD", "JPY"}, ecb_time + timedelta(hours=1))
    assert upcoming is not None
    assert upcoming.currency == "USD"
    assert upcoming.title == "US NFP Payrolls"


@pytest.mark.asyncio
async def test_calendar_worker_handles_429_without_fabricating_events() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="rate limited")

    guard = EconomicCalendarGuard()
    hub = _RecordingBroadcaster()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        worker = CalendarFeedWorker(
            feed_url="https://example.com/calendar.json",
            calendar_guard=guard,
            ws_hub=hub,
            allowed_currencies={"EUR", "USD"},
            http_client=client,
        )
        with pytest.raises(httpx.HTTPStatusError):
            await worker.refresh_once(client)
    assert guard.list_events(as_of_utc=datetime.now(UTC)) == []
    assert hub.events == []


@pytest.mark.unit
def test_api_settings_rejects_non_https_calendar_url() -> None:
    with pytest.raises(ValueError, match="https://"):
        ApiControlSettings(calendar_feed_url="http://nfs.faireconomy.media/ff_calendar.json")


@pytest.mark.unit
def test_calendar_api_default_empty_and_session_blackouts(tmp_path: Path) -> None:
    cfg = ApiControlSettings(
        app_env="local_dev",
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    app = create_app(settings=cfg)
    tc = TestClient(app)

    # Default calendar_feed_enabled=False keeps endpoint empty
    assert cfg.calendar_feed_enabled is False
    assert tc.get("/api/v1/calendar/events").json() == []

    now = datetime.now(UTC)
    guard: EconomicCalendarGuard = app.state.calendar_guard
    guard.replace_events(
        [
            EconomicEventDTO(
                event_id="ev-future",
                provider="faireconomy",
                currency="USD",
                category="MACRO_T1",
                impact="HIGH",
                title="Future CPI",
                scheduled_time_utc=now + timedelta(hours=3),
                ingested_at_utc=now,
            ),
            EconomicEventDTO(
                event_id="ev-now",
                provider="faireconomy",
                currency="EUR",
                category="CENTRAL_BANK",
                impact="HIGH",
                title="Live ECB Rate",
                scheduled_time_utc=now,
                ingested_at_utc=now,
            ),
        ]
    )

    events = tc.get("/api/v1/calendar/events").json()
    assert [e["event_id"] for e in events] == ["ev-now", "ev-future"]

    session = tc.get("/api/v1/market/session").json()
    # active_blackout may be SESSION/ROLLOVER/FRIDAY_CUTOFF depending on clock;
    # if market is open it must be NEWS for ev-now.
    if session["active_blackout"] is not None:
        if session["active_blackout"]["kind"] == "NEWS":
            assert "Live ECB Rate" in session["active_blackout"]["label"]
    assert session["next_blackout"] is not None
    assert session["next_blackout"]["kind"] == "NEWS"
    assert "Future CPI" in session["next_blackout"]["label"]
