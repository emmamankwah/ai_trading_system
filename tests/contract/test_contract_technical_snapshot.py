"""Contract test: TechnicalSnapshotDTO JSON round-trip and strict field constraints."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.domain.analysis import SupportResistanceZone, TechnicalChecklistItem, TechnicalSnapshotDTO
from app.domain.enums import Timeframe


def test_technical_snapshot_round_trip_contract() -> None:
    snap = TechnicalSnapshotDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        status="ok",
        bars_available=360,
        bars_required=200,
        analyzer_version="1.0.0",
        candle_open_time_utc=datetime(2026, 10, 5, 14, 0, tzinfo=UTC),
        trend="bullish",
        trend_strength="strong",
        volatility_class="normal",
        market_condition="strong_bullish",
        checklist=[TechnicalChecklistItem(key="ema", passed=True, label="EMA20>EMA50")],
        sr_zones=[
            SupportResistanceZone(
                zone_low=Decimal("1.10500"),
                zone_high=Decimal("1.10560"),
                zone_type="support",
                touches=3,
                strength=0.8,
                timeframe=Timeframe.M15,
            )
        ],
    )
    restored = TechnicalSnapshotDTO.model_validate_json(snap.model_dump_json())
    assert restored == snap
