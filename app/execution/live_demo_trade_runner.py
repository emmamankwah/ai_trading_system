"""Live MetaTrader 5 Demo (`demo_mt5`) trade runner communicating strictly over loopback IPC.

Zero broker credentials are handled here. All orders pass the independent evaluator,
deterministic Risk Engine Gates 0–8, and a <=5s Ed25519 approval token bound to the
verified MT5 demo account login before reaching `services/mt5_gateway`.
"""

from __future__ import annotations

import base64
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx
import numpy as np
import pandas as pd
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.agents.explainer import Tier0TemplateExplainer
from app.agents.fundamental_agent import DeterministicFundamentalAgent
from app.agents.ml_agent import MLAdvisoryAgent
from app.agents.state_summary import StateSummaryBuilder
from app.agents.technical_agent import TechnicalAnalysisAgent
from app.analysis.indicators import atr, bollinger_bands, ema, macd, rsi
from app.analysis.snapshot import build_technical_snapshot
from app.db.audit import AuditLogProtocol, InMemoryAuditLog
from app.db.trading_repo import TradingRepository
from app.domain.enums import ExecutionMode, KillSwitchState, OrderStatus, Timeframe
from app.domain.market import CandleEvent, InstrumentDTO, TickEvent
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.domain.trade_report import (
    TradeAIDecisionTraceDTO,
    TradeExecutionReportDTO,
    TradeMarketContextDTO,
    TradeRiskAuditDTO,
)
from app.execution.cost_model import TransactionCostModel
from app.execution.mt5_adapter import MT5DemoAdapter
from app.execution.order_manager import OrderManager
from app.execution.report_builder import TradeReportBuilder
from app.execution.report_store import TradeReportStore
from app.execution.risk_budget import RiskBudgetSizingHelper
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.mt5_feed import _detect_whole_hour_offset
from app.market_data.store import MarketDataStore
from app.market_data.validator import DataQualityValidator
from app.ml.drift import FeatureDriftMonitor
from app.ml.predictor import MLInferenceService
from app.ml.registry import ModelIntegrityError, ModelRegistry
from app.monitoring.reconciliation import ReconciliationService
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import load_risk_policy
from app.risk.sizing import compute_pip_value_per_std_lot
from app.strategies.evaluator import DeterministicStrategyEvaluator
from app.strategies.generator import HybridStrategyGenerator


def _dec_or_none(val: float, digits: int = 5) -> Decimal | None:
    if not np.isfinite(val):
        return None
    return Decimal(f"{val:.{digits}f}")


def _to_decimal(val: object, default: str = "0") -> Decimal:
    if val is None:
        return Decimal(default)
    return Decimal(str(val))


def _to_int(val: object, default: int = 0) -> int:
    if isinstance(val, bool):
        return default
    if isinstance(val, (int, float, str)):
        return int(val)
    return default


def _str_list(val: object) -> list[str]:
    if isinstance(val, list):
        return [str(v) for v in val]
    return []


@dataclass(frozen=True)
class LiveMT5DemoConfig:
    """Configuration for a single real-market `demo_mt5` trade run."""

    gateway_url: str = "http://127.0.0.1:8787"
    symbol: str = "EURUSD"
    timeframe: Timeframe = Timeframe.M15
    bar_count: int = 260
    max_risk_usd: Decimal = Decimal("50.00")
    commission_per_lot: Decimal = Decimal("7.00")
    operator_id: str = "operator"
    model_name: str | None = None
    model_version: str = "v2.0.0"
    close_after_seconds: int | None = None
    max_tick_age_seconds: int = 15
    risk_policy_path: Path = Path("config/risk_policy.yaml")


