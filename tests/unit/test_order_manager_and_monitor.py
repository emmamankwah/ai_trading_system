"""Unit tests for OrderManager, PaperPositionMonitor SL/TP exits, and emergency flatten."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from app.core.event_bus import AsyncIOEventBus
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, OrderStatus, Side, Timeframe
from app.domain.events import EventEnvelope
from app.domain.market import TickEvent
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.execution.position_monitor import PaperPositionMonitor
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy


@pytest.mark.unit
@pytest.mark.asyncio
async def test_order_manager_position_monitor_sl_and_flatten(tmp_path: Path) -> None:
    now = datetime(2026, 10, 1, 14, 0, tzinfo=UTC)
    audit = InMemoryAuditLog()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=audit,
        initial_state=KillSwitchState.ARMED,
    )
    store = MarketDataStore()
    inst = store.get_instrument("EURUSD")
    assert inst is not None
    bus = AsyncIOEventBus()
    pm = PortfolioManager(execution_mode=ExecutionMode.PAPER_SIM)
    re = DeterministicRiskEngine(policy=RiskPolicy(), kill_switch=ks)
    sim = PaperSimulatorAdapter(public_key=re.public_key, kill_switch=ks)
    om = OrderManager(adapter=sim, portfolio_manager=pm, audit_log=audit)

    sl_hits: list[tuple[str, datetime]] = []
    mon = PaperPositionMonitor(
        market_store=store,
        portfolio_manager=pm,
        order_manager=om,
        event_bus=bus,
        on_sl_hit=lambda sym, ts: sl_hits.append((sym, ts)),
    )
    mon.register()

    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.08500"),
        ask=Decimal("1.08510"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    prop = TradeProposal(
        idempotency_key="om-test-1",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08510"),
        proposed_sl=Decimal("1.08310"),
        proposed_tp=Decimal("1.08910"),
        confidence=Decimal("0.8"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    decision, token = re.evaluate(
        proposal=prop,
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=pm.snapshot(now_utc=now),
        now_utc=now,
    )
    assert decision.verdict == "APPROVED" and token is not None
    order, _fill, pos = om.submit_approved(
        decision=decision, token=token, instrument=inst, now_utc=now
    )
    assert order.status == OrderStatus.FILLED and pos is not None
    assert len(pm.list_open_positions()) == 1

    # Hit SL on Bid -> triggers close + on_sl_hit
    sl_tick = tick.model_copy(
        update={
            "bid": Decimal("1.08300"),
            "ask": Decimal("1.08310"),
            "ts_utc": now + timedelta(seconds=2),
        }
    )
    await bus.publish(
        EventEnvelope(
            event_type="market.tick.valid",
            idempotency_key="t-sl",
            source_service="test",
            execution_mode=ExecutionMode.PAPER_SIM,
            payload=sl_tick,
        )
    )
    assert len(pm.list_open_positions()) == 0
    assert len(pm.list_closed_trades()) == 1
    assert pm.list_closed_trades()[0].close_reason == "stop_loss"
    assert len(sl_hits) == 1

    # Second trade closed via emergency_flatten_all
    prop2 = prop.model_copy(
        update={"idempotency_key": "om-test-2", "proposal_id": prop.proposal_id}
    )
    dec2, tok2 = re.evaluate(
        proposal=prop2.model_copy(
            update={"proposal_id": prop.proposal_id, "idempotency_key": "om-test-2"}
        ),
        evaluation=ev,
        instrument=inst,
        tick=tick,
        portfolio=pm.snapshot(now_utc=now),
        now_utc=now,
    )
    assert dec2.verdict == "APPROVED" and tok2 is not None
    om.submit_approved(decision=dec2, token=tok2, instrument=inst, now_utc=now)
    flattened = om.emergency_flatten_all(
        prices_by_symbol={"EURUSD": (Decimal("1.08520"), Decimal("1.08530"))},
        contract_sizes={"EURUSD": inst.contract_size},
        now_utc=now + timedelta(seconds=1),
    )
    assert len(flattened) == 1
    assert flattened[0].close_reason == "emergency_flatten"
