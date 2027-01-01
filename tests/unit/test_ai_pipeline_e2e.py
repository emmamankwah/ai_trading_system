"""End-to-end AI pipeline integration test: Replay -> TA/FA/ML -> Strategy -> Risk -> PaperSim."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.analysis.service import TechnicalAnalysisService
from app.core.event_bus import AsyncIOEventBus
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Timeframe
from app.domain.market import CandleEvent
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.execution.pipeline import AIEngineCoordinator
from app.execution.position_monitor import PaperPositionMonitor
from app.market_data.replay_feed import HistoricalReplayFeed
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


def _trending_bars(count: int = 230) -> list[CandleEvent]:
    start = datetime(2026, 10, 5, 13, 0, tzinfo=UTC)  # Monday London/NY overlap
    bars: list[CandleEvent] = []
    for i in range(count):
        mid = Decimal("1.08000") + Decimal(i) * Decimal("0.00020")
        bars.append(
            CandleEvent(
                symbol="EURUSD",
                timeframe=Timeframe.M15,
                open_time_utc=start + timedelta(minutes=15 * i),
                open=mid - Decimal("0.00005"),
                high=mid + Decimal("0.00025"),
                low=mid - Decimal("0.00015"),
                close=mid + Decimal("0.00015"),
                tick_volume=120,
                is_complete=True,
            )
        )
    return bars


@pytest.mark.integration
@pytest.mark.asyncio
async def test_ai_pipeline_semi_auto_hitl_and_auto_execution(tmp_path: Path) -> None:
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    store = MarketDataStore()
    bus = AsyncIOEventBus()
    pm = PortfolioManager(execution_mode=ExecutionMode.PAPER_SIM)
    re = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    sim = PaperSimulatorAdapter(public_key=re.public_key, kill_switch=ks)
    om = OrderManager(adapter=sim, portfolio_manager=pm, audit_log=audit)
    ta_svc = TechnicalAnalysisService(
        market_store=store, event_bus=bus, timeframes=(Timeframe.M15,)
    )
    mon = PaperPositionMonitor(
        market_store=store,
        portfolio_manager=pm,
        order_manager=om,
        event_bus=bus,
        on_sl_hit=re.record_sl_hit,
    )
    coord = AIEngineCoordinator(
        market_store=store,
        event_bus=bus,
        risk_engine=re,
        order_manager=om,
        portfolio_manager=pm,
        kill_switch=ks,
        automation_mode="semi_auto",
    )
    ta_svc.register()
    mon.register()
    coord.register()

    bars = _trending_bars(215)
    replay = HistoricalReplayFeed(market_store=store, event_bus=bus)
    emitted = await replay.replay_bars(bars, warmup_bars=210)
    assert emitted == 5
    assert coord.signals.count >= 1
    assert coord.explainer.generated_count >= 1

    # Semi-auto queues proposals for HITL rather than auto-executing
    assert len(pm.list_open_positions()) == 0
    pending = coord.approvals.list_active(now_utc=bars[-1].open_time_utc)
    if pending:
        res = await coord.resolve_hitl_decision(
            proposal_id=pending[0].proposal_id,
            decision="APPROVE",
            actor_id="operator",
            now_utc=bars[-1].open_time_utc,
        )
        assert res.outcome in {"RISK_APPROVED_ORDER_CREATED", "RISK_REJECTED"}

    # Verify audit chain remained intact
    chain_ok, _ = audit.verify_chain()
    assert chain_ok is True