@dataclass(frozen=True)
class LiveDemoPreflightResult:
    """Read-only live MT5 market, AI decision, and deterministic risk preflight snapshot."""

    gateway_status: str
    demo_mode: str
    account_login_masked: str
    balance_usd: Decimal
    equity_usd: Decimal
    currency: str
    leverage: int
    open_broker_positions: int
    symbol: str
    bid: Decimal
    ask: Decimal
    spread_pips: Decimal
    tick_age_seconds: float
    tick_valid: bool
    tick_reject_reason: str | None
    market_open: bool
    market_status: str
    bars_fetched: int
    trend: str | None
    trend_strength: str | None
    volatility_class: str | None
    market_condition: str | None
    rsi_14: Decimal | None
    ai_action: str
    ai_confidence: Decimal
    ai_reasons: list[str]
    ml_status: str
    ml_class: str
    ml_confidence: Decimal
    evaluator_verdict: str | None
    risk_verdict: str | None
    risk_rejections: list[str]
    target_risk_usd: Decimal
    approved_lots: Decimal | None
    stop_loss: Decimal | None
    take_profit: Decimal | None


@dataclass(frozen=True)
class LiveDemoExecutionResult:
    """Combined outcome of preflight plus optional approved MT5 demo execution."""

    preflight: LiveDemoPreflightResult
    executed: bool
    order_id: str | None = None
    order_status: str | None = None
    broker_retcode: int | None = None
    broker_position_ticket: str | None = None
    fill_price: Decimal | None = None
    reconciled: bool | None = None
    closed: bool = False
    report: TradeExecutionReportDTO | None = None
    notes: str = ""


