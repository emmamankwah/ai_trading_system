"""Deterministic event-driven backtest runner for walk-forward and cost-stress verification."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from datetime import UTC
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from app.analysis.snapshot import build_technical_snapshot
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side
from app.domain.market import CandleEvent, InstrumentDTO, TickEvent
from app.domain.portfolio import ClosedTradeDTO
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy
from app.strategies.evaluator import DeterministicStrategyEvaluator
from app.strategies.generator import HybridStrategyGenerator


@dataclass(frozen=True)
class BacktestConfig:
    """Cost and simulation assumptions for historical AI replay."""

    initial_balance: Decimal = Decimal("10000.00")
    base_spread_pips: Decimal = Decimal("1.0")
    spread_multiplier: Decimal = Decimal("1.0")
    slippage_pips: Decimal = Decimal("0.2")
    commission_per_lot: Decimal = Decimal("7.0")
    swap_per_bar: Decimal = Decimal("0.0")
    warmup_bars: int = 200


@dataclass(frozen=True)
class BacktestResult:
    """Summary metrics computed over closed simulated trades."""

    trades_count: int
    net_pnl: Decimal
    win_rate_pct: Decimal
    profit_factor: Decimal | None
    total_costs: Decimal = Decimal("0")
    max_drawdown_pct: Decimal = Decimal("0")
    signals_generated: int = 0
    ml_accuracy: Decimal | None = None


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

    @staticmethod
    def run_replay(
        bars: list[CandleEvent],
        *,
        instrument: InstrumentDTO,
        config: BacktestConfig | None = None,
        policy: RiskPolicy | None = None,
    ) -> BacktestResult:
        """Drive completed bars chronologically through TA -> Strategy -> Eval -> Risk -> Paper."""
        cfg = config or BacktestConfig()
        completed = [b for b in bars if b.is_complete]
        if len(completed) <= cfg.warmup_bars:
            return BacktestRunner.summarize([])

        effective_spread_pips = cfg.base_spread_pips * cfg.spread_multiplier
        spread_px = effective_spread_pips * instrument.pip_size
        slip_px = cfg.slippage_pips * instrument.pip_size
        audit = InMemoryAuditLog()
        with tempfile.TemporaryDirectory() as td:
            ks = KillSwitchController(
                sentinel_path=Path(td) / "LOCK",
                audit_log=audit,
                initial_state=KillSwitchState.ARMED,
            )
            pm = PortfolioManager(
                initial_balance=cfg.initial_balance, execution_mode=ExecutionMode.PAPER_SIM
            )
            re = DeterministicRiskEngine(policy=policy or RiskPolicy(), kill_switch=ks)
            sim = PaperSimulatorAdapter(
                public_key=re.public_key,
                kill_switch=ks,
                commission_per_lot=cfg.commission_per_lot,
                slippage_pips=cfg.slippage_pips,
            )
            om = OrderManager(adapter=sim, portfolio_manager=pm, audit_log=audit)
            generator = HybridStrategyGenerator()
            evaluator = DeterministicStrategyEvaluator()

            total_costs = Decimal("0")
            peak_dd = Decimal("0")
            signals_generated = 0
            window: list[CandleEvent] = list(completed[: cfg.warmup_bars])

            for bar in completed[cfg.warmup_bars :]:
                window.append(bar)
                now = bar.open_time_utc.astimezone(UTC)
                tick = TickEvent(
                    symbol=instrument.symbol,
                    bid=bar.close,
                    ask=bar.close + spread_px,
                    spread_pips=effective_spread_pips,
                    ts_utc=now,
                )

                # Exit open positions on bar high/low SL/TP touches
                for pos in list(pm.list_open_positions()):
                    exit_reason: str | None = None
                    exit_px: Decimal | None = None
                    if pos.side == Side.BUY:
                        if bar.low <= pos.current_sl:
                            exit_reason, exit_px = "stop_loss", pos.current_sl - slip_px
                        elif bar.high >= pos.current_tp:
                            exit_reason, exit_px = "take_profit", pos.current_tp - slip_px
                    else:
                        if bar.high + spread_px >= pos.current_sl:
                            exit_reason, exit_px = "stop_loss", pos.current_sl + slip_px
                        elif bar.low + spread_px <= pos.current_tp:
                            exit_reason, exit_px = "take_profit", pos.current_tp + slip_px
                    if exit_reason is not None and exit_px is not None:
                        _, trade = om.close_position_by_id(
                            position_id=pos.position_id,
                            exit_price=exit_px,
                            contract_size=instrument.contract_size,
                            reason=exit_reason,
                            now_utc=now,
                        )
                        total_costs += trade.commission
                        if exit_reason == "stop_loss":
                            re.record_sl_hit(instrument.symbol, now)

                snap = build_technical_snapshot(
                    instrument.symbol, bar.timeframe, window[-500:], bars_required=200
                )
                proposal = generator.generate(
                    snapshot=snap,
                    tick=tick,
                    instrument=instrument,
                    correlation_id=uuid4(),
                    now_utc=now,
                )
                if proposal is None:
                    continue
                signals_generated += 1
                evaluation = evaluator.evaluate(
                    proposal=proposal,
                    snapshot=snap,
                    tick=tick,
                    instrument=instrument,
                    now_utc=now,
                )
                if evaluation.verdict != "PASS":
                    continue
                decision, token = re.evaluate(
                    proposal=proposal,
                    evaluation=evaluation,
                    instrument=instrument,
                    tick=tick,
                    portfolio=pm.snapshot(now_utc=now),
                    now_utc=now,
                    open_positions=pm.list_open_positions(),
                )
                if decision.verdict == "APPROVED" and token is not None:
                    _ord, fill, _pos = om.submit_approved(
                        decision=decision, token=token, instrument=instrument, now_utc=now
                    )
                    if fill is not None:
                        spread_cost = effective_spread_pips * Decimal("10") * fill.fill_lot
                        slip_cost = cfg.slippage_pips * Decimal("10") * fill.fill_lot
                        total_costs += fill.commission + spread_cost + slip_cost
                pf = pm.snapshot(now_utc=now)
                if pf.max_dd_pct > peak_dd:
                    peak_dd = pf.max_dd_pct

            base = BacktestRunner.summarize(pm.list_closed_trades(limit=10_000))
            return BacktestResult(
                trades_count=base.trades_count,
                net_pnl=base.net_pnl,
                win_rate_pct=base.win_rate_pct,
                profit_factor=base.profit_factor,
                total_costs=total_costs.quantize(Decimal("0.01")),
                max_drawdown_pct=peak_dd.quantize(Decimal("0.0001")),
                signals_generated=signals_generated,
                ml_accuracy=None,
            )
