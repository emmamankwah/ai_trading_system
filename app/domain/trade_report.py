"""Trade execution report DTOs capturing full market, AI, risk, and audit telemetry."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.analysis import (
    ExplanationDTO,
    FundamentalAssessmentDTO,
    MLPredictionDTO,
    SupportResistanceZone,
    TechnicalChecklistItem,
)
from app.domain.enums import ExecutionMode, Side, Timeframe
from app.domain.portfolio import RuleCheckDTO


class TradeMarketContextDTO(BaseModel):
    """Point-in-time market trend, indicators, and S/R context at trade entry."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    timeframe: Timeframe
    bars_analyzed: int = Field(ge=0)
    trend: str | None = None
    trend_strength: str | None = None
    volatility_class: str | None = None
    market_condition: str | None = None
    ema_20: Decimal | None = None
    ema_50: Decimal | None = None
    ema_200: Decimal | None = None
    rsi_14: Decimal | None = None
    macd_histogram: Decimal | None = None
    atr_14: Decimal | None = None
    bb_upper: Decimal | None = None
    bb_middle: Decimal | None = None
    bb_lower: Decimal | None = None
    bid_at_entry: Decimal = Field(gt=0)
    ask_at_entry: Decimal = Field(gt=0)
    spread_pips_at_entry: Decimal = Field(ge=0)
    checklist: list[TechnicalChecklistItem] = Field(default_factory=list)
    sr_zones: list[SupportResistanceZone] = Field(default_factory=list)


class TradeAIDecisionTraceDTO(BaseModel):
    """Full AI Engine decision trace proving independent no-self-approval flow."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    strategy_id: str
    evaluator_id: str
    evaluator_verdict: Literal["PASS", "FAIL"]
    expected_net_rr: Decimal
    technical_bias: Literal["BULLISH", "BEARISH", "NEUTRAL"]
    technical_confidence: Decimal = Field(ge=0, le=1)
    ml_prediction: MLPredictionDTO | None = None
    ml_model_sha256: str | None = None
    fundamental_assessment: FundamentalAssessmentDTO | None = None
    fusion_action: Literal["BUY", "SELL", "HOLD"]
    fusion_confidence: Decimal = Field(ge=0, le=1)
    fusion_reasons: list[str] = Field(default_factory=list)
    explanation: ExplanationDTO | None = None
    hitl_operator: str | None = None
    hitl_decision: Literal["APPROVE", "REJECT", "AUTO"] = "APPROVE"


class TradeRiskAuditDTO(BaseModel):
    """Deterministic Risk Engine Gates 0-9 audit record and $50 risk-budget proof."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    policy_version_id: str
    risk_budget_usd: Decimal = Field(gt=0)
    risk_per_trade_pct: Decimal = Field(gt=0)
    approved_lots: Decimal = Field(gt=0)
    sl_pips: Decimal = Field(gt=0)
    tp_pips: Decimal = Field(gt=0)
    pip_value_per_std_lot: Decimal = Field(gt=0)
    loss_per_std_lot_usd: Decimal = Field(gt=0)
    effective_leverage: Decimal = Field(ge=0)
    approval_token_id: UUID
    token_ttl_seconds: int = Field(ge=1, le=5)
    kill_switch_state_at_entry: str = "ARMED"
    rule_checks: list[RuleCheckDTO] = Field(default_factory=list)


class TradeExecutionReportDTO(BaseModel):
    """Complete immutable report for a single executed demo/paper trade."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    report_id: UUID
    correlation_id: UUID
    order_id: UUID
    position_id: UUID
    execution_mode: ExecutionMode
    data_class: Literal["DEMO_DATA"] = "DEMO_DATA"
    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    timeframe: Timeframe
    side: Side
    volume_lots: Decimal = Field(gt=0)
    entry_price: Decimal = Field(gt=0)
    exit_price: Decimal = Field(gt=0)
    stop_loss: Decimal = Field(gt=0)
    take_profit: Decimal = Field(gt=0)
    gross_pnl_usd: Decimal
    spread_cost_usd: Decimal = Decimal("0.00")
    slippage_cost_usd: Decimal = Decimal("0.00")
    commission_usd: Decimal = Decimal("0.00")
    swap_usd: Decimal = Decimal("0.00")
    total_costs_usd: Decimal = Decimal("0.00")
    net_pnl_usd: Decimal
    outcome: Literal["PROFIT", "LOSS", "BREAKEVEN"]
    r_multiple: Decimal
    close_reason: str
    balance_before_usd: Decimal
    balance_after_usd: Decimal
    opened_at_utc: datetime
    closed_at_utc: datetime
    hold_duration_seconds: int = Field(ge=0)
    audit_chain_verified: bool
    audit_last_record_hash: str
    market_context: TradeMarketContextDTO
    ai_trace: TradeAIDecisionTraceDTO
    risk_audit: TradeRiskAuditDTO
    generated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
