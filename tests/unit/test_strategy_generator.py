"""Unit tests for HybridStrategyGenerator idempotency key and zero-lot-size invariant."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.analysis import TechnicalChecklistItem, TechnicalSnapshotDTO
from app.domain.enums import Side, Timeframe
from app.domain.market import InstrumentDTO, TickEvent
from app.strategies.generator import HybridStrategyGenerator


@pytest.mark.unit
def test_strategy_generator_emits_unsigned_proposal_without_lot_size() -> None:
    now = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)
    snap = TechnicalSnapshotDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        status="ok",
        bars_available=250,
        bars_required=200,
        analyzer_version="phase2-v1",
        candle_open_time_utc=now,
        trend="bullish",
        trend_strength="strong",
        volatility_class="normal",
        market_condition="strong_bullish",
        checklist=[
            TechnicalChecklistItem(key="k1", passed=True, label="1"),
            TechnicalChecklistItem(key="k2", passed=True, label="2"),
            TechnicalChecklistItem(key="k3", passed=True, label="3"),
        ],
    )
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.08500"),
        ask=Decimal("1.08510"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    inst = InstrumentDTO(
        symbol="EURUSD",
        display_symbol="EUR/USD",
        broker_symbol="EURUSD",
        base_ccy="EUR",
        quote_ccy="USD",
        pip_size=Decimal("0.0001"),
        price_digits=5,
        contract_size=Decimal("100000"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10.00"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.0"),
    )
    gen = HybridStrategyGenerator()
    p1 = gen.generate(
        snapshot=snap,
        tick=tick,
        instrument=inst,
        correlation_id=uuid4(),
        atr_price=Decimal("0.00120"),
        now_utc=now,
    )
    p2 = gen.generate(
        snapshot=snap,
        tick=tick,
        instrument=inst,
        correlation_id=uuid4(),
        atr_price=Decimal("0.00120"),
        now_utc=now,
    )
    assert p1 is not None and p2 is not None
    assert p1.side == Side.BUY
    assert p1.idempotency_key == p2.idempotency_key
    assert "lot_size" not in p1.model_dump()
    assert not hasattr(p1, "lot_size")