class LiveMT5DemoTradeRunner:
    """Runs preflight and explicit HITL-approved `demo_mt5` trades over loopback IPC."""

    def __init__(
        self,
        *,
        config: LiveMT5DemoConfig,
        ipc_auth_token: str,
        signing_key: Ed25519PrivateKey,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._cfg = config
        self._adapter = MT5DemoAdapter(
            gateway_url=config.gateway_url,
            ipc_auth_token=ipc_auth_token,
            timeout_seconds=10.0,
            http_client=http_client,
        )
        self._signing_key = signing_key
        self._broker_offset_seconds: int | None = None

    def _normalize_ts(self, broker_ts_utc: datetime, now_utc: datetime) -> datetime:
        # Only normalize whole-hour offsets where the broker server clock is AHEAD of UTC
        # (e.g. MetaQuotes UTC+2 / UTC+3). Never shift a stale past tick forward to appear fresh.
        if self._broker_offset_seconds is None:
            detected = _detect_whole_hour_offset(broker_ts_utc, now_utc)
            if detected > 0:
                self._broker_offset_seconds = detected
            else:
                return broker_ts_utc
        return broker_ts_utc - timedelta(seconds=self._broker_offset_seconds)

    def _load_ml_agent(self, model_dir: Path | None) -> tuple[MLAdvisoryAgent, str | None]:
        if model_dir is None or not model_dir.exists():
            return MLAdvisoryAgent(MLInferenceService(artifact=None)), None
        base_name = (
            self._cfg.model_name
            or f"{self._cfg.symbol.lower()}_{self._cfg.timeframe.value.lower()}_dir"
        )
        candidates = [model_dir / f"{base_name}__{self._cfg.model_version}.json"]
        if self._cfg.model_version != "v1.0.0":
            candidates.append(model_dir / f"{base_name}__v1.0.0.json")
        artifact_path = next((p for p in candidates if p.exists()), None)
        if artifact_path is None:
            return MLAdvisoryAgent(MLInferenceService(artifact=None)), None
        try:
            reg = ModelRegistry(model_dir)
            artifact = reg.load_verified(artifact_path)
            svc = MLInferenceService(
                artifact=artifact,
                drift_monitor=FeatureDriftMonitor(z_threshold=3.5),
                min_confidence=Decimal("0.45"),
            )
            return MLAdvisoryAgent(svc), artifact.metadata.artifact_sha256
        except ModelIntegrityError:
            return MLAdvisoryAgent(MLInferenceService(artifact=None)), None

    def _compute_effective_risk_pct(self, equity: Decimal, max_policy_pct: Decimal) -> Decimal:
        if equity <= 0:
            return max_policy_pct
        pct_for_budget = (self._cfg.max_risk_usd / equity) * Decimal("100")
        capped = min(max_policy_pct, pct_for_budget)
        # Never drop below 0.01% due to rounding on very large demo balances unless budget < 0.01%
        return max(Decimal("0.01"), capped.quantize(Decimal("0.01")))

    def run(
        self,
        *,
        sentinel_path: Path,
        model_dir: Path | None = Path("data/models"),
        output_json_path: Path | None = None,
        preflight_only: bool = True,
        approved_by_human: bool = False,
        now_utc: datetime | None = None,
        audit_log: AuditLogProtocol | None = None,
        trading_repo: TradingRepository | None = None,
    ) -> LiveDemoExecutionResult:
        cfg = self._cfg
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)

        # 1. Verify gateway health, 6-point DemoGuard, and sentinel absence
        health = self._adapter.get_health()
        gw_status = str(health.get("status", "not_ready"))
        gw_mode = str(health.get("mode", "UNKNOWN"))
        login_masked = str(health.get("account_login_masked") or "****")
        if gw_status != "ok" or gw_mode != "DEMO_MT5":
            raise RuntimeError(
                f"MT5 Demo Gateway not ready: status={gw_status!r} mode={gw_mode!r}"
            )
        if sentinel_path.exists():
            raise RuntimeError(f"Kill switch OS sentinel present at {sentinel_path}")

        # 2. Fetch live account state, open broker positions, and symbol spec
        account_data = self._adapter.get_account()
        account_login_raw = account_data.get("account_login")
        if account_login_raw is None:
            raise RuntimeError("Gateway /v1/account did not return account_login")
        account_login = str(account_login_raw)
        balance = _to_decimal(account_data.get("balance"), "0.00")
        equity = _to_decimal(account_data.get("equity"), "0.00")
        currency = str(account_data.get("currency", "USD"))
        leverage = _to_int(account_data.get("leverage"), 30)
        broker_positions = self._adapter.list_positions()

        store = MarketDataStore()
        inst = store.get_instrument(cfg.symbol)
        if inst is None:
            raise RuntimeError(f"Instrument {cfg.symbol} not found in config/pairs.yaml")

        spec_data = self._adapter.get_symbol_spec(inst.broker_symbol)
        if spec_data is not None:
            inst = InstrumentDTO(
                symbol=inst.symbol,
                display_symbol=inst.display_symbol,
                broker_symbol=inst.broker_symbol,
                base_ccy=inst.base_ccy,
                quote_ccy=inst.quote_ccy,
                pip_size=inst.pip_size,
                price_digits=_to_int(spec_data.get("digits"), inst.price_digits),
                contract_size=_to_decimal(
                    spec_data.get("contract_size"), str(inst.contract_size)
                ),
                min_lot=_to_decimal(spec_data.get("volume_min"), str(inst.min_lot)),
                max_lot=_to_decimal(spec_data.get("volume_max"), str(inst.max_lot)),
                lot_step=_to_decimal(spec_data.get("volume_step"), str(inst.lot_step)),
                max_spread_pips=inst.max_spread_pips,
                is_active=inst.is_active,
            )

        # 3. Fetch completed real broker bars and live Bid/Ask quote
        raw_bars = self._adapter.get_rates(inst.broker_symbol, cfg.timeframe.value, cfg.bar_count)
        bars: list[CandleEvent] = []
        for row in raw_bars:
            open_ts = datetime.fromisoformat(str(row["open_time_utc"])).astimezone(UTC)
            bars.append(
                CandleEvent(
                    symbol=inst.symbol,
                    timeframe=cfg.timeframe,
                    open_time_utc=open_ts,
                    open=_to_decimal(row["open"]),
                    high=_to_decimal(row["high"]),
                    low=_to_decimal(row["low"]),
                    close=_to_decimal(row["close"]),
                    tick_volume=_to_int(row.get("tick_volume"), 0),
                    spread_open_pts=(
                        _to_int(row["spread_pts"]) if row.get("spread_pts") is not None else None
                    ),
                    spread_max_pts=(
                        _to_int(row["spread_pts"]) if row.get("spread_pts") is not None else None
                    ),
                    spread_close_pts=(
                        _to_int(row["spread_pts"]) if row.get("spread_pts") is not None else None
                    ),
                    spread_quality="mt5_min_only",
                    is_complete=True,
                )
            )
            store.record_candle(bars[-1])

        tick_data = self._adapter.get_tick(inst.broker_symbol)
        if tick_data is None:
            raise RuntimeError(f"MT5 returned no quote tick for {inst.broker_symbol}")
        bid = _to_decimal(tick_data["bid"])
        ask = _to_decimal(tick_data["ask"])
        spread_pips = ((ask - bid) / inst.pip_size).quantize(Decimal("0.1"))
        raw_tick_ts = datetime.fromisoformat(str(tick_data["ts_utc"])).astimezone(UTC)
        tick_ts = self._normalize_ts(raw_tick_ts, now)
        tick_age = max(0.0, (now - tick_ts).total_seconds())
        entry_tick = TickEvent(
            symbol=inst.symbol,
            bid=bid,
            ask=ask,
            spread_pips=spread_pips,
            ts_utc=tick_ts,
            stale_threshold_ms=cfg.max_tick_age_seconds * 1000,
        )
        validator = DataQualityValidator()
        val_res = validator.validate_tick(
            entry_tick, now_utc=now, max_age_seconds=cfg.max_tick_age_seconds
        )
        store.record_tick(entry_tick)

        # 4. Technical indicators, AI agents, and hybrid fusion
        snapshot = build_technical_snapshot(cfg.symbol, cfg.timeframe, bars, bars_required=200)
        close_s = pd.Series([float(b.close) for b in bars], dtype=float)
        high_s = pd.Series([float(b.high) for b in bars], dtype=float)
        low_s = pd.Series([float(b.low) for b in bars], dtype=float)
        ema20_val = _dec_or_none(float(ema(close_s, 20).iloc[-1])) if len(bars) >= 20 else None
        ema50_val = _dec_or_none(float(ema(close_s, 50).iloc[-1])) if len(bars) >= 50 else None
        ema200_val = _dec_or_none(float(ema(close_s, 200).iloc[-1])) if len(bars) >= 200 else None
        rsi_val = _dec_or_none(float(rsi(close_s, 14).iloc[-1]), 2) if len(bars) >= 15 else None
        macd_hist_val = (
            _dec_or_none(float(macd(close_s)["histogram"].iloc[-1]), 6) if len(bars) >= 35 else None
        )
        atr_val = (
            _dec_or_none(float(atr(high_s, low_s, close_s, 14).iloc[-1]), 5)
            if len(bars) >= 15
            else None
        )
        bb_up = bb_mid = bb_lo = None
        if len(bars) >= 20:
            bb = bollinger_bands(close_s, period=20, std_dev=2.0, ddof=0)
            bb_up = _dec_or_none(float(bb["upper"].iloc[-1]))
            bb_mid = _dec_or_none(float(bb["middle"].iloc[-1]))
            bb_lo = _dec_or_none(float(bb["lower"].iloc[-1]))

        correlation_id = uuid4()
        ta_agent = TechnicalAnalysisAgent()
        ta_view = ta_agent.assess(snapshot)
        ml_agent, ml_sha = self._load_ml_agent(model_dir)
        ml_pred = ml_agent.assess(cfg.symbol, cfg.timeframe, bars, now_utc=now)
        calendar = EconomicCalendarGuard()
        fa = DeterministicFundamentalAgent(calendar).assess(
            cfg.symbol, as_of_utc=now, correlation_id=correlation_id
        )
        generator = HybridStrategyGenerator(technical_agent=ta_agent)
        fusion = generator.evaluate_decision(
            snapshot=snapshot, ml_prediction=ml_pred, fundamental=fa
        )
        summary = StateSummaryBuilder.build(
            technical=snapshot, ml_prediction=ml_pred, fundamental=fa, as_of_utc=now
        )
        explanation = Tier0TemplateExplainer().explain(
            correlation_id=correlation_id,
            action=fusion.action,
            confidence=fusion.confidence,
            summary=summary,
            notes=list(fusion.reasons),
            now_utc=now,
        )

        # 5. Proposal & independent evaluation
        proposal = generator.generate(
            snapshot=snapshot,
            tick=entry_tick,
            instrument=inst,
            correlation_id=correlation_id,
            atr_price=atr_val,
            ml_prediction=ml_pred,
            fundamental=fa,
            now_utc=now,
        )
        base_policy = load_risk_policy(cfg.risk_policy_path)
        eff_risk_pct = self._compute_effective_risk_pct(equity, base_policy.risk_per_trade_pct)
        policy = base_policy.model_copy(update={"risk_per_trade_pct": eff_risk_pct})
        target_risk = (equity * eff_risk_pct / Decimal("100")).quantize(Decimal("0.01"))

        evaluation = None
        decision = None
        token = None
        audit: AuditLogProtocol = audit_log or InMemoryAuditLog()
        ks = KillSwitchController(
            sentinel_path=sentinel_path,
            audit_log=audit,
            initial_state=KillSwitchState.LOCKED_OUT,
        )
        ks.rearm(
            actor_id=cfg.operator_id,
            note="Live MT5 demo pre-flight verified.",
            phrase=REQUIRED_REARM_PHRASE,
        )
        pm = PortfolioManager(initial_balance=balance, execution_mode=ExecutionMode.DEMO_MT5)
        re = DeterministicRiskEngine(
            policy=policy,
            kill_switch=ks,
            execution_mode=ExecutionMode.DEMO_MT5,
            signing_key=self._signing_key,
            account_login=account_login,
        )
        if proposal is not None:
            if not preflight_only and trading_repo is not None:
                trading_repo.record_proposal(proposal)
            evaluator = DeterministicStrategyEvaluator()
            evaluation = evaluator.evaluate(
                proposal=proposal,
                snapshot=snapshot,
                tick=entry_tick,
                instrument=inst,
                now_utc=now,
            )
            if not preflight_only and trading_repo is not None:
                trading_repo.record_evaluation(evaluation)
            decision, token = re.evaluate(
                proposal=proposal,
                evaluation=evaluation,
                instrument=inst,
                tick=entry_tick,
                portfolio=pm.snapshot(now_utc=now),
                now_utc=now,
                news_blackout_active=fa.news_blackout_active,
            )
            if not preflight_only and trading_repo is not None:
                trading_repo.record_risk_decision(decision)

        if val_res.is_valid:
            market_open = True
            market_status = "OPEN_LIVE_TICKS"
        elif tick_age > 60.0:
            market_open = False
            market_status = (
                f"BROKER_MARKET_CLOSED (last tick {tick_ts.isoformat()}, age={int(tick_age)}s)"
            )
        else:
            market_open = False
            market_status = f"DEGRADED ({val_res.reject_reason})"

        preflight = LiveDemoPreflightResult(
            gateway_status=gw_status,
            demo_mode=gw_mode,
            account_login_masked=login_masked,
            balance_usd=balance,
            equity_usd=equity,
            currency=currency,
            leverage=leverage,
            open_broker_positions=len(broker_positions),
            symbol=cfg.symbol,
            bid=bid,
            ask=ask,
            spread_pips=spread_pips,
            tick_age_seconds=round(tick_age, 2),
            tick_valid=val_res.is_valid,
            tick_reject_reason=val_res.reject_reason,
            market_open=market_open,
            market_status=market_status,
            bars_fetched=len(bars),
            trend=snapshot.trend,
            trend_strength=snapshot.trend_strength,
            volatility_class=snapshot.volatility_class,
            market_condition=snapshot.market_condition,
            rsi_14=rsi_val,
            ai_action=fusion.action,
            ai_confidence=fusion.confidence,
            ai_reasons=list(fusion.reasons),
            ml_status=ml_pred.status,
            ml_class=ml_pred.predicted_class,
            ml_confidence=ml_pred.confidence,
            evaluator_verdict=evaluation.verdict if evaluation is not None else None,
            risk_verdict=decision.verdict if decision is not None else None,
            risk_rejections=list(decision.rejection_codes) if decision is not None else [],
            target_risk_usd=target_risk,
            approved_lots=decision.approved_lot_size if decision is not None else None,
            stop_loss=proposal.proposed_sl if proposal is not None else None,
            take_profit=proposal.proposed_tp if proposal is not None else None,
        )

        if preflight_only:
            return LiveDemoExecutionResult(
                preflight=preflight,
                executed=False,
                notes="Preflight only — no order sent.",
            )
        if not approved_by_human:
            return LiveDemoExecutionResult(
                preflight=preflight,
                executed=False,
                notes="Explicit human approval flag required before sending demo order.",
            )
        if not val_res.is_valid:
            return LiveDemoExecutionResult(
                preflight=preflight,
                executed=False,
                notes=f"Tick failed quality gate: {val_res.reject_reason}",
            )
        if proposal is None or evaluation is None:
            return LiveDemoExecutionResult(
                preflight=preflight,
                executed=False,
                notes=f"AI decision is HOLD — no order sent: {', '.join(fusion.reasons)}",
            )
        if decision is None or token is None or decision.verdict != "APPROVED":
            rej = ", ".join(decision.rejection_codes) if decision is not None else "NO_DECISION"
            return LiveDemoExecutionResult(
                preflight=preflight,
                executed=False,
                notes=f"Risk Engine rejected proposal: {rej}",
            )

        # 6. Execute approved DEMO_MT5 order through isolated MT5DemoGateway
        om = OrderManager(
            adapter=self._adapter,
            portfolio_manager=pm,
            audit_log=audit,
            trading_repo=trading_repo,
            broker_account_id=account_login,
        )
        open_order, open_fill, pos = om.submit_approved(
            decision=decision, token=token, instrument=inst, now_utc=now
        )
        if open_order.status != OrderStatus.FILLED or open_fill is None or pos is None:
            return LiveDemoExecutionResult(
                preflight=preflight,
                executed=False,
                order_id=str(open_order.order_id),
                order_status=open_order.status.value,
                broker_retcode=open_order.broker_retcode,
                notes=f"MT5 gateway did not fill order: status={open_order.status.value}",
            )

        # 7. Reconcile real broker positions immediately after fill
        recon_positions = self._adapter.list_positions()
        broker_tickets = {str(p["ticket"]) for p in recon_positions}
        local_tickets = {pos.broker_position_ticket or str(pos.position_id)}
        recon_out = ReconciliationService().reconcile(
            broker_tickets=broker_tickets,
            local_tickets=local_tickets,
            kill_switch=None,
            now_utc=datetime.now(UTC),
        )

        # 8. Optionally hold and close cleanly using real integer broker position ticket
        closed = False
        exit_price = open_fill.fill_price
        closed_at = datetime.now(UTC)
        close_reason = "left_open_with_sl_tp"
        gross_pnl = Decimal("0.00")
        commission = cfg.commission_per_lot * open_fill.fill_lot
        swap = Decimal("0.00")
        if cfg.close_after_seconds is not None and cfg.close_after_seconds >= 0:
            if cfg.close_after_seconds > 0:
                time.sleep(cfg.close_after_seconds)
            exit_tick_data = self._adapter.get_tick(inst.broker_symbol)
            if exit_tick_data is not None:
                exit_price = (
                    _to_decimal(exit_tick_data["bid"])
                    if pos.side.value == "BUY"
                    else _to_decimal(exit_tick_data["ask"])
                )
            closed_at = datetime.now(UTC)
            _, trade = om.close_position_by_id(
                position_id=pos.position_id,
                exit_price=exit_price,
                contract_size=inst.contract_size,
                reason="operator_close_after_verify",
                actor_id=cfg.operator_id,
                now_utc=closed_at,
            )
            closed = True
            close_reason = trade.close_reason
            gross_pnl = trade.gross_pnl
            recent_deals = self._adapter.list_recent_deals(now - timedelta(minutes=5))
            pos_ticket = pos.broker_position_ticket
            matching = [
                d
                for d in recent_deals
                if pos_ticket and str(d.get("position_ticket")) == pos_ticket
            ]
            if matching:
                commission = sum(
                    (abs(_to_decimal(d.get("commission"))) for d in matching), Decimal("0.00")
                )
                swap = sum((_to_decimal(d.get("swap")) for d in matching), Decimal("0.00"))
                broker_gross = sum(
                    (_to_decimal(d.get("profit")) for d in matching), Decimal("0.00")
                )
                if broker_gross != Decimal("0.00"):
                    gross_pnl = broker_gross

        audit_ok, _ = audit.verify_chain()
        last_hash = audit.list_events(limit=1)[0].record_hash
        pip_val = compute_pip_value_per_std_lot(
            symbol=inst.symbol,
            pip_size=inst.pip_size,
            contract_size=inst.contract_size,
            entry_price=open_fill.fill_price,
        )
        sl_pips = (abs(open_fill.fill_price - proposal.proposed_sl) / inst.pip_size).quantize(
            Decimal("0.1")
        )
        tp_pips = (abs(proposal.proposed_tp - open_fill.fill_price) / inst.pip_size).quantize(
            Decimal("0.1")
        )
        sizing = RiskBudgetSizingHelper.compute(
            equity_usd=equity,
            risk_pct=policy.risk_per_trade_pct,
            sl_pips=max(Decimal("0.1"), sl_pips),
            pip_value_per_std_lot=pip_val,
            contract_size=inst.contract_size,
            entry_price=open_fill.fill_price,
            commission_per_lot=cfg.commission_per_lot,
            lot_step=inst.lot_step,
            min_lot=inst.min_lot,
            max_lot=inst.max_lot,
        )
        costs = TransactionCostModel.calculate(
            lots=open_fill.fill_lot,
            spread_pips=spread_pips,
            slippage_pips=Decimal("0.0"),
            pip_value_per_std_lot=pip_val,
            commission_per_lot=cfg.commission_per_lot,
            side=pos.side,
            opened_at_utc=now,
            closed_at_utc=closed_at,
        )
        # Override commission/swap with broker values when closed
        if closed:
            total_costs = (costs.spread_cost_usd + commission - swap).quantize(Decimal("0.01"))
            costs = TransactionCostModel.calculate(
                lots=open_fill.fill_lot,
                spread_pips=spread_pips,
                slippage_pips=Decimal("0.0"),
                pip_value_per_std_lot=pip_val,
                commission_per_lot=Decimal("0.00"),
            )
            from app.execution.cost_model import CostBreakdown

            costs = CostBreakdown(
                spread_cost_usd=costs.spread_cost_usd,
                slippage_cost_usd=Decimal("0.00"),
                commission_usd=commission.quantize(Decimal("0.01")),
                swap_usd=swap.quantize(Decimal("0.01")),
                total_costs_usd=total_costs,
            )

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
            bid_at_entry=bid,
            ask_at_entry=ask,
            spread_pips_at_entry=spread_pips,
            checklist=list(snapshot.checklist),
            sr_zones=list(snapshot.sr_zones),
        )
        ai_trace = TradeAIDecisionTraceDTO(
            strategy_id=proposal.strategy_id,
            evaluator_id=evaluation.evaluator_id,
            evaluator_verdict=evaluation.verdict,
            expected_net_rr=evaluation.expected_net_rr,
            technical_bias=ta_view.bias,
            technical_confidence=ta_view.confidence,
            ml_prediction=ml_pred,
            ml_model_sha256=ml_sha,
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
            risk_budget_usd=target_risk,
            risk_per_trade_pct=policy.risk_per_trade_pct,
            approved_lots=open_fill.fill_lot,
            sl_pips=max(Decimal("0.1"), sl_pips),
            tp_pips=max(Decimal("0.1"), tp_pips),
            pip_value_per_std_lot=pip_val.quantize(Decimal("0.0001")),
            loss_per_std_lot_usd=sizing.loss_per_std_lot_usd,
            effective_leverage=sizing.effective_leverage,
            approval_token_id=token.token_id,
            token_ttl_seconds=5,
            kill_switch_state_at_entry="ARMED",
            rule_checks=list(decision.rule_checks),
        )
        report = TradeReportBuilder.build(
            correlation_id=correlation_id,
            order_id=open_order.order_id,
            position_id=UUID(str(pos.position_id)),
            execution_mode=ExecutionMode.DEMO_MT5,
            symbol=cfg.symbol,
            timeframe=cfg.timeframe,
            side=pos.side,
            volume_lots=open_fill.fill_lot,
            entry_price=open_fill.fill_price,
            exit_price=exit_price,
            stop_loss=proposal.proposed_sl,
            take_profit=proposal.proposed_tp,
            gross_pnl_usd=gross_pnl,
            costs=costs,
            close_reason=close_reason,
            balance_before_usd=balance,
            opened_at_utc=now,
            closed_at_utc=closed_at,
            audit_chain_verified=audit_ok,
            audit_last_record_hash=last_hash,
            market_context=market_ctx,
            ai_trace=ai_trace,
            risk_audit=risk_audit,
        )
        if output_json_path is not None:
            TradeReportStore().save_json_file(report, output_json_path)

        return LiveDemoExecutionResult(
            preflight=preflight,
            executed=True,
            order_id=str(open_order.order_id),
            order_status=open_order.status.value,
            broker_retcode=open_order.broker_retcode,
            broker_position_ticket=pos.broker_position_ticket,
            fill_price=open_fill.fill_price,
            reconciled=recon_out.matched,
            closed=closed,
            report=report,
            notes="Executed DEMO_MT5 order via isolated MT5DemoGateway.",
        )


