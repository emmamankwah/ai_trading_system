"""Spread cost-stress sweep test (1x / 2x / 3x) over BacktestRunner.run_replay."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.backtesting.runner import BacktestConfig, BacktestRunner
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.market_data.store import MarketDataStore


def _make_bars(count: int = 260) -> list[CandleEvent]:
    start = datetime(2026, 10, 5, 13, 0, tzinfo=UTC)
    bars: list[CandleEvent] = []
    for i in range(count):
        mid = Decimal("1.08000") + Decimal(i) * Decimal("0.00025")
        bars.append(
            CandleEvent(
                symbol="EURUSD",
                timeframe=Timeframe.M15,
                open_time_utc=start + timedelta(minutes=15 * i),
                open=mid - Decimal("0.00005"),
                high=mid + Decimal("0.00030"),
                low=mid - Decimal("0.00015"),
                close=mid + Decimal("0.00020"),
                tick_volume=100,
                is_complete=True,
            )
        )
    return bars


@pytest.mark.backtest
def test_cost_stress_sweep_increases_costs_with_spread_multiplier() -> None:
    inst = MarketDataStore().get_instrument("EURUSD")
    assert inst is not None
    bars = _make_bars(260)

    r1 = BacktestRunner.run_replay(
        bars,
        instrument=inst,
        config=BacktestConfig(spread_multiplier=Decimal("1.0"), base_spread_pips=Decimal("0.4")),
    )
    r2 = BacktestRunner.run_replay(
        bars,
        instrument=inst,
        config=BacktestConfig(spread_multiplier=Decimal("2.0"), base_spread_pips=Decimal("0.4")),
    )
    r3 = BacktestRunner.run_replay(
        bars,
        instrument=inst,
        config=BacktestConfig(spread_multiplier=Decimal("3.0"), base_spread_pips=Decimal("0.4")),
    )
    r_blocked = BacktestRunner.run_replay(
        bars,
        instrument=inst,
        config=BacktestConfig(spread_multiplier=Decimal("6.0"), base_spread_pips=Decimal("0.4")),
    )
    assert r1.signals_generated >= 1
    assert r1.trades_count >= 1
    assert r1.total_costs <= r2.total_costs <= r3.total_costs
    assert r1.net_pnl >= r2.net_pnl >= r3.net_pnl
    # 6x spread = 2.4p > EURUSD max_spread_pips (2.0p) -> Risk Gate 3 blocks entries
    assert r_blocked.trades_count == 0
