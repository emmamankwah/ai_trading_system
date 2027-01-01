"""Unit tests verifying AIEngineCoordinator blocks entries on Friday cutoff and wide spread."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.core.event_bus import AsyncIOEventBus
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side, Timeframe
from app.domain.market import TickEvent
from app.domain.strategy import HybridSignalDTO, StrategyEvaluation, TradeProposal
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.execution.pipeline import AIEngineCoordinator
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
@pytest.mark.asyncio
async def test_coordinator_blocks_friday_cutoff_session(tmp_path: Path) -> None:
    # Friday 20:30 UTC (16:30 NY EDT -> after 15:00 NY Friday cutoff)
    friday = datetime(2026, 10, 2, 20, 30, tzinfo=UTC)
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    store = MarketDataStore()
    store.record_tick(
        TickEvent(
            symbol="EURUSD",
            bid=Decimal("1.08500"),
            ask=Decimal("1.08510"),
            spread_pips=Decimal("1.0"),
            ts_utc=friday,
        )
    )
    from app.risk.policy import RiskPolicy

    pm = PortfolioManager(execution_mode=ExecutionMode.PAPER_SIM)
    re = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    sim = PaperSimulatorAdapter(public_key=re.public_key, kill_switch=ks)
    om = OrderManager(adapter=sim, portfolio_manager=pm, audit_log=audit)
    coord = AIEngineCoordinator(
        market_store=store,
        event_bus=AsyncIOEventBus(),
        risk_engine=re,
        order_manager=om,
        portfolio_manager=pm,
        kill_switch=ks,
    )
    prop = TradeProposal(
        idempotency_key="fri-block",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08510"),
        proposed_sl=Decimal("1.08310"),
        proposed_tp=Decimal("1.08910"),
        confidence=Decimal("0.8"),
        created_at_utc=friday,
        expires_at_utc=friday + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    sig = HybridSignalDTO(
        correlation_id=prop.correlation_id,
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        action="BUY",
        technical_bias="BULLISH",
        confidence=Decimal("0.8"),
        proposal=prop,
        evaluation=ev,
        risk_verdict="PENDING_HITL",
    )
    coord.signals.record(sig)
    coord.approvals.enqueue(proposal=prop, evaluation=ev, signal=sig)
    res = await coord.resolve_hitl_decision(
        proposal_id=prop.proposal_id,
        decision="APPROVE",
        actor_id="op",
        now_utc=friday,
    )
    assert res.outcome == "RISK_REJECTED"
    assert "SESSION_BLOCKED" in res.rejection_codes
