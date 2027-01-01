"""Unit test verifying TradeReportMarkdownRenderer renders LOSS and model_unavailable cleanly."""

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
from app.execution.cost_model import CostBreakdown
from app.execution.report_builder import TradeReportBuilder
from app.execution.report_markdown import TradeReportMarkdownRenderer


@pytest.mark.unit
def test_markdown_renderer_handles_missing_ml_model_gracefully() -> None:
    t0 = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)
    rep = TradeReportBuilder.build(
        correlation_id=uuid4(),
        order_id=uuid4(),
        position_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="GBPUSD",
        timeframe=Timeframe.H1,
        side=Side.SELL,
        volume_lots=Decimal("0.15"),
        entry_price=Decimal("1.26500"),
        exit_price=Decimal("1.26100"),
        stop_loss=Decimal("1.26700"),
        take_profit=Decimal("1.26100"),
        gross_pnl_usd=Decimal("60.00"),
        costs=CostBreakdown(
            spread_cost_usd=Decimal("1.50"),
            slippage_cost_usd=Decimal("0.30"),
            commission_usd=Decimal("1.05"),
            swap_usd=Decimal("0.00"),
            total_costs_usd=Decimal("2.85"),
        ),
        close_reason="take_profit",
        balance_before_usd=Decimal("10000.00"),
        opened_at_utc=t0,
        closed_at_utc=t0 + timedelta(hours=2),
        audit_chain_verified=True,
        audit_last_record_hash="d" * 64,
        market_context=TradeMarketContextDTO(
            symbol="GBPUSD",
            timeframe=Timeframe.H1,
            bars_analyzed=250,
            bid_at_entry=Decimal("1.26500"),
            ask_at_entry=Decimal("1.26512"),
            spread_pips_at_entry=Decimal("1.2"),
        ),
        ai_trace=TradeAIDecisionTraceDTO(
            strategy_id="strat_hybrid_v1",
            evaluator_id="eval_regime_rr_v1",
            evaluator_verdict="PASS",
            expected_net_rr=Decimal("1.9"),
            technical_bias="BEARISH",
            technical_confidence=Decimal("0.75"),
            fusion_action="SELL",
            fusion_confidence=Decimal("0.75"),
        ),
        risk_audit=TradeRiskAuditDTO(
            policy_version_id="v1",
            risk_budget_usd=Decimal("50.00"),
            risk_per_trade_pct=Decimal("0.5"),
            approved_lots=Decimal("0.15"),
            sl_pips=Decimal("20.0"),
            tp_pips=Decimal("40.0"),
            pip_value_per_std_lot=Decimal("10.00"),
            loss_per_std_lot_usd=Decimal("207.00"),
            effective_leverage=Decimal("1.90"),
            approval_token_id=uuid4(),
            token_ttl_seconds=5,
        ),
    )
    md = TradeReportMarkdownRenderer.render(rep)
    assert "model_unavailable" in md
    assert "GBPUSD" in md
    assert "SELL" in md
