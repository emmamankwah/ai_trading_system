"""Unit tests verifying TradeReportBuilder classifies LOSS outcomes and negative R-multiples."""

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


@pytest.mark.unit
def test_trade_report_builder_loss_outcome_and_negative_r() -> None:
    t0 = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    costs = TransactionCostModel.calculate(
        lots=Decimal("0.30"),
        spread_pips=Decimal("0.8"),
        slippage_pips=Decimal("0.2"),
        pip_value_per_std_lot=Decimal("10.00"),
    )
    rep = TradeReportBuilder.build(
        correlation_id=uuid4(),
        order_id=uuid4(),
        position_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        volume_lots=Decimal("0.30"),
        entry_price=Decimal("1.08500"),
        exit_price=Decimal("1.08350"),
        stop_loss=Decimal("1.08350"),
        take_profit=Decimal("1.08800"),
        gross_pnl_usd=Decimal("-45.00"),
        costs=costs,
        close_reason="stop_loss",
        balance_before_usd=Decimal("10000.00"),
        opened_at_utc=t0,
        closed_at_utc=t0 + timedelta(minutes=30),
        audit_chain_verified=True,
        audit_last_record_hash="b" * 64,
        market_context=TradeMarketContextDTO(
            symbol="EURUSD",
            timeframe=Timeframe.M15,
            bars_analyzed=220,
            bid_at_entry=Decimal("1.08492"),
            ask_at_entry=Decimal("1.08500"),
            spread_pips_at_entry=Decimal("0.8"),
        ),
        ai_trace=TradeAIDecisionTraceDTO(
            strategy_id="strat_hybrid_v1",
            evaluator_id="eval_regime_rr_v1",
            evaluator_verdict="PASS",
            expected_net_rr=Decimal("1.8"),
            technical_bias="BULLISH",
            technical_confidence=Decimal("0.7"),
            fusion_action="BUY",
            fusion_confidence=Decimal("0.7"),
        ),
        risk_audit=TradeRiskAuditDTO(
            policy_version_id="v1",
            risk_budget_usd=Decimal("50.00"),
            risk_per_trade_pct=Decimal("0.5"),
            approved_lots=Decimal("0.30"),
            sl_pips=Decimal("15.0"),
            tp_pips=Decimal("30.0"),
            pip_value_per_std_lot=Decimal("10.00"),
            loss_per_std_lot_usd=Decimal("159.00"),
            effective_leverage=Decimal("3.00"),
            approval_token_id=uuid4(),
            token_ttl_seconds=5,
        ),
    )
    assert rep.outcome == "LOSS"
    assert rep.net_pnl_usd == Decimal("-50.10")
    assert rep.r_multiple == Decimal("-1.00")
    assert rep.balance_after_usd == Decimal("9949.90")
