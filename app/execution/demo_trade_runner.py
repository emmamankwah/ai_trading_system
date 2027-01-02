"""Deterministic end-to-end $50-risk demo trade runner producing full TradeExecutionReportDTO."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd

from app.agents.explainer import Tier0TemplateExplainer
from app.agents.fundamental_agent import DeterministicFundamentalAgent
from app.agents.ml_agent import MLAdvisoryAgent
from app.agents.state_summary import StateSummaryBuilder
from app.agents.technical_agent import TechnicalAnalysisAgent
from app.analysis.indicators import atr, bollinger_bands, ema, macd, rsi
from app.analysis.snapshot import build_technical_snapshot
from app.db.audit import AuditLogProtocol, InMemoryAuditLog
from app.db.trading_repo import TradingRepository
from app.domain.enums import ExecutionMode, KillSwitchState, Side, Timeframe
from app.domain.market import CandleEvent, EconomicEventDTO, TickEvent
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.domain.trade_report import (
    TradeAIDecisionTraceDTO,
    TradeExecutionReportDTO,
    TradeMarketContextDTO,
    TradeRiskAuditDTO,
)
from app.execution.cost_model import TransactionCostModel
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.execution.report_builder import TradeReportBuilder
from app.execution.report_store import TradeReportStore
from app.execution.risk_budget import RiskBudgetSizingHelper
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.store import MarketDataStore
from app.ml.drift import FeatureDriftMonitor
from app.ml.predictor import MLInferenceService
from app.ml.registry import ModelRegistry
from app.ml.trainer import MLTrainingPipeline
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy
from app.risk.sizing import compute_pip_value_per_std_lot
from app.strategies.evaluator import DeterministicStrategyEvaluator
from app.strategies.generator import HybridStrategyGenerator


@dataclass(frozen=True)
class DemoTradeScenarioConfig:
    """Configuration for the verified $50-risk DEMO / PAPER trade."""

    symbol: str = "EURUSD"
    timeframe: Timeframe = Timeframe.M15
    initial_balance_usd: Decimal = Decimal("10000.00")
    risk_per_trade_pct: Decimal = Decimal("0.5")  # 0.5% of $10,000 = $50.00 exact budget
    base_spread_pips: Decimal = Decimal("0.8")
    slippage_pips: Decimal = Decimal("0.2")
    commission_per_lot: Decimal = Decimal("7.00")
    training_bars: int = 360
    model_name: str = "eurusd_m15_dir"
    model_version: str = "v1.0.0"
    operator_id: str = "operator"


def _build_training_and_entry_bars(
    symbol: str, timeframe: Timeframe, count: int
) -> list[CandleEvent]:
    """Generate deterministic trending M15 candles ending inside Monday London/NY overlap."""
    end_ts = datetime(2026, 10, 5, 14, 0, tzinfo=UTC)  # Monday 14:00 UTC (London/NY overlap)
    start_ts = end_ts - timedelta(minutes=15 * (count - 1))
    bars: list[CandleEvent] = []
    for i in range(count):
        # Smooth multi-swing uptrend so ML trains on real BULLISH/NEUTRAL/BEARISH swings
        wave = 0.00055 * float(np.sin(i * 0.28))
        drift = i * 0.00010
        mid = 1.07200 + drift + wave
        o = Decimal(f"{mid - 0.00010:.5f}")
        c = Decimal(f"{mid + 0.00012:.5f}")
        h = max(o, c) + Decimal("0.00022")
        lo = min(o, c) - Decimal("0.00018")
        bars.append(
            CandleEvent(
                symbol=symbol,
                timeframe=timeframe,
                open_time_utc=start_ts + timedelta(minutes=15 * i),
                open=o,
                high=h,
                low=lo,
                close=c,
                tick_volume=110 + (i % 40) * 4,
                spread_open_pts=8,
                spread_max_pts=10,
                spread_close_pts=8,
                spread_quality="tick_agg",
                is_complete=True,
            )
        )
    return bars


def _dec_or_none(val: float, digits: int = 5) -> Decimal | None:
    if not np.isfinite(val):
        return None
    return Decimal(f"{val:.{digits}f}")


class DemoTradeRunner:
    """Executes one complete $50-risk DEMO / PAPER trade through every trust zone."""

    def __init__(self, config: DemoTradeScenarioConfig | None = None) -> None:
        self._cfg = config or DemoTradeScenarioConfig()

    def run(
        self,
        *,
        sentinel_path: Path,
        model_dir: Path | None = None,
        output_json_path: Path | None = None,
        audit_log: AuditLogProtocol | None = None,
        trading_repo: TradingRepository | None = None,
    ) -> TradeExecutionReportDTO:
        cfg = self._cfg
        audit: AuditLogProtocol = audit_log or InMemoryAuditLog()
        ks = KillSwitchController(
            sentinel_path=sentinel_path,
            audit_log=audit,
            initial_state=KillSwitchState.LOCKED_OUT,
        )
        # Fail-closed check: refuse execution if OS sentinel lockfile exists
        if ks.sentinel_present:
            raise RuntimeError(f"Kill switch OS sentinel present at {sentinel_path}")

        store = MarketDataStore()
        inst = store.get_instrument(cfg.symbol)
        if inst is None:
            raise ValueError(f"Unknown instrument {cfg.symbol}")

        bars = _build_training_and_entry_bars(cfg.symbol, cfg.timeframe, cfg.training_bars)
        for b in bars:
            store.record_candle(b)

        # 1. Train & cryptographically verify pure-NumPy ML model on historical prefix
        train_bars = bars[:-12]
        registry = ModelRegistry(model_dir)
        train_res = MLTrainingPipeline(
            horizon_bars=4, threshold_bps=5.0, n_splits=3, max_iter=200
        ).train(
            train_bars,
            model_name=cfg.model_name,
            model_version=cfg.model_version,
            registry=registry,
        )
        promoted = registry.promote_to_demo(cfg.model_name, cfg.model_version)
        ml_service = MLInferenceService(
            artifact=promoted,
            drift_monitor=FeatureDriftMonitor(z_threshold=3.5),
            min_confidence=Decimal("0.45"),
        )
        ml_agent = MLAdvisoryAgent(ml_service)

        # 2. Prepare point-in-time EconomicCalendarGuard (released positive EUR macro surprise)
        entry_bar = bars[-1]
        entry_time = entry_bar.open_time_utc.astimezone(UTC)
        calendar = EconomicCalendarGuard()
        calendar.add_event(
            EconomicEventDTO(
                event_id="ev-eur-pmi-20261005",
                provider="demo_fixture",
                currency="EUR",
                category="MACRO_T2",
                impact="MEDIUM",
                title="Eurozone Services PMI (Final)",
                scheduled_time_utc=entry_time - timedelta(hours=3),
                released_time_utc=entry_time - timedelta(hours=3),
                ingested_at_utc=entry_time - timedelta(hours=3),
                actual="52.4",
                forecast="51.6",
                previous="51.2",
            )
        )

        # 3. Compute technical snapshot & exact indicator readings for report
        snapshot = build_technical_snapshot(cfg.symbol, cfg.timeframe, bars, bars_required=200)
        close_s = pd.Series([float(b.close) for b in bars], dtype=float)
        high_s = pd.Series([float(b.high) for b in bars], dtype=float)
        low_s = pd.Series([float(b.low) for b in bars], dtype=float)
        ema20_val = _dec_or_none(float(ema(close_s, 20).iloc[-1]))
        ema50_val = _dec_or_none(float(ema(close_s, 50).iloc[-1]))
        ema200_val = _dec_or_none(float(ema(close_s, 200).iloc[-1]))
        rsi_val = _dec_or_none(float(rsi(close_s, 14).iloc[-1]), 2)
        macd_hist_val = _dec_or_none(float(macd(close_s)["histogram"].iloc[-1]), 6)
        atr_val = _dec_or_none(float(atr(high_s, low_s, close_s, 14).iloc[-1]), 5)
        bb = bollinger_bands(close_s, period=20, std_dev=2.0, ddof=0)
        bb_up = _dec_or_none(float(bb["upper"].iloc[-1]))
        bb_mid = _dec_or_none(float(bb["middle"].iloc[-1]))
        bb_lo = _dec_or_none(float(bb["lower"].iloc[-1]))

        spread_px = cfg.base_spread_pips * inst.pip_size
        entry_tick = TickEvent(
            symbol=cfg.symbol,
            bid=entry_bar.close,
            ask=entry_bar.close + spread_px,
            spread_pips=cfg.base_spread_pips,
            ts_utc=entry_time,
        )

        # 4. Run AI advisory agents & HybridDecisionEngine
        correlation_id = uuid4()
        ta_agent = TechnicalAnalysisAgent()
        ta_view = ta_agent.assess(snapshot)
        ml_pred = ml_agent.assess(cfg.symbol, cfg.timeframe, bars, now_utc=entry_time)
        fa = DeterministicFundamentalAgent(calendar).assess(
            cfg.symbol, as_of_utc=entry_time, correlation_id=correlation_id
        )
        generator = HybridStrategyGenerator(technical_agent=ta_agent)
        fusion = generator.evaluate_decision(
            snapshot=snapshot, ml_prediction=ml_pred, fundamental=fa
        )
        summary = StateSummaryBuilder.build(
            technical=snapshot, ml_prediction=ml_pred, fundamental=fa, as_of_utc=entry_time
        )
        explanation = Tier0TemplateExplainer().explain(
            correlation_id=correlation_id,
            action=fusion.action,
            confidence=fusion.confidence,
            summary=summary,
            notes=list(fusion.reasons),
            now_utc=entry_time,
        )

        # 5. Generate unsigned TradeProposal (NO lot_size) & run independent evaluator
        proposal = generator.generate(
            snapshot=snapshot,
            tick=entry_tick,
            instrument=inst,
            correlation_id=correlation_id,
            atr_price=atr_val,
            ml_prediction=ml_pred,
            fundamental=fa,
            now_utc=entry_time,
        )
        if proposal is None:
            raise RuntimeError(f"Expected actionable BUY/SELL proposal, got HOLD: {fusion.reasons}")
        if trading_repo is not None:
            trading_repo.record_proposal(proposal)
        evaluator = DeterministicStrategyEvaluator()
        evaluation = evaluator.evaluate(
            proposal=proposal,
            snapshot=snapshot,
            tick=entry_tick,
            instrument=inst,
            now_utc=entry_time,
        )
        if trading_repo is not None:
            trading_repo.record_evaluation(evaluation)
        if evaluation.verdict != "PASS":
            raise RuntimeError(f"Independent evaluator rejected proposal: {evaluation.fail_codes}")

        # 6. Operator explicitly re-arms kill switch & runs DeterministicRiskEngine Gates 0-9
        ks.rearm(
            actor_id=cfg.operator_id,
            note="All pre-flight safety checks verified clear for $50 demo trade.",
            phrase=REQUIRED_REARM_PHRASE,
        )
        policy = RiskPolicy(risk_per_trade_pct=cfg.risk_per_trade_pct)
        pm = PortfolioManager(
            initial_balance=cfg.initial_balance_usd, execution_mode=ExecutionMode.PAPER_SIM
        )
        re = DeterministicRiskEngine(policy=policy, kill_switch=ks)
        sim = PaperSimulatorAdapter(
            public_key=re.public_key,
            kill_switch=ks,
            commission_per_lot=cfg.commission_per_lot,
            slippage_pips=cfg.slippage_pips,
        )
        om = OrderManager(
            adapter=sim,
            portfolio_manager=pm,
            audit_log=audit,
            trading_repo=trading_repo,
            broker_account_id="PAPER_SIM",
        )

        decision, token = re.evaluate(
            proposal=proposal,
            evaluation=evaluation,
            instrument=inst,
            tick=entry_tick,
            portfolio=pm.snapshot(now_utc=entry_time),
            now_utc=entry_time,
            news_blackout_active=fa.news_blackout_active,
        )
        if trading_repo is not None:
            trading_repo.record_risk_decision(decision)
        if decision.verdict != "APPROVED" or token is None:
            raise RuntimeError(f"Risk Engine rejected proposal: {decision.rejection_codes}")

        # 7. Submit approved order via Ed25519 token
        open_order, _open_fill, pos = om.submit_approved(
            decision=decision, token=token, instrument=inst, now_utc=entry_time
        )
        if pos is None:
            raise RuntimeError("OrderManager did not open a demo position")

        # 8. Compute exact $50 risk-budget audit details
        entry_exec = token.entry_ref_price
        sl_pips = (abs(entry_exec - token.stop_loss) / inst.pip_size).quantize(Decimal("0.1"))
        tp_pips = (abs(token.take_profit - entry_exec) / inst.pip_size).quantize(Decimal("0.1"))
        pip_val = compute_pip_value_per_std_lot(
            symbol=inst.symbol,
            pip_size=inst.pip_size,
            contract_size=inst.contract_size,
            entry_price=entry_exec,
        )
        sizing = RiskBudgetSizingHelper.compute(
            equity_usd=cfg.initial_balance_usd,
            risk_pct=cfg.risk_per_trade_pct,
            sl_pips=sl_pips,
            pip_value_per_std_lot=pip_val,
            contract_size=inst.contract_size,
            entry_price=entry_exec,
            commission_per_lot=cfg.commission_per_lot,
            expected_slippage_pips=cfg.slippage_pips,
        )

        # 9. Simulate deterministic take-profit continuation exit 3 hours later (12 M15 bars)
        exit_time = entry_time + timedelta(hours=3)
        exit_price = (
            token.take_profit - (cfg.slippage_pips * inst.pip_size)
            if proposal.side == Side.BUY
            else token.take_profit + (cfg.slippage_pips * inst.pip_size)
        )
        _close_order, trade = om.close_position_by_id(
            position_id=pos.position_id,
            exit_price=exit_price,
            contract_size=inst.contract_size,
            reason="take_profit",
            actor_id="paper_position_monitor",
            now_utc=exit_time,
        )

        costs = TransactionCostModel.calculate(
            lots=pos.open_lot,
            spread_pips=cfg.base_spread_pips,
            slippage_pips=cfg.slippage_pips,
            pip_value_per_std_lot=pip_val,
            commission_per_lot=cfg.commission_per_lot,
            side=proposal.side,
            opened_at_utc=entry_time,
            closed_at_utc=exit_time,
        )

        chain_ok, _bad_idx = audit.verify_chain()
        latest_audit = audit.list_events(limit=1)
        last_hash = latest_audit[0].record_hash if latest_audit else "0" * 64

        market_ctx = TradeMarketContextDTO(
            symbol=cfg.symbol,
            timeframe=cfg.timeframe,
            bars_analyzed=len(bars),
            trend=snapshot.trend,
            trend_strength=snapshot.trend_strength,
            volatility_class=snapshot.volatility_class,
            market_condition=snapshot.market_condition,
            ema_20=ema20_val,
            ema_50=ema50_val,
            ema_200=ema200_val,
            rsi_14=rsi_val,
            macd_histogram=macd_hist_val,
            atr_14=atr_val,
            bb_upper=bb_up,
            bb_middle=bb_mid,
            bb_lower=bb_lo,
            bid_at_entry=entry_tick.bid,
            ask_at_entry=entry_tick.ask,
            spread_pips_at_entry=entry_tick.spread_pips,
            checklist=list(snapshot.checklist),
            sr_zones=list(snapshot.sr_zones),
        )
        ai_trace = TradeAIDecisionTraceDTO(
            strategy_id=generator.strategy_id,
            evaluator_id=evaluator.evaluator_id,
            evaluator_verdict=evaluation.verdict,
            expected_net_rr=evaluation.expected_net_rr,
            technical_bias=ta_view.bias,
            technical_confidence=ta_view.confidence,
            ml_prediction=ml_pred,
            ml_model_sha256=promoted.metadata.artifact_sha256,
            fundamental_assessment=fa,
            fusion_action=fusion.action,
            fusion_confidence=fusion.confidence,
            fusion_reasons=list(fusion.reasons),
            explanation=explanation,
            hitl_operator=cfg.operator_id,
            hitl_decision="APPROVE",
        )
        risk_audit = TradeRiskAuditDTO(
            policy_version_id=policy.policy_version_id,
            risk_budget_usd=sizing.target_risk_usd,
            risk_per_trade_pct=cfg.risk_per_trade_pct,
            approved_lots=pos.open_lot,
            sl_pips=sl_pips,
            tp_pips=tp_pips,
            pip_value_per_std_lot=pip_val,
            loss_per_std_lot_usd=sizing.loss_per_std_lot_usd,
            effective_leverage=sizing.effective_leverage,
            approval_token_id=token.token_id,
            token_ttl_seconds=5,
            kill_switch_state_at_entry=ks.effective_state.value,
            rule_checks=list(decision.rule_checks),
        )
        report = TradeReportBuilder.build(
            correlation_id=correlation_id,
            order_id=open_order.order_id,
            position_id=pos.position_id,
            execution_mode=ExecutionMode.PAPER_SIM,
            symbol=cfg.symbol,
            timeframe=cfg.timeframe,
            side=proposal.side,
            volume_lots=pos.open_lot,
            entry_price=pos.entry_price,
            exit_price=exit_price,
            stop_loss=token.stop_loss,
            take_profit=token.take_profit,
            gross_pnl_usd=trade.gross_pnl,
            costs=costs,
            close_reason=trade.close_reason,
            balance_before_usd=cfg.initial_balance_usd,
            opened_at_utc=entry_time,
            closed_at_utc=exit_time,
            audit_chain_verified=chain_ok,
            audit_last_record_hash=last_hash,
            market_context=market_ctx,
            ai_trace=ai_trace,
            risk_audit=risk_audit,
        )
        if output_json_path is not None:
            TradeReportStore.save_json_file(report, output_json_path)
        _ = train_res
        return report
