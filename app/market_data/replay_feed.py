"""Deterministic HistoricalReplayFeed for offline/weekend paper_sim pipeline testing."""

from __future__ import annotations

from decimal import Decimal

from app.core.event_bus import EventBus
from app.domain.enums import ExecutionMode
from app.domain.events import EventEnvelope
from app.domain.market import CandleEvent, TickEvent
from app.market_data.store import MarketDataStore


class HistoricalReplayFeed:
    """Replays completed historical candles and derived Bid/Ask ticks onto the EventBus."""

    def __init__(
        self,
        *,
        market_store: MarketDataStore,
        event_bus: EventBus,
        execution_mode: ExecutionMode = ExecutionMode.PAPER_SIM,
        default_spread_pips: Decimal = Decimal("1.0"),
    ) -> None:
        self._store = market_store
        self._bus = event_bus
        self._mode = execution_mode
        self._default_spread_pips = default_spread_pips

    async def replay_bars(
        self,
        bars: list[CandleEvent],
        *,
        warmup_bars: int = 200,
    ) -> int:
        """Record warmup candles silently, then emit tick + candle events for remaining bars."""
        completed = [b for b in bars if b.is_complete]
        emitted = 0
        for idx, bar in enumerate(completed):
            self._store.record_candle(bar)
            inst = self._store.get_instrument(bar.symbol)
            pip_size = inst.pip_size if inst is not None else Decimal("0.0001")
            spread = self._default_spread_pips * pip_size
            tick = TickEvent(
                symbol=bar.symbol,
                bid=bar.close,
                ask=bar.close + spread,
                spread_pips=self._default_spread_pips,
                ts_utc=bar.open_time_utc,
            )
            self._store.record_tick(tick)
            if idx < warmup_bars:
                continue

            await self._bus.publish(
                EventEnvelope(
                    event_type="market.tick.valid",
                    idempotency_key=f"replay:tick:{bar.symbol}:{bar.open_time_utc.isoformat()}",
                    source_service="historical_replay_feed",
                    execution_mode=self._mode,
                    payload=tick,
                )
            )
            await self._bus.publish(
                EventEnvelope(
                    event_type="market.candle.closed",
                    idempotency_key=(
                        f"replay:candle:{bar.symbol}:{bar.timeframe.value}:"
                        f"{bar.open_time_utc.isoformat()}"
                    ),
                    source_service="historical_replay_feed",
                    execution_mode=self._mode,
                    payload=bar,
                )
            )
            emitted += 1
        return emitted
