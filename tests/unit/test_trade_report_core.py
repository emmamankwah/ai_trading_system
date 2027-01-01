"""Unit tests for $50 RiskBudgetSizingHelper, TransactionCostModel, and TradeReportBuilder."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.enums import ExecutionMode, Side, Timeframe
from app.domain.trade_report import (
    TradeAIDecisionTraceDTO,
    TradeMarketContextDTO,
    TradeRiskAuditDTO,
)
from app.execution.cost_model import TransactionCostModel
from app.execution.report_builder import TradeReportBuilder
from app.execution.report_store import TradeReportStore
from app.execution.risk_budget import RiskBudgetSizingHelper


@pytest.mark.unit
def test_risk_budget_sizing_enforces_50_dollar_ceiling() -> None:
    res = RiskBudgetSizingHelper.compute(
        equity_usd=Decimal("10000.00"),
        risk_pct=Decimal("0.5"),
        sl_pips=Decimal("20.0"),
        pip_value_per_std_lot=Decimal("10.00"),
        commission_per_lot=Decimal("7.00"),
    )
    assert res.target_risk_usd == Decimal("50.00")
    assert res.approved_lots == Decimal("0.24")
    assert res.actual_risk_usd <= Decimal("50.00")


@pytest.mark.unit
def test_cost_model_and_trade_report_builder_round_trip() -> None:
    opened = datetime(2026, 10, 7, 14, 0, tzinfo=UTC)  # Wednesday
    closed = opened + timedelta(days=1, hours=2)
    costs = TransactionCostModel.calculate(
        lots=Decimal("0.24"),
        spread_pips=Decimal("1.0"),
        slippage_pips=Decimal("0.2"),
        pip_value_per_std_lot=Decimal("10.00"),
        commission_per_lot=Decimal("7.00"),
        side=Side.BUY,
        opened_at_utc=opened,
        closed_at_utc=closed,
    )
    assert costs.swap_usd < Decimal("0")  # triple-Wednesday long swap debit
    assert costs.total_costs_usd > Decimal("0")

    report = TradeReportBuilder.build(
        correlation_id=uuid4(),
        order_id=uuid4(),
        position_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        volume_lots=Decimal("0.24"),
        entry_price=Decimal("1.08510"),
        exit_price=Decimal("1.08910"),
        stop_loss=Decimal("1.08310"),
        take_profit=Decimal("1.08910"),
        gross_pnl_usd=Decimal("96.00"),
        costs=costs,
        close_reason="take_profit",
        balance_before_usd=Decimal("10000.00"),
        opened_at_utc=opened,
        closed_at_utc=closed,
        audit_chain_verified=True,
        audit_last_record_hash="a" * 64,
        market_context=TradeMarketContextDTO(
            symbol="EURUSD",
            timeframe=Timeframe.M15,
            bars_analyzed=250,
            trend="bullish",
            trend_strength="strong",
            volatility_class="normal",
            market_condition="strong_bullish",
            bid_at_entry=Decimal("1.08500"),
            ask_at_entry=Decimal("1.08510"),
            spread_pips_at_entry=Decimal("1.0"),
        ),
        ai_trace=TradeAIDecisionTraceDTO(
            strategy_id="strat_hybrid_v1",
            evaluator_id="eval_regime_rr_v1",
            evaluator_verdict="PASS",
            expected_net_rr=Decimal("1.85"),
            technical_bias="BULLISH",
            technical_confidence=Decimal("0.82"),
            fusion_action="BUY",
            fusion_confidence=Decimal("0.78"),
            hitl_operator="operator",
            hitl_decision="APPROVE",
        ),
        risk_audit=TradeRiskAuditDTO(
            policy_version_id="policy_v1_demo_default",
            risk_budget_usd=Decimal("50.00"),
            risk_per_trade_pct=Decimal("0.5"),
            approved_lots=Decimal("0.24"),
            sl_pips=Decimal("20.0"),
            tp_pips=Decimal("40.0"),
            pip_value_per_std_lot=Decimal("10.00"),
            loss_per_std_lot_usd=Decimal("207.00"),
            effective_leverage=Decimal("2.60"),
            approval_token_id=uuid4(),
            token_ttl_seconds=5,
        ),
    )
    assert report.outcome == "PROFIT"
    assert report.balance_after_usd == report.balance_before_usd + report.net_pnl_usd

    store = TradeReportStore()
    store.record(report)
    assert store.latest() == report
    assert store.count == 1
