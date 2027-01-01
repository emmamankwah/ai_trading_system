"""Portfolio, position, closed trade, and risk verdict DTOs (Decimal precision)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import ExecutionMode, Side


class PositionDTO(BaseModel):
    """Open or closed demo position record."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID = Field(default_factory=uuid4)
    correlation_id: UUID
    execution_mode: ExecutionMode
    broker_position_ticket: str | None = None
    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    side: Side
    open_lot: Decimal = Field(gt=0)
    remaining_lot: Decimal = Field(ge=0)
    entry_price: Decimal = Field(gt=0)
    current_sl: Decimal = Field(gt=0)
    current_tp: Decimal = Field(gt=0)
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    status: Literal["OPEN", "CLOSED", "RECONCILING"] = "OPEN"
    close_reason: str | None = None
    opened_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    closed_at_utc: datetime | None = None


class ClosedTradeDTO(BaseModel):
    """Closed trade summary matching `frontend_spec.md` §5.2."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    position_id: UUID
    correlation_id: UUID
    symbol: str
    side: Side
    lots: Decimal
    entry_price: Decimal
    exit_price: Decimal
    gross_pnl: Decimal
    commission: Decimal
    swap: Decimal
    net_pnl: Decimal
    slippage_pips: Decimal | None = None
    close_reason: str
    opened_at_utc: datetime
    closed_at_utc: datetime


class PortfolioSnapshotDTO(BaseModel):
    """Account equity, margin, and drawdown snapshot matching `frontend_spec.md` §5.2."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    execution_mode: ExecutionMode
    account_ccy: str = "USD"
    balance: Decimal
    equity: Decimal
    margin_used: Decimal
    free_margin: Decimal
    margin_level_pct: Decimal | None = None
    floating_pnl: Decimal
    daily_pnl: Decimal
    daily_start_equity: Decimal
    peak_equity: Decimal
    daily_dd_pct: Decimal
    weekly_dd_pct: Decimal
    max_dd_pct: Decimal
    open_positions_count: int = Field(ge=0)
    captured_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RuleCheckDTO(BaseModel):
    """Individual deterministic risk gate evaluation record."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    gate: int
    rule: str
    passed: bool | None
    observed: str | None = None
    limit: str | None = None
    code: str | None = None
    math: str | None = None


class RiskDecisionDTO(BaseModel):
    """Immutable decision issued by DeterministicRiskEngine."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision_id: UUID = Field(default_factory=uuid4)
    proposal_id: UUID
    evaluation_id: UUID
    correlation_id: UUID
    symbol: str
    side: Side
    verdict: Literal["APPROVED", "REJECTED"]
    primary_code: str | None = None
    rejection_codes: list[str] = Field(default_factory=list)
    approved_lot_size: Decimal | None = None
    approved_sl: Decimal | None = None
    approved_tp: Decimal | None = None
    rule_checks: list[RuleCheckDTO] = Field(default_factory=list)
    policy_version_id: str
    decided_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RiskPolicyViewDTO(BaseModel):
    """Read-only risk policy view exposed to FastAPI/UI."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    policy_version_id: str
    approved_by_human: str
    effective_from_utc: datetime
    limits: list[dict[str, str | int]]
    daily_dd_limit_pct: Decimal
    weekly_dd_limit_pct: Decimal
    max_dd_limit_pct: Decimal
    max_open_positions: int
