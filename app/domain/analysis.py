"""Immutable technical analysis and support/resistance DTOs."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import Timeframe


class SupportResistanceZone(BaseModel):
    """Shaded support/resistance price zone emitted by SupportResistanceAnalyzer."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    zone_low: Decimal
    zone_high: Decimal
    zone_type: Literal["support", "resistance"]
    touches: int = Field(ge=1)
    strength: float = Field(ge=0.0, le=1.0)
    timeframe: Timeframe


class TechnicalChecklistItem(BaseModel):
    """Single deterministic technical checklist item for dashboard display."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    key: str
    passed: bool | None
    label: str


class TechnicalSnapshotDTO(BaseModel):
    """Technical analysis snapshot aligned with frontend_spec.md §5.2."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    timeframe: Timeframe
    status: Literal["ok", "insufficient_data"]
    bars_available: int = Field(ge=0)
    bars_required: int = Field(ge=1)
    analyzer_version: str
    candle_open_time_utc: datetime | None = None
    trend: str | None = None
    trend_strength: str | None = None
    volatility_class: str | None = None
    market_condition: str | None = None
    checklist: list[TechnicalChecklistItem] = Field(default_factory=list)
    sr_zones: list[SupportResistanceZone] = Field(default_factory=list)
