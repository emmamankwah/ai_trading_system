"""Future-perturbation anti-leakage invariance test over BacktestRunner.run_replay."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.backtesting.runner import BacktestConfig, BacktestRunner
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.market_data.store import MarketDataStore


def _make_bars(count: int = 240) -> list[CandleEvent]:
    start = datetime(2026, 10, 5, 13, 0, tzinfo=UTC)
    bars: list[CandleEvent] = []
    for i in range(count):
        mid = Decimal("1.08000") + Decimal(i) * Decimal("0.00018")
        bars.append(
            CandleEvent(
                symbol="EURUSD",
                timeframe=Timeframe.M15,
                open_time_utc=start + timedelta(minutes=15 * i),
                open=mid - Decimal("0.00005"),
                high=mid + Decimal("0.00025"),
                low=mid - Decimal("0.00015"),
                close=mid + Decimal("0.00015"),
                tick_volume=100,
                is_complete=True,
            )
        )
    return bars


@pytest.mark.backtest
def test_backtest_replay_is_invariant_to_future_bar_perturbation() -> None:
    inst = MarketDataStore().get_instrument("EURUSD")
    assert inst is not None
    bars = _make_bars(230)
    cutoff = 215
    cfg = BacktestConfig(warmup_bars=200)

    res_a = BacktestRunner.run_replay(bars[: cutoff + 1], instrument=inst, config=cfg)

    perturbed = list(bars)
    for i in range(cutoff + 1, len(perturbed)):
        b = perturbed[i]
        perturbed[i] = b.model_copy(
            update={
                "open": b.open + Decimal("0.10000"),
                "high": b.high + Decimal("0.12000"),
                "low": b.low + Decimal("0.08000"),
                "close": b.close + Decimal("0.11000"),
            }
        )

    res_b = BacktestRunner.run_replay(perturbed[: cutoff + 1], instrument=inst, config=cfg)
    assert res_a.signals_generated == res_b.signals_generated
    assert res_a.trades_count == res_b.trades_count
    assert res_a.net_pnl == res_b.net_pnl
