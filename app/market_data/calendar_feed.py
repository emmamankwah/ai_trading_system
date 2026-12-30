"""Trust Zone 0 -> Zone 1 Economic Calendar feed sanitizer and polling worker.

Treats all external calendar JSON strictly as untrusted text, preserves anti-look-ahead
semantics, never imports `app.api` (import-linter boundary), and never fabricates events.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal, Protocol

import httpx

from app.domain.market import EconomicEventDTO
from app.market_data.calendar import EconomicCalendarGuard

logger = logging.getLogger(__name__)

_HTML_TAG_RE = re.compile(r"<[^>]*>")
_CTRL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")
_WHITESPACE_RE = re.compile(r"\s+")

_IMPACT_MAP: dict[str, Literal["LOW", "MEDIUM", "HIGH"]] = {
    "low": "LOW",
    "medium": "MEDIUM",
    "high": "HIGH",
}

_CENTRAL_BANK_KEYWORDS = (
    "fomc",
    "ecb",
    "boe",
    "boj",
    "federal reserve",
    "fed ",
    "interest rate",
    "monetary policy",
    "rate statement",
    "press conference",
    "cash rate",
    "central bank",
    "powell",
    "lagarde",
    "bailey",
    "ueda",
)

_MACRO_T1_KEYWORDS = (
    "cpi",
    "non-farm",
    "nonfarm",
    "nfp",
    "payroll",
    "unemployment",
    "gdp",
    "core pce",
    "pce price",
    "retail sales",
    "pmi",
    "ppi",
    "inflation",
)


class EventBroadcaster(Protocol):
    """Minimal WebSocket broadcast protocol avoiding `app.market_data -> app.api` imports."""

    async def broadcast(self, channel: str, event_type: str, payload: dict[str, Any]) -> None: ...


def _sanitize_text(raw: Any, *, max_len: int) -> str:
    if raw is None:
        return ""
    text = str(raw)
    text = _HTML_TAG_RE.sub(" ", text)
    text = _CTRL_CHAR_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    return text[:max_len]


def _classify_category(title: str) -> Literal["CENTRAL_BANK", "MACRO_T1", "MACRO_T2"]:
    lowered = title.lower()
    if any(kw in lowered for kw in _CENTRAL_BANK_KEYWORDS):
        return "CENTRAL_BANK"
    if any(kw in lowered for kw in _MACRO_T1_KEYWORDS):
        return "MACRO_T1"
    return "MACRO_T2"


def parse_faireconomy_events(
    raw_items: list[dict[str, Any]],
    *,
    allowed_currencies: set[str],
    ingested_at_utc: datetime,
    provider: str = "faireconomy",
) -> list[EconomicEventDTO]:
    """Parse and strictly sanitize ForexFactory / faireconomy weekly JSON items."""
    ingested = ingested_at_utc.astimezone(UTC)
    allowed = {c.upper() for c in allowed_currencies}
    deduped: dict[str, EconomicEventDTO] = {}

    for item in raw_items:
        if not isinstance(item, dict):
            continue
        currency = _sanitize_text(item.get("country"), max_len=8).upper()
        if currency not in allowed or len(currency) != 3 or not currency.isalpha():
            continue

        impact_key = _sanitize_text(item.get("impact"), max_len=16).lower()
        impact = _IMPACT_MAP.get(impact_key)
        if impact is None:
            continue

        title = _sanitize_text(item.get("title"), max_len=160)
        if not title:
            continue

        date_raw = item.get("date")
        if not isinstance(date_raw, str) or not date_raw.strip():
            continue
        try:
            parsed_dt = datetime.fromisoformat(date_raw.strip())
        except ValueError:
            continue
        if parsed_dt.tzinfo is None:
            continue
        sched_utc = parsed_dt.astimezone(UTC)

        forecast = _sanitize_text(item.get("forecast"), max_len=32) or None
        previous = _sanitize_text(item.get("previous"), max_len=32) or None
        actual = _sanitize_text(item.get("actual"), max_len=32) or None
        category = _classify_category(title)

        digest = hashlib.sha256(
            f"{provider}|{currency}|{sched_utc.isoformat()}|{title}".encode()
        ).hexdigest()[:24]

        deduped[digest] = EconomicEventDTO(
            event_id=digest,
            provider=provider,
            currency=currency,
            category=category,
            impact=impact,
            title=title,
            scheduled_time_utc=sched_utc,
            released_time_utc=sched_utc if actual is not None else None,
            ingested_at_utc=ingested,
            actual=actual,
            forecast=forecast,
            previous=previous,
        )

    events = list(deduped.values())
    events.sort(key=lambda ev: ev.scheduled_time_utc.astimezone(UTC))
    return events


@dataclass(frozen=True)
class CalendarFeedHealthSnapshot:
    """Non-blocking calendar feed health snapshot read by `/api/v1/system/health`."""

    last_refresh_utc: datetime | None
    events_count: int
    last_error: str | None


class CalendarFeedWorker:
    """Polls an HTTPS economic calendar JSON feed and updates `EconomicCalendarGuard`."""

    def __init__(
        self,
        *,
        feed_url: str,
        calendar_guard: EconomicCalendarGuard,
        ws_hub: EventBroadcaster,
        allowed_currencies: set[str],
        poll_interval_seconds: float = 900.0,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._feed_url = feed_url
        self._guard = calendar_guard
        self._ws_hub = ws_hub
        self._allowed_currencies = {c.upper() for c in allowed_currencies}
        self._poll_interval = poll_interval_seconds
        self._http_client = http_client
        self._owns_client = http_client is None
        self._last_fingerprint: tuple[tuple[str, str, str], ...] | None = None
        self._stop_event = asyncio.Event()
        self._last_refresh_utc: datetime | None = None
        self._events_count = 0
        self._last_error: str | None = None

    def health_snapshot(self) -> CalendarFeedHealthSnapshot:
        return CalendarFeedHealthSnapshot(
            last_refresh_utc=self._last_refresh_utc,
            events_count=self._events_count,
            last_error=self._last_error,
        )

    async def refresh_once(self, client: httpx.AsyncClient) -> int:
        """Fetch, sanitize, replace guard events, and broadcast WS event on change."""
        resp = await client.get(self._feed_url)
        resp.raise_for_status()
        payload = resp.json()
        if not isinstance(payload, list):
            raise ValueError("Calendar feed response must be a JSON list")

        now = datetime.now(UTC)
        events = parse_faireconomy_events(
            payload,
            allowed_currencies=self._allowed_currencies,
            ingested_at_utc=now,
        )
        count = self._guard.replace_events(events)
        self._last_refresh_utc = now
        self._events_count = count
        self._last_error = None
        fingerprint = tuple((ev.event_id, ev.actual or "", ev.forecast or "") for ev in events)
        if fingerprint != self._last_fingerprint:
            self._last_fingerprint = fingerprint
            await self._ws_hub.broadcast(
                "dashboard",
                "calendar.blackout.updated",
                {"events_count": count, "updated_at_utc": now.isoformat()},
            )
            logger.info("Economic calendar updated: %d events loaded", count)
        return count

    async def run(self) -> None:
        """Continuously refresh the economic calendar until stopped or cancelled."""
        client = self._http_client or httpx.AsyncClient(timeout=10.0)
        backoff = self._poll_interval
        try:
            while not self._stop_event.is_set():
                try:
                    await self.refresh_once(client)
                    backoff = self._poll_interval
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    self._last_error = str(exc)[:200]
                    retry_base = 60.0 if backoff >= self._poll_interval else backoff * 2.0
                    backoff = min(1800.0, max(60.0, retry_base))
                    logger.warning(
                        "Economic calendar fetch failed (%s); retrying in %.0fs",
                        exc,
                        backoff,
                    )
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=backoff)
                except TimeoutError:
                    continue
        finally:
            if self._owns_client:
                await client.aclose()

    def stop(self) -> None:
        self._stop_event.set()