def load_signing_key_from_b64(key_b64: str) -> Ed25519PrivateKey:
    """Decode a raw 32-byte base64-encoded Ed25519 private signing key."""
    return Ed25519PrivateKey.from_private_bytes(base64.b64decode(key_b64))


def read_local_env_kv(path: Path) -> dict[str, str]:
    """Read KEY=VALUE pairs from a local gitignored env file without mutating os.environ."""
    result: dict[str, str] = {}
    if not path.exists():
        return result
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k, v = stripped.split("=", 1)
        result[k.strip()] = v.strip()
    return result


def summarize_preflight(p: LiveDemoPreflightResult) -> dict[str, Any]:
    """Return a JSON-safe, credential-free summary dict for operator CLI display."""
    return {
        "gateway_status": p.gateway_status,
        "demo_mode": p.demo_mode,
        "account_login_masked": p.account_login_masked,
        "balance_usd": str(p.balance_usd),
        "equity_usd": str(p.equity_usd),
        "currency": p.currency,
        "leverage": p.leverage,
        "open_broker_positions": p.open_broker_positions,
        "symbol": p.symbol,
        "bid": str(p.bid),
        "ask": str(p.ask),
        "spread_pips": str(p.spread_pips),
        "tick_age_seconds": p.tick_age_seconds,
        "tick_valid": p.tick_valid,
        "tick_reject_reason": p.tick_reject_reason,
        "market_open": p.market_open,
        "market_status": p.market_status,
        "bars_fetched": p.bars_fetched,
        "trend": p.trend,
        "trend_strength": p.trend_strength,
        "volatility_class": p.volatility_class,
        "market_condition": p.market_condition,
        "rsi_14": str(p.rsi_14) if p.rsi_14 is not None else None,
        "ai_action": p.ai_action,
        "ai_confidence": str(p.ai_confidence),
        "ai_reasons": p.ai_reasons,
        "ml_status": p.ml_status,
        "ml_class": p.ml_class,
        "ml_confidence": str(p.ml_confidence),
        "evaluator_verdict": p.evaluator_verdict,
        "risk_verdict": p.risk_verdict,
        "risk_rejections": p.risk_rejections,
        "target_risk_usd": str(p.target_risk_usd),
        "approved_lots": str(p.approved_lots) if p.approved_lots is not None else None,
        "stop_loss": str(p.stop_loss) if p.stop_loss is not None else None,
        "take_profit": str(p.take_profit) if p.take_profit is not None else None,
    }
