"""Immutable market data, session, and economic calendar DTOs (Decimal precision)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import Timeframe


class InstrumentDTO(BaseModel):
    """Canonical Forex instrument specification loaded from `config/pairs.yaml`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    display_symbol: str
    broker_symbol: str
    base_ccy: str = Field(pattern=r"^[A-Z]{3}$")
    quote_ccy: str = Field(pattern=r"^[A-Z]{3}$")
    pip_size: Decimal = Field(gt=0)
    price_digits: int = Field(ge=0, le=8)
    contract_size: Decimal = Field(gt=0)
    min_lot: Decimal = Field(gt=0)
    max_lot: Decimal = Field(gt=0)
    lot_step: Decimal = Field(gt=0)
    max_spread_pips: Decimal = Field(gt=0)
    is_active: bool = True


class TickEvent(BaseModel):
    """Single quote tick with Decimal bid/ask and UTC timestamp."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    bid: Decimal
    ask: Decimal
    spread_pips: Decimal
    ts_utc: datetime
    is_stale: bool = False
    stale_threshold_ms: int = 5000


class CandleEvent(BaseModel):
    """Bid OHLC candle event with spread aggregation and completed-bar invariant."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    timeframe: Timeframe
    open_time_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    tick_volume: int = Field(ge=0)
    spread_open_pts: int | None = None
    spread_max_pts: int | None = None
    spread_close_pts: int | None = None
    spread_quality: Literal["tick_agg", "mt5_min_only"] = "tick_agg"
    is_complete: bool = False
    is_session_gap: bool = False


class DataValidationResult(BaseModel):
    """Result from DataQualityValidator (Zone 1)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    is_valid: bool
    quarantined: bool = False
    reject_reason: str | None = None


class EconomicEventDTO(BaseModel):
    """Anti-look-ahead economic calendar event (Mission 001 §5.1 & §6.3)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: str
    provider: str
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    category: Literal["CENTRAL_BANK", "MACRO_T1", "MACRO_T2"]
    impact: Literal["LOW", "MEDIUM", "HIGH"]
    title: str
    scheduled_time_utc: datetime
    released_time_utc: datetime | None = None
    ingested_at_utc: datetime
    actual: str | None = None
    forecast: str | None = None
    previous: str | None = None
    blackout_start_utc: datetime | None = None
    blackout_end_utc: datetime | None = None


class ActiveBlackoutDTO(BaseModel):
    """Currently active or upcoming trading blackout window."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["NEWS", "ROLLOVER", "SESSION", "FRIDAY_CUTOFF"]
    label: str
    ends_at_utc: datetime


class NextBlackoutDTO(BaseModel):
    """Next scheduled trading blackout window (frontend_spec GAP-10)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: Literal["NEWS", "ROLLOVER", "SESSION", "FRIDAY_CUTOFF"]
    label: str
    starts_at_utc: datetime


class SessionStateDTO(BaseModel):
    """DST-safe Forex session & blackout state snapshot."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    as_of_utc: datetime
    active_sessions: list[Literal["SYDNEY", "TOKYO", "LONDON", "NEW_YORK"]]
    stale_regime: Literal["ACTIVE_5S", "OFFPEAK_15S"]
    active_blackout: ActiveBlackoutDTO | None = None
    next_blackout: NextBlackoutDTO | None = None
