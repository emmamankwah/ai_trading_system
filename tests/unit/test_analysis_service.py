"""Unit tests for TechnicalAnalysisService EventBus subscription and caching."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest

from app.analysis.service import TechnicalAnalysisService
from app.core.event_bus import AsyncIOEventBus
from app.domain.analysis import TechnicalSnapshotDTO
from app.domain.enums import ExecutionMode, Timeframe
from app.domain.events import EventEnvelope
from app.domain.market import CandleEvent
from app.market_data.store import MarketDataStore


@pytest.mark.unit
@pytest.mark.asyncio
async def test_technical_analysis_service_publishes_snapshot_on_closed_candle() -> None:
    store = MarketDataStore()
    bus = AsyncIOEventBus()
    svc = TechnicalAnalysisService(market_store=store, event_bus=bus, timeframes=(Timeframe.M15,))
    svc.register()

    received: list[TechnicalSnapshotDTO] = []

    async def on_ta(ev: EventEnvelope[Any]) -> None:
        assert isinstance(ev.payload, TechnicalSnapshotDTO)
        received.append(ev.payload)

    bus.subscribe("analysis.technical.completed", on_ta)

    start = datetime(2026, 7, 1, 0, 0, tzinfo=UTC)
    for i in range(210):
        mid = Decimal("1.08000") + Decimal(i) * Decimal("0.00010")
        bar = CandleEvent(
            symbol="EURUSD",
            timeframe=Timeframe.M15,
            open_time_utc=start + timedelta(minutes=15 * i),
            open=mid - Decimal("0.00010"),
            high=mid + Decimal("0.00025"),
            low=mid - Decimal("0.00025"),
            close=mid + Decimal("0.00010"),
            tick_volume=100,
            is_complete=True,
        )
        store.record_candle(bar)
        if i == 209:
            await bus.publish(
                EventEnvelope(
                    event_type="market.candle.closed",
                    idempotency_key=f"c:{i}",
                    source_service="test",
                    execution_mode=ExecutionMode.PAPER_SIM,
                    payload=bar,
                )
            )

    assert len(received) == 1
    assert received[0].status == "ok"
    assert svc.get_latest("EURUSD", Timeframe.M15) == received[0]
