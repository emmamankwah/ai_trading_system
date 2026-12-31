"""Unified PostgreSQL 16 schema (Mission 001 §5.1: 22 tables + hash-chained audit_log)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

PRICE = Numeric(18, 8)
LOT = Numeric(12, 4)
MONEY = Numeric(18, 6)
RATIO = Numeric(8, 6)


class InstrumentORM(Base):
    __tablename__ = "instruments"
    __table_args__ = (CheckConstraint("symbol ~ '^[A-Z]{6}$'", name="ck_instruments_symbol_iso"),)

    symbol: Mapped[str] = mapped_column(String(16), primary_key=True)
    display_symbol: Mapped[str] = mapped_column(String(16), nullable=False)
    broker_symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    base_ccy: Mapped[str] = mapped_column(String(3), nullable=False)
    quote_ccy: Mapped[str] = mapped_column(String(3), nullable=False)
    pip_size: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    price_digits: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=5)
    contract_size: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    min_lot: Mapped[Decimal] = mapped_column(LOT, nullable=False)
    max_lot: Mapped[Decimal] = mapped_column(LOT, nullable=False)
    lot_step: Mapped[Decimal] = mapped_column(LOT, nullable=False)
    max_spread_pips: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class MarketTickORM(Base):
    __tablename__ = "market_ticks"
    __table_args__ = (
        CheckConstraint("NOT is_valid OR (bid > 0 AND ask >= bid)", name="ck_ticks_bid_ask"),
    )

    symbol: Mapped[str] = mapped_column(String(16), primary_key=True)
    ts_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    tick_seq: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    ts_broker_raw: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    broker_utc_offset_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bid: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    ask: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    spread_pips: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reject_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)


class MarketCandleORM(Base):
    __tablename__ = "market_candles"
    __table_args__ = (
        CheckConstraint(
            "low <= open AND open <= high AND low <= close AND close <= high",
            name="ck_candles_ohlc",
        ),
    )

    symbol: Mapped[str] = mapped_column(String(16), primary_key=True)
    timeframe: Mapped[str] = mapped_column(String(8), primary_key=True)
    open_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    open: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    high: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    low: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    close: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    tick_volume: Mapped[int] = mapped_column(BigInteger, nullable=False)
    spread_open_pts: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spread_max_pts: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spread_close_pts: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spread_quality: Mapped[str] = mapped_column(String(32), nullable=False, default="tick_agg")
    is_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_session_gap: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class EconomicEventORM(Base):
    __tablename__ = "economic_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    impact: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    scheduled_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    released_time_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ingested_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actual: Mapped[str | None] = mapped_column(String(32))
    forecast: Mapped[str | None] = mapped_column(String(32))
    previous: Mapped[str | None] = mapped_column(String(32))
    revised_previous: Mapped[str | None] = mapped_column(String(32))
    surprise_raw: Mapped[Decimal | None] = mapped_column(MONEY)
    surprise_zscore: Mapped[Decimal | None] = mapped_column(RATIO)
    blackout_start_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    blackout_end_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TechnicalSnapshotORM(Base):
    __tablename__ = "technical_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "symbol", "timeframe", "candle_open_time_utc", "analyzer_version", name="uq_ta_snap"
        ),
    )

    snapshot_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(16), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    candle_open_time_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    analyzer_version: Mapped[str] = mapped_column(String(32), nullable=False)
    ema_20: Mapped[Decimal | None] = mapped_column(PRICE)
    ema_50: Mapped[Decimal | None] = mapped_column(PRICE)
    ema_200: Mapped[Decimal | None] = mapped_column(PRICE)
    rsi_14: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    atr_14: Mapped[Decimal | None] = mapped_column(PRICE)
    indicators_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    trend: Mapped[str | None] = mapped_column(String(24))
    trend_strength: Mapped[str | None] = mapped_column(String(24))
    volatility_class: Mapped[str | None] = mapped_column(String(24))
    market_condition: Mapped[str | None] = mapped_column(String(32))
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False)


class FundamentalAssessmentORM(Base):
    __tablename__ = "fundamental_assessments"

    assessment_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    target_ccy_or_pair: Mapped[str] = mapped_column(String(16), nullable=False)
    as_of_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    news_blackout_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    bias_score: Mapped[Decimal] = mapped_column(RATIO, nullable=False)
    sentiment_label: Mapped[str] = mapped_column(String(24), nullable=False)
    generator_type: Mapped[str] = mapped_column(String(24), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False)


class ModelVersionORM(Base):
    __tablename__ = "model_versions"
    __table_args__ = (UniqueConstraint("model_name", "version", name="uq_model_name_ver"),)

    model_version_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    model_name: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(64), nullable=False)
    train_start_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    train_end_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    oos_metrics_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    artifact_path: Mapped[str] = mapped_column(String(256), nullable=False)
    artifact_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(64))


class StrategyProposalORM(Base):
    """Advisory strategy proposal — intentionally has NO `lot_size` column."""

    __tablename__ = "strategy_proposals"

    proposal_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False)
    strategy_id: Mapped[str] = mapped_column(String(64), nullable=False)
    symbol: Mapped[str] = mapped_column(String(16), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), nullable=False)
    side: Mapped[str] = mapped_column(String(4), nullable=False)
    entry_price_ref: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    proposed_sl: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    proposed_tp: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    confidence: Mapped[Decimal] = mapped_column(RATIO, nullable=False)
    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StrategyEvaluationORM(Base):
    __tablename__ = "strategy_evaluations"

    evaluation_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    proposal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("strategy_proposals.proposal_id"), unique=True, nullable=False
    )
    evaluator_id: Mapped[str] = mapped_column(String(64), nullable=False)
    verdict: Mapped[str] = mapped_column(String(8), nullable=False)
    regime_compatible: Mapped[bool] = mapped_column(Boolean, nullable=False)
    expected_net_rr: Mapped[Decimal] = mapped_column(RATIO, nullable=False)
    checks_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    fail_codes_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)


class RiskPolicyORM(Base):
    __tablename__ = "risk_policies"

    policy_version_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    limits_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    approved_by_human: Mapped[str] = mapped_column(String(64), nullable=False)
    effective_from_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RiskDecisionORM(Base):
    __tablename__ = "risk_decisions"

    decision_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    proposal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("strategy_proposals.proposal_id"), unique=True, nullable=False
    )
    evaluation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("strategy_evaluations.evaluation_id"), nullable=False
    )
    policy_version_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("risk_policies.policy_version_id"), nullable=False
    )
    verdict: Mapped[str] = mapped_column(String(16), nullable=False)
    approved_lot_size: Mapped[Decimal | None] = mapped_column(LOT)
    approved_sl: Mapped[Decimal | None] = mapped_column(PRICE)
    approved_tp: Mapped[Decimal | None] = mapped_column(PRICE)
    rule_checks_json: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    rejection_codes_json: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    approval_token_id: Mapped[str | None] = mapped_column(String(36))
    approval_token_hash: Mapped[str | None] = mapped_column(String(64))
    token_expires_at_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ExecutedTokenORM(Base):
    __tablename__ = "executed_tokens"

    token_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    risk_decision_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("risk_decisions.decision_id"), nullable=False
    )
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    account_login: Mapped[str] = mapped_column(String(64), nullable=False)
    consumed_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OrderORM(Base):
    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    client_order_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    risk_decision_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("risk_decisions.decision_id"), unique=True, nullable=False
    )
    execution_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    broker_account_id: Mapped[str] = mapped_column(String(64), nullable=False)
    broker_order_ticket: Mapped[str | None] = mapped_column(String(64))
    magic_number: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    broker_retcode: Mapped[int | None] = mapped_column(Integer)
    updated_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class OrderFillORM(Base):
    __tablename__ = "order_fills"
    __table_args__ = (
        UniqueConstraint("execution_mode", "broker_deal_ticket", name="uq_fill_mode_ticket"),
    )

    fill_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.order_id"), nullable=False
    )
    execution_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    broker_deal_ticket: Mapped[str] = mapped_column(String(64), nullable=False)
    fill_price: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    fill_lot: Mapped[Decimal] = mapped_column(LOT, nullable=False)
    commission: Mapped[Decimal] = mapped_column(MONEY, nullable=False, default=Decimal("0"))
    swap: Mapped[Decimal] = mapped_column(MONEY, nullable=False, default=Decimal("0"))
    slippage_pips: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    filled_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PositionORM(Base):
    __tablename__ = "positions"
    __table_args__ = (
        UniqueConstraint("execution_mode", "broker_position_ticket", name="uq_pos_mode_ticket"),
    )

    position_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    execution_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    broker_position_ticket: Mapped[str] = mapped_column(String(64), nullable=False)
    opening_order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.order_id"), nullable=False
    )
    symbol: Mapped[str] = mapped_column(String(16), nullable=False)
    side: Mapped[str] = mapped_column(String(4), nullable=False)
    open_lot: Mapped[Decimal] = mapped_column(LOT, nullable=False)
    remaining_lot: Mapped[Decimal] = mapped_column(LOT, nullable=False)
    entry_price: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    current_sl: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    current_tp: Mapped[Decimal] = mapped_column(PRICE, nullable=False)
    unrealized_pnl: Mapped[Decimal] = mapped_column(MONEY, nullable=False, default=Decimal("0"))
    realized_pnl: Mapped[Decimal] = mapped_column(MONEY, nullable=False, default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    close_reason: Mapped[str | None] = mapped_column(String(64))


class PortfolioSnapshotORM(Base):
    __tablename__ = "portfolio_snapshots"

    snapshot_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    captured_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    execution_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    balance: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    equity: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    margin_used: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    free_margin: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    margin_level_pct: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    daily_start_equity: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    peak_equity: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    daily_dd_pct: Mapped[Decimal] = mapped_column(RATIO, nullable=False)
    weekly_dd_pct: Mapped[Decimal] = mapped_column(RATIO, nullable=False)
    max_dd_pct: Mapped[Decimal] = mapped_column(RATIO, nullable=False)
    open_positions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class SystemControlORM(Base):
    __tablename__ = "system_control"
    __table_args__ = (CheckConstraint("id = 1", name="ck_system_control_singleton"),)

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, default=1)
    kill_switch_state: Mapped[str] = mapped_column(
        String(32), nullable=False, default="LOCKED_OUT"
    )
    updated_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(64), nullable=False)


class KillSwitchEventORM(Base):
    __tablename__ = "kill_switch_events"

    event_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    previous_state: Mapped[str] = mapped_column(String(32), nullable=False)
    new_state: Mapped[str] = mapped_column(String(32), nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(64), nullable=False)
    trigger_reason: Mapped[str] = mapped_column(Text, nullable=False)
    actor_type: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[str | None] = mapped_column(String(36))
    occurred_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class LlmModelPricingORM(Base):
    __tablename__ = "llm_model_pricing"

    pricing_version: Mapped[str] = mapped_column(String(32), primary_key=True)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    input_per_1m_usd: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    cached_per_1m_usd: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    output_per_1m_usd: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    reasoning_per_1m_usd: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LlmUsageEventORM(Base):
    __tablename__ = "llm_usage_events"

    event_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    plane: Mapped[str] = mapped_column(String(16), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(64), nullable=False)
    task_id: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[str] = mapped_column(String(36), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    model_tier: Mapped[str] = mapped_column(String(16), nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    cached_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    reasoning_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    usage_source: Mapped[str] = mapped_column(String(32), nullable=False)
    pricing_version: Mapped[str] = mapped_column(
        String(32), ForeignKey("llm_model_pricing.pricing_version"), nullable=False
    )
    estimated_cost_usd: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    semantic_cache_hit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)


class LlmBudgetPolicyORM(Base):
    __tablename__ = "llm_budget_policies"

    plane: Mapped[str] = mapped_column(String(16), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    daily_usd_cap: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    monthly_usd_cap: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    daily_token_cap: Mapped[int] = mapped_column(Integer, nullable=False)
    max_input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    max_output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    degradation_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    updated_by_human: Mapped[str] = mapped_column(String(64), nullable=False)


class LlmCircuitBreakerEventORM(Base):
    __tablename__ = "llm_circuit_breaker_events"

    event_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    plane: Mapped[str] = mapped_column(String(16), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(64), nullable=False)
    from_state: Mapped[str] = mapped_column(String(32), nullable=False)
    to_state: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    triggered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reset_by: Mapped[str | None] = mapped_column(String(64))
    reset_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditLogORM(Base):
    """Immutable SHA-256 hash-chained audit trail (Mission 001 §5.1 core #23)."""

    __tablename__ = "audit_log"

    seq_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    occurred_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_zone: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_id: Mapped[str | None] = mapped_column(String(36))
    payload_jsonb: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    record_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class AuthUserORM(Base):
    """Persisted dashboard user account (viewer or out-of-band operator)."""

    __tablename__ = "auth_users"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(128), unique=True, index=True, nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="viewer")
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuthSessionORM(Base):
    """Persisted HttpOnly session with CSRF token and single-use step-up window."""

    __tablename__ = "auth_sessions"

    session_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("auth_users.user_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    csrf_token: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reauth_valid_until_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuthOtpChallengeORM(Base):
    """Persisted salted SHA-256 OTP verification challenge."""

    __tablename__ = "auth_otp_challenges"

    challenge_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    username: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    masked_email: Mapped[str] = mapped_column(String(128), nullable=False)
    code_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resend_available_at_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    consumed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_decoy: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AuthResetTokenORM(Base):
    """Persisted single-use password reset token stored exclusively as SHA-256 hash."""

    __tablename__ = "auth_reset_tokens"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    expires_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
