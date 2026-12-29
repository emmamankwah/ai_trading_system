"""Minimal deterministic backtest runner for walk-forward and cost-stress verification."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.domain.portfolio import ClosedTradeDTO


@dataclass(frozen=True)
class BacktestResult:
    """Summary metrics computed over closed simulated trades."""

    trades_count: int
    net_pnl: Decimal
    win_rate_pct: Decimal
    profit_factor: Decimal | None


class BacktestRunner:
    """Evaluates cost-adjusted trade outcomes deterministically."""

    @staticmethod
    def summarize(trades: list[ClosedTradeDTO]) -> BacktestResult:
        if not trades:
            return BacktestResult(
                trades_count=0,
                net_pnl=Decimal("0"),
                win_rate_pct=Decimal("0"),
                profit_factor=None,
            )
        net = sum((t.net_pnl for t in trades), Decimal("0"))
        wins = [t.net_pnl for t in trades if t.net_pnl > 0]
        losses = [abs(t.net_pnl) for t in trades if t.net_pnl < 0]
        win_rate = (Decimal(len(wins)) / Decimal(len(trades))) * Decimal("100")
        gross_loss = sum(losses, Decimal("0"))
        gross_win = sum(wins, Decimal("0"))
        pf = (gross_win / gross_loss) if gross_loss > 0 else None
        return BacktestResult(
            trades_count=len(trades),
            net_pnl=net,
            win_rate_pct=win_rate,
            profit_factor=pf,
        )
