"""Event-driven TechnicalAnalysisService subscribing to `market.candle.closed`."""

from __future__ import annotations

from typing import Any

from app.analysis.snapshot import build_technical_snapshot
from app.core.event_bus import EventBus
from app.domain.analysis import TechnicalSnapshotDTO
from app.domain.enums import Timeframe
from app.domain.events import EventEnvelope
from app.domain.market import CandleEvent
from app.market_data.store import MarketDataStore


class TechnicalAnalysisService:
    """Computes and caches TechnicalSnapshotDTO whenever a completed candle arrives."""

    def __init__(
        self,
        *,
        market_store: MarketDataStore,
        event_bus: EventBus,
        timeframes: tuple[Timeframe, ...] = (Timeframe.M15, Timeframe.H1),
        bars_required: int = 200,
    ) -> None:
        self._store = market_store
        self._bus = event_bus
        self._timeframes = frozenset(timeframes)
        self._bars_required = bars_required
        self._latest: dict[tuple[str, Timeframe], TechnicalSnapshotDTO] = {}

    def register(self) -> None:
        self._bus.subscribe("market.candle.closed", self.handle_candle_closed)

    def get_latest(self, symbol: str, timeframe: Timeframe) -> TechnicalSnapshotDTO | None:
        return self._latest.get((symbol, timeframe))

    async def handle_candle_closed(self, event: EventEnvelope[Any]) -> None:
        candle = event.payload
        if not isinstance(candle, CandleEvent) or not candle.is_complete:
            return
        if candle.timeframe not in self._timeframes:
            return

        bars = self._store.get_candles(candle.symbol, candle.timeframe, limit=500)
        snapshot = build_technical_snapshot(
            candle.symbol,
            candle.timeframe,
            bars,
            bars_required=self._bars_required,
        )
        self._latest[(candle.symbol, candle.timeframe)] = snapshot

        out_event = EventEnvelope(
            event_type="analysis.technical.completed",
            correlation_id=event.correlation_id,
            causation_id=event.event_id,
            idempotency_key=(
                f"ta:{candle.symbol}:{candle.timeframe.value}:{candle.open_time_utc.isoformat()}"
            ),
            source_service="technical_analysis_service",
            execution_mode=event.execution_mode,
            payload=snapshot,
        )
        await self._bus.publish(out_event)
