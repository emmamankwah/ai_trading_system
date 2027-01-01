"""Unit tests for SignalRegistry ring-buffer eviction and filtering."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.enums import Timeframe
from app.domain.strategy import HybridSignalDTO
from app.strategies.registry import SignalRegistry


@pytest.mark.unit
def test_signal_registry_evicts_oldest_and_filters() -> None:
    reg = SignalRegistry(max_items=2)
    s1 = HybridSignalDTO(
        correlation_id=uuid4(),
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        action="BUY",
        technical_bias="BULLISH",
        confidence=Decimal("0.7"),
    )
    s2 = HybridSignalDTO(
        correlation_id=uuid4(),
        symbol="GBPUSD",
        timeframe=Timeframe.M15,
        action="SELL",
        technical_bias="BEARISH",
        confidence=Decimal("0.8"),
    )
    s3 = HybridSignalDTO(
        correlation_id=uuid4(),
        symbol="USDJPY",
        timeframe=Timeframe.M15,
        action="HOLD",
        technical_bias="NEUTRAL",
        confidence=Decimal("0.3"),
    )
    reg.record(s1)
    reg.record(s2)
    reg.record(s3)
    assert reg.count == 2
    assert reg.get(s1.correlation_id) is None
    assert len(reg.list_recent(symbol="GBPUSD")) == 1
    assert len(reg.list_recent(action="HOLD")) == 1
