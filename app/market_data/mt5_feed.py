"""Async market data feed worker polling the isolated MT5 Demo Gateway over loopback HTTP.

Never imports `MetaTrader5`, never handles broker credentials, and never fabricates prices.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import httpx

from app.core.event_bus import EventBus
from app.domain.enums import ExecutionMode, Timeframe
from app.domain.events import EventEnvelope
from app.domain.market import CandleEvent, InstrumentDTO, TickEvent
from app.market_data.calendar_feed import EventBroadcaster
from app.market_data.candle_builder import CandleBuilder
from app.market_data.store import MarketDataStore
from app.market_data.validator import DataQualityValidator

logger = logging.getLogger(__name__)

STANDARD_TIMEFRAMES: tuple[Timeframe, ...] = (
    Timeframe.M1,
    Timeframe.M5,
    Timeframe.M15,
    Timeframe.H1,
    Timeframe.H4,
    Timeframe.D1,
)


def _point_size_for(inst: InstrumentDTO) -> Decimal:
    return Decimal("10") ** (-inst.price_digits)


def _spread_pips(bid: Decimal, ask: Decimal, pip_size: Decimal) -> Decimal:
    return ((ask - bid) / pip_size).quantize(Decimal("0.1"))


def _tick_ws_payload(tick: TickEvent) -> dict[str, Any]:
    return {
        "symbol": tick.symbol,
        "bid": str(tick.bid),
        "ask": str(tick.ask),
        "spread_pips": str(tick.spread_pips),
        "ts_utc": tick.ts_utc.isoformat(),
        "is_stale": tick.is_stale,
        "stale_threshold_ms": tick.stale_threshold_ms,
    }


def _detect_whole_hour_offset(broker_ts_utc: datetime, now_utc: datetime) -> int:
    """Return whole-hour offset seconds (broker_time - real_utc) if within [-12h, +14h].

    MT5 brokers (e.g. MetaQuotes-Demo) often encode server local time (UTC+2/UTC+3)
    inside epoch timestamps. Normalizing only the whole-hour offset preserves
    stale-tick, future-skew, and monotonicity checks in DataQualityValidator.
    """
    diff_sec = (broker_ts_utc - now_utc).total_seconds()
    hours = round(diff_sec / 3600.0)
    if -12 <= hours <= 14 and abs(diff_sec - hours * 3600.0) <= 30.0:
        return int(hours * 3600)
    return 0


@dataclass(frozen=True)
class MT5FeedHealthSnapshot:
    """Non-blocking health snapshot read by `/api/v1/system/health`."""

    gateway_reachable: bool
    demo_verified: bool
    account_login_masked: str | None
    margin_mode: str | None
    demo_checks: list[dict[str, object]] | None
    last_gateway_ok_utc: datetime | None
    last_tick_utc: datetime | None
    backfilled_bars: int
    last_error: str | None


class MT5MarketFeedWorker:
    """Fetches completed historical candles and live ticks from `services/mt5_gateway`."""

    def __init__(
        self,
        *,
        gateway_url: str,
        market_store: MarketDataStore,
        ws_hub: EventBroadcaster,
        poll_interval_seconds: float = 1.0,
        backfill_bars: int = 250,
        timeframes: tuple[Timeframe, ...] = STANDARD_TIMEFRAMES,
        validator: DataQualityValidator | None = None,
        http_client: httpx.AsyncClient | None = None,
        event_bus: EventBus | None = None,
        execution_mode: ExecutionMode = ExecutionMode.PAPER_SIM,
    ) -> None:
        self._gateway_url = gateway_url.rstrip("/")
        self._store = market_store
        self._ws_hub = ws_hub
        self._poll_interval = poll_interval_seconds
        self._backfill_bars = backfill_bars
        self._timeframes = timeframes
        self._validator = validator or DataQualityValidator()
        self._http_client = http_client
        self._owns_client = http_client is None
        self._event_bus = event_bus
        self._execution_mode = execution_mode
        self._builders: dict[tuple[str, Timeframe], CandleBuilder] = {}
        self._backfilled = False
        self._broker_offset_seconds: int | None = None
        self._stop_event = asyncio.Event()
        self._gateway_reachable = False
        self._demo_verified = False
        self._account_login_masked: str | None = None
        self._margin_mode: str | None = None
        self._demo_checks: list[dict[str, object]] | None = None
        self._last_gateway_ok_utc: datetime | None = None
        self._last_tick_utc: datetime | None = None
        self._backfilled_bars = 0
        self._last_error: str | None = None
        self._last_health_poll_utc: datetime | None = None

    def health_snapshot(self) -> MT5FeedHealthSnapshot:
        return MT5FeedHealthSnapshot(
            gateway_reachable=self._gateway_reachable,
            demo_verified=self._demo_verified,
            account_login_masked=self._account_login_masked,
            margin_mode=self._margin_mode,
            demo_checks=list(self._demo_checks) if self._demo_checks is not None else None,
            last_gateway_ok_utc=self._last_gateway_ok_utc,
            last_tick_utc=self._last_tick_utc,
            backfilled_bars=self._backfilled_bars,
            last_error=self._last_error,
        )

    async def poll_gateway_health(self, client: httpx.AsyncClient) -> bool:
        """Query the gateway's read-only `/v1/health` endpoint and update snapshot."""
        resp = await client.get(f"{self._gateway_url}/v1/health")
        resp.raise_for_status()
        data = resp.json()
        now = datetime.now(UTC)
        self._gateway_reachable = True
        self._demo_verified = bool(isinstance(data, dict) and data.get("status") == "ok")
        if isinstance(data, dict):
            login_masked = data.get("account_login_masked")
            self._account_login_masked = str(login_masked) if login_masked is not None else None
            margin_mode = data.get("margin_mode")
            self._margin_mode = str(margin_mode) if margin_mode is not None else None
            checks = data.get("checks")
            if isinstance(checks, list):
                self._demo_checks = [c for c in checks if isinstance(c, dict)]
        self._last_gateway_ok_utc = now
        self._last_health_poll_utc = now
        self._last_error = None
        return self._demo_verified

    def _normalize_ts(self, broker_ts_utc: datetime, now_utc: datetime) -> datetime:
        if self._broker_offset_seconds is None:
            detected = _detect_whole_hour_offset(broker_ts_utc, now_utc)
            if detected != 0:
                self._broker_offset_seconds = detected
                logger.info(
                    "Detected MT5 broker server clock offset (%+dh from UTC); normalizing",
                    detected // 3600,
                )
            else:
                return broker_ts_utc
        return broker_ts_utc - timedelta(seconds=self._broker_offset_seconds)

    def _get_builder(self, inst: InstrumentDTO, tf: Timeframe) -> CandleBuilder:
        key = (inst.symbol, tf)
        builder = self._builders.get(key)
        if builder is None:
            builder = CandleBuilder(tf, point_size=_point_size_for(inst))
            self._builders[key] = builder
        return builder

    async def backfill_once(self, client: httpx.AsyncClient) -> int:
        """Backfill completed historical bars for all active instruments and timeframes."""
        inserted = 0
        instruments = [i for i in self._store.list_instruments() if i.is_active]
        for inst in instruments:
            for tf in self._timeframes:
                resp = await client.get(
                    f"{self._gateway_url}/v1/market/rates",
                    params={
                        "symbol": inst.broker_symbol,
                        "timeframe": tf.value,
                        "count": self._backfill_bars,
                    },
                )
                resp.raise_for_status()
                rows = resp.json()
                for row in rows:
                    candle = CandleEvent(
                        symbol=inst.symbol,
                        timeframe=tf,
                        open_time_utc=datetime.fromisoformat(row["open_time_utc"]).astimezone(UTC),
                        open=Decimal(str(row["open"])),
                        high=Decimal(str(row["high"])),
                        low=Decimal(str(row["low"])),
                        close=Decimal(str(row["close"])),
                        tick_volume=int(row["tick_volume"]),
                        spread_open_pts=row.get("spread_pts"),
                        spread_max_pts=row.get("spread_pts"),
                        spread_close_pts=row.get("spread_pts"),
                        spread_quality="mt5_min_only",
                        is_complete=True,
                    )
                    self._store.record_candle(candle)
                    inserted += 1
        self._backfilled = True
        self._backfilled_bars = inserted
        self._last_error = None
        logger.info("Backfilled %d completed candles from MT5 gateway", inserted)
        return inserted

    async def poll_ticks_once(self, client: httpx.AsyncClient) -> int:
        """Fetch and validate one tick per active instrument, broadcasting valid ticks."""
        accepted = 0
        instruments = [i for i in self._store.list_instruments() if i.is_active]
        for inst in instruments:
            resp = await client.get(
                f"{self._gateway_url}/v1/market/tick",
                params={"symbol": inst.broker_symbol},
            )
            if resp.status_code == 404:
                continue
            resp.raise_for_status()
            data = resp.json()
            bid = Decimal(str(data["bid"]))
            ask = Decimal(str(data["ask"]))
            now_utc = datetime.now(UTC)
            raw_ts_utc = datetime.fromisoformat(data["ts_utc"]).astimezone(UTC)
            ts_utc = self._normalize_ts(raw_ts_utc, now_utc)
            tick = TickEvent(
                symbol=inst.symbol,
                bid=bid,
                ask=ask,
                spread_pips=_spread_pips(bid, ask, inst.pip_size),
                ts_utc=ts_utc,
            )
            verdict = self._validator.validate_tick(tick, now_utc=now_utc)
            if not verdict.is_valid:
                logger.debug(
                    "Rejected tick for %s: %s", inst.symbol, verdict.reject_reason
                )
                continue
            self._store.record_tick(tick)
            accepted += 1
            if self._event_bus is not None:
                await self._event_bus.publish(
                    EventEnvelope(
                        event_type="market.tick.valid",
                        idempotency_key=f"tick:{tick.symbol}:{tick.ts_utc.isoformat()}",
                        source_service="mt5_market_feed",
                        execution_mode=self._execution_mode,
                        payload=tick,
                    )
                )
            for tf in self._timeframes:
                closed = self._get_builder(inst, tf).ingest_tick(tick)
                if closed is not None:
                    self._store.record_candle(closed)
                    if self._event_bus is not None:
                        await self._event_bus.publish(
                            EventEnvelope(
                                event_type="market.candle.closed",
                                idempotency_key=(
                                    f"candle:{closed.symbol}:{closed.timeframe.value}:"
                                    f"{closed.open_time_utc.isoformat()}"
                                ),
                                source_service="mt5_market_feed",
                                execution_mode=self._execution_mode,
                                payload=closed,
                            )
                        )
                    await self._ws_hub.broadcast(
                        "market",
                        "market.candle.closed",
                        closed.model_dump(mode="json"),
                    )
            await self._ws_hub.broadcast("market", "market.tick.valid", _tick_ws_payload(tick))
        if accepted > 0:
            self._last_tick_utc = datetime.now(UTC)
            self._last_error = None
        return accepted

    async def run(self) -> None:
        """Continuously backfill (once) and poll ticks until cancelled or stopped."""
        client = self._http_client or httpx.AsyncClient(timeout=5.0)
        backoff = self._poll_interval
        try:
            while not self._stop_event.is_set():
                try:
                    now = datetime.now(UTC)
                    if (
                        self._last_health_poll_utc is None
                        or (now - self._last_health_poll_utc).total_seconds() >= 15.0
                    ):
                        await self.poll_gateway_health(client)
                    if not self._backfilled:
                        await self.backfill_once(client)
                    await self.poll_ticks_once(client)
                    backoff = self._poll_interval
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    self._gateway_reachable = False
                    self._demo_verified = False
                    self._last_error = str(exc)[:200]
                    logger.warning(
                        "MT5 gateway unreachable or returned error (%s); retrying in %.1fs",
                        exc,
                        backoff,
                    )
                    backoff = min(15.0, max(1.0, backoff * 2.0))
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=backoff)
                except TimeoutError:
                    continue
        finally:
            if self._owns_client:
                await client.aclose()

    def stop(self) -> None:
        self._stop_event.set()
