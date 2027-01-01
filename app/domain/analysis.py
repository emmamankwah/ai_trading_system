"""Immutable technical analysis and support/resistance DTOs."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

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


class ModelMetadataDTO(BaseModel):
    """Immutable metadata describing a verified pure-NumPy ML model artifact."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    model_name: str
    model_version: str
    algorithm: str = "l2_softmax_numpy"
    feature_names: list[str]
    train_start_utc: datetime
    train_end_utc: datetime
    label_horizon_bars: int = Field(ge=1)
    label_threshold_bps: Decimal = Field(ge=0)
    oos_accuracy: Decimal = Field(ge=0, le=1)
    oos_macro_f1: Decimal = Field(ge=0, le=1)
    oos_log_loss: Decimal = Field(ge=0)
    artifact_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    status: Literal["CANDIDATE", "APPROVED_DEMO", "RETIRED"] = "CANDIDATE"


class MLPredictionDTO(BaseModel):
    """Immutable supervised ML directional prediction for a symbol/timeframe."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    timeframe: Timeframe
    model_name: str
    model_version: str
    predicted_class: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    probabilities: dict[str, Decimal] = Field(default_factory=dict)
    confidence: Decimal = Field(ge=0, le=1)
    feature_count: int = Field(ge=0)
    drift_detected: bool = False
    status: Literal["ok", "insufficient_data", "model_unavailable", "drifted"]
    predicted_at_utc: datetime


class FundamentalAssessmentDTO(BaseModel):
    """Deterministic macro and economic-calendar bias assessment (Zone 2)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    as_of_utc: datetime
    news_blackout_active: bool = False
    blocking_event_title: str | None = None
    bias_score: Decimal = Field(ge=-1, le=1)
    sentiment_label: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    generator_type: Literal["DETERMINISTIC", "LLM_ADVISORY"] = "DETERMINISTIC"
    rationale: str
    correlation_id: UUID
