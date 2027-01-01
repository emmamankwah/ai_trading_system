"""Unit tests for PaperPositionMonitor SELL take-profit and stop-loss Ask asymmetry."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.core.crypto import generate_ed25519_keypair
from app.core.event_bus import AsyncIOEventBus
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side
from app.domain.events import EventEnvelope
from app.domain.market import TickEvent
from app.domain.portfolio import PositionDTO
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.execution.position_monitor import PaperPositionMonitor
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager
from app.risk.kill_switch import KillSwitchController


@pytest.mark.unit
@pytest.mark.asyncio
async def test_position_monitor_uses_ask_for_sell_tp_exit(tmp_path: Path) -> None:
    _priv, pub = generate_ed25519_keypair()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    pm = PortfolioManager()
    om = OrderManager(
        adapter=PaperSimulatorAdapter(public_key=pub, kill_switch=ks),
        portfolio_manager=pm,
    )
    bus = AsyncIOEventBus()
    mon = PaperPositionMonitor(
        market_store=MarketDataStore(),
        portfolio_manager=pm,
        order_manager=om,
        event_bus=bus,
    )
    mon.register()

    pm.open_position(
        PositionDTO(
            correlation_id=uuid4(),
            execution_mode=ExecutionMode.PAPER_SIM,
            symbol="EURUSD",
            side=Side.SELL,
            open_lot=Decimal("0.10"),
            remaining_lot=Decimal("0.10"),
            entry_price=Decimal("1.08500"),
            current_sl=Decimal("1.08700"),
            current_tp=Decimal("1.08100"),
        )
    )
    now = datetime.now(UTC)
    # Bid below TP (1.08090) but Ask above TP (1.08110) -> must NOT exit yet!
    await bus.publish(
        EventEnvelope(
            event_type="market.tick.valid",
            idempotency_key="s1",
            source_service="test",
            execution_mode=ExecutionMode.PAPER_SIM,
            payload=TickEvent(
                symbol="EURUSD",
                bid=Decimal("1.08090"),
                ask=Decimal("1.08110"),
                spread_pips=Decimal("2.0"),
                ts_utc=now,
            ),
        )
    )
    assert len(pm.list_open_positions()) == 1

    # Ask hits TP (1.08095 <= 1.08100) -> exits!
    await bus.publish(
        EventEnvelope(
            event_type="market.tick.valid",
            idempotency_key="s2",
            source_service="test",
            execution_mode=ExecutionMode.PAPER_SIM,
            payload=TickEvent(
                symbol="EURUSD",
                bid=Decimal("1.08080"),
                ask=Decimal("1.08095"),
                spread_pips=Decimal("1.5"),
                ts_utc=now,
            ),
        )
    )
    assert len(pm.list_open_positions()) == 0
    assert pm.list_closed_trades()[0].close_reason == "take_profit"
