"""Trading persistence repositories (InMemory + SQLAlchemy Postgres ORM adapters)."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import (
    OrderFillORM,
    OrderORM,
    PortfolioSnapshotORM,
    PositionORM,
    RiskDecisionORM,
    StrategyEvaluationORM,
    StrategyProposalORM,
)
from app.domain.execution import OrderDTO, OrderFill
from app.domain.portfolio import PortfolioSnapshotDTO, PositionDTO, RiskDecisionDTO
from app.domain.strategy import StrategyEvaluation, TradeProposal


class TradingRepository(Protocol):
    """Persistence contract isolating trading core from storage implementation."""

    def record_proposal(self, proposal: TradeProposal) -> None: ...
    def record_evaluation(self, evaluation: StrategyEvaluation) -> None: ...
    def record_risk_decision(self, decision: RiskDecisionDTO) -> None: ...
    def record_order(self, order: OrderDTO) -> None: ...
    def record_fill(self, fill: OrderFill) -> None: ...
    def record_position(self, position: PositionDTO) -> None: ...
    def record_portfolio_snapshot(self, snapshot: PortfolioSnapshotDTO) -> None: ...


class InMemoryTradingRepository:
    """Fast deterministic in-memory TradingRepository for unit tests and local runs."""

    def __init__(self) -> None:
        self.proposals: dict[UUID, TradeProposal] = {}
        self.evaluations: dict[UUID, StrategyEvaluation] = {}
        self.decisions: dict[UUID, RiskDecisionDTO] = {}
        self.orders: dict[UUID, OrderDTO] = {}
        self.fills: list[OrderFill] = []
        self.positions: dict[UUID, PositionDTO] = {}
        self.snapshots: list[PortfolioSnapshotDTO] = []

    def record_proposal(self, proposal: TradeProposal) -> None:
        self.proposals[proposal.proposal_id] = proposal

    def record_evaluation(self, evaluation: StrategyEvaluation) -> None:
        self.evaluations[evaluation.evaluation_id] = evaluation

    def record_risk_decision(self, decision: RiskDecisionDTO) -> None:
        self.decisions[decision.decision_id] = decision

    def record_order(self, order: OrderDTO) -> None:
        self.orders[order.order_id] = order

    def record_fill(self, fill: OrderFill) -> None:
        self.fills.append(fill)

    def record_position(self, position: PositionDTO) -> None:
        self.positions[position.position_id] = position

    def record_portfolio_snapshot(self, snapshot: PortfolioSnapshotDTO) -> None:
        self.snapshots.append(snapshot)


class PostgresTradingRepository:
    """Async SQLAlchemy 2.0 adapter mapping trading DTOs to PostgreSQL 16 ORM models."""

    def __init__(self, session_maker: async_sessionmaker[AsyncSession]) -> None:
        self._session_maker = session_maker

    @staticmethod
    def to_proposal_orm(p: TradeProposal) -> StrategyProposalORM:
        return StrategyProposalORM(
            proposal_id=str(p.proposal_id),
            idempotency_key=p.idempotency_key,
            correlation_id=str(p.correlation_id),
            strategy_id=p.strategy_id,
            symbol=p.symbol,
            timeframe=p.timeframe.value,
            side=p.side.value,
            entry_price_ref=p.entry_price_ref,
            proposed_sl=p.proposed_sl,
            proposed_tp=p.proposed_tp,
            confidence=p.confidence,
            expires_at_utc=p.expires_at_utc,
        )

    @staticmethod
    def to_evaluation_orm(ev: StrategyEvaluation) -> StrategyEvaluationORM:
        return StrategyEvaluationORM(
            evaluation_id=str(ev.evaluation_id),
            proposal_id=str(ev.proposal_id),
            evaluator_id=ev.evaluator_id,
            verdict=ev.verdict,
            regime_compatible=ev.regime_compatible,
            expected_net_rr=ev.expected_net_rr,
            checks_json={},
            fail_codes_json=list(ev.fail_codes),
        )

    @staticmethod
    def to_risk_decision_orm(dec: RiskDecisionDTO) -> RiskDecisionORM:
        return RiskDecisionORM(
            decision_id=str(dec.decision_id),
            proposal_id=str(dec.proposal_id),
            evaluation_id=str(dec.evaluation_id),
            policy_version_id=dec.policy_version_id,
            verdict=dec.verdict,
            approved_lot_size=dec.approved_lot_size,
            approved_sl=dec.approved_sl,
            approved_tp=dec.approved_tp,
            rule_checks_json=[c.model_dump(mode="json") for c in dec.rule_checks],
            rejection_codes_json=list(dec.rejection_codes),
        )

    @staticmethod
    def to_order_orm(
        order: OrderDTO,
        *,
        risk_decision_id: UUID,
        broker_account_id: str = "PAPER_SIM",
        magic_number: int = 20261229,
    ) -> OrderORM:
        return OrderORM(
            order_id=str(order.order_id),
            client_order_id=order.client_order_id,
            risk_decision_id=str(risk_decision_id),
            execution_mode=order.execution_mode.value,
            broker_account_id=broker_account_id,
            magic_number=magic_number,
            status=order.status.value,
            broker_retcode=order.broker_retcode,
            updated_at_utc=order.updated_at_utc,
        )

    @staticmethod
    def to_fill_orm(fill: OrderFill) -> OrderFillORM:
        return OrderFillORM(
            fill_id=str(fill.fill_id),
            order_id=str(fill.order_id),
            execution_mode=fill.execution_mode.value,
            broker_deal_ticket=fill.broker_deal_ticket,
            fill_price=fill.fill_price,
            fill_lot=fill.fill_lot,
            commission=fill.commission,
            swap=fill.swap,
            slippage_pips=fill.slippage_pips,
            filled_at_utc=fill.filled_at_utc,
        )

    @staticmethod
    def to_position_orm(pos: PositionDTO, *, opening_order_id: UUID) -> PositionORM:
        return PositionORM(
            position_id=str(pos.position_id),
            execution_mode=pos.execution_mode.value,
            broker_position_ticket=str(pos.position_id),
            opening_order_id=str(opening_order_id),
            symbol=pos.symbol,
            side=pos.side.value,
            open_lot=pos.open_lot,
            remaining_lot=pos.remaining_lot,
            entry_price=pos.entry_price,
            current_sl=pos.current_sl,
            current_tp=pos.current_tp,
            unrealized_pnl=pos.unrealized_pnl,
            realized_pnl=pos.realized_pnl,
            status=pos.status,
            close_reason=pos.close_reason,
        )

    @staticmethod
    def to_portfolio_snapshot_orm(
        snap: PortfolioSnapshotDTO, *, snapshot_id: UUID
    ) -> PortfolioSnapshotORM:
        return PortfolioSnapshotORM(
            snapshot_id=str(snapshot_id),
            captured_at_utc=snap.captured_at_utc,
            execution_mode=snap.execution_mode.value,
            balance=snap.balance,
            equity=snap.equity,
            margin_used=snap.margin_used,
            free_margin=snap.free_margin,
            margin_level_pct=snap.margin_level_pct,
            daily_start_equity=snap.daily_start_equity,
            peak_equity=snap.peak_equity,
            daily_dd_pct=snap.daily_dd_pct,
            weekly_dd_pct=snap.weekly_dd_pct,
            max_dd_pct=snap.max_dd_pct,
            open_positions_count=snap.open_positions_count,
        )

    async def save_proposal(self, proposal: TradeProposal) -> None:
        async with self._session_maker() as session:
            session.add(self.to_proposal_orm(proposal))
            await session.commit()

    async def save_evaluation(self, evaluation: StrategyEvaluation) -> None:
        async with self._session_maker() as session:
            session.add(self.to_evaluation_orm(evaluation))
            await session.commit()

    async def save_risk_decision(self, decision: RiskDecisionDTO) -> None:
        async with self._session_maker() as session:
            session.add(self.to_risk_decision_orm(decision))
            await session.commit()
