"""Assembler producing immutable TradeExecutionReportDTO from verified trade lifecycle."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

from app.domain.enums import ExecutionMode, Side, Timeframe
from app.domain.trade_report import (
    TradeAIDecisionTraceDTO,
    TradeExecutionReportDTO,
    TradeMarketContextDTO,
    TradeRiskAuditDTO,
)
from app.execution.cost_model import CostBreakdown


class TradeReportBuilder:
    """Builds complete, audit-linked TradeExecutionReportDTO instances."""

    @staticmethod
    def build(
        *,
        correlation_id: UUID,
        order_id: UUID,
        position_id: UUID,
        execution_mode: ExecutionMode,
        symbol: str,
        timeframe: Timeframe,
        side: Side,
        volume_lots: Decimal,
        entry_price: Decimal,
        exit_price: Decimal,
        stop_loss: Decimal,
        take_profit: Decimal,
        gross_pnl_usd: Decimal,
        costs: CostBreakdown,
        close_reason: str,
        balance_before_usd: Decimal,
        opened_at_utc: datetime,
        closed_at_utc: datetime,
        audit_chain_verified: bool,
        audit_last_record_hash: str,
        market_context: TradeMarketContextDTO,
        ai_trace: TradeAIDecisionTraceDTO,
        risk_audit: TradeRiskAuditDTO,
    ) -> TradeExecutionReportDTO:
        net_pnl = (gross_pnl_usd - costs.total_costs_usd).quantize(Decimal("0.01"))
        balance_after = (balance_before_usd + net_pnl).quantize(Decimal("0.01"))
        outcome: Literal["PROFIT", "LOSS", "BREAKEVEN"]
        if net_pnl > Decimal("0"):
            outcome = "PROFIT"
        elif net_pnl < Decimal("0"):
            outcome = "LOSS"
        else:
            outcome = "BREAKEVEN"

        r_mult = (
            (net_pnl / risk_audit.risk_budget_usd).quantize(Decimal("0.01"))
            if risk_audit.risk_budget_usd > 0
            else Decimal("0.00")
        )
        hold_sec = max(0, int((closed_at_utc - opened_at_utc).total_seconds()))

        return TradeExecutionReportDTO(
            report_id=uuid4(),
            correlation_id=correlation_id,
            order_id=order_id,
            position_id=position_id,
            execution_mode=execution_mode,
            symbol=symbol,
            timeframe=timeframe,
            side=side,
            volume_lots=volume_lots,
            entry_price=entry_price,
            exit_price=exit_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            gross_pnl_usd=gross_pnl_usd.quantize(Decimal("0.01")),
            spread_cost_usd=costs.spread_cost_usd,
            slippage_cost_usd=costs.slippage_cost_usd,
            commission_usd=costs.commission_usd,
            swap_usd=costs.swap_usd,
            total_costs_usd=costs.total_costs_usd,
            net_pnl_usd=net_pnl,
            outcome=outcome,
            r_multiple=r_mult,
            close_reason=close_reason,
            balance_before_usd=balance_before_usd.quantize(Decimal("0.01")),
            balance_after_usd=balance_after,
            opened_at_utc=opened_at_utc.astimezone(UTC),
            closed_at_utc=closed_at_utc.astimezone(UTC),
            hold_duration_seconds=hold_sec,
            audit_chain_verified=audit_chain_verified,
            audit_last_record_hash=audit_last_record_hash,
            market_context=market_context,
            ai_trace=ai_trace,
            risk_audit=risk_audit,
        )
