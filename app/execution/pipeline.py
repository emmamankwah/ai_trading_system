"""AIEngineCoordinator: closed candle -> TA/FA/ML -> Strategy -> Evaluator -> Risk/HITL."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

import pandas as pd

from app.agents.explainer import Tier0TemplateExplainer
from app.agents.fundamental_agent import DeterministicFundamentalAgent
from app.agents.llm_gateway import LLMGateway
from app.agents.ml_agent import MLAdvisoryAgent
from app.agents.state_summary import StateSummaryBuilder
from app.agents.technical_agent import TechnicalAnalysisAgent
from app.analysis.indicators import atr
from app.core.event_bus import EventBus
from app.db.trading_repo import TradingRepository
from app.domain.analysis import TechnicalSnapshotDTO
from app.domain.enums import KillSwitchState
from app.domain.events import EventEnvelope
from app.domain.strategy import HitlDecisionResponseDTO, HybridSignalDTO
from app.execution.approvals import PendingApprovalQueue
from app.execution.order_manager import OrderManager
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.sessions import SessionCalendar
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.strategies.evaluator import DeterministicStrategyEvaluator
from app.strategies.generator import HybridStrategyGenerator
from app.strategies.registry import SignalRegistry

DashboardNotifier = Callable[[str, dict[str, Any]], Awaitable[None]]


def _latest_atr_decimal(bars_close_hl: list[tuple[Decimal, Decimal, Decimal]]) -> Decimal | None:
    if len(bars_close_hl) < 15:
        return None
    highs = pd.Series([float(h) for h, _, _ in bars_close_hl], dtype=float)
    lows = pd.Series([float(lo) for _, lo, _ in bars_close_hl], dtype=float)
    closes = pd.Series([float(c) for _, _, c in bars_close_hl], dtype=float)
    series = atr(highs, lows, closes, 14)
    val = float(series.iloc[-1])
    if not pd.notna(val) or val <= 0:
        return None
    return Decimal(f"{val:.6f}")


class AIEngineCoordinator:
    """Connects Trust Zone 2 advisory pipeline to Trust Zone 3 Risk Engine & OrderManager."""

    def __init__(
        self,
        *,
        market_store: MarketDataStore,
        event_bus: EventBus,
        risk_engine: DeterministicRiskEngine,
        order_manager: OrderManager,
        portfolio_manager: PortfolioManager,
        kill_switch: KillSwitchController,
        calendar_guard: EconomicCalendarGuard | None = None,
        session_calendar: SessionCalendar | None = None,
        ml_agent: MLAdvisoryAgent | None = None,
        fundamental_agent: DeterministicFundamentalAgent | None = None,
        ta_agent: TechnicalAnalysisAgent | None = None,
        explainer: Tier0TemplateExplainer | None = None,
        llm_gateway: LLMGateway | None = None,
        strategy_generator: HybridStrategyGenerator | None = None,
        strategy_evaluator: DeterministicStrategyEvaluator | None = None,
        signal_registry: SignalRegistry | None = None,
        approval_queue: PendingApprovalQueue | None = None,
        automation_mode: Literal["semi_auto", "auto"] = "semi_auto",
        notify_dashboard: DashboardNotifier | None = None,
        trading_repo: TradingRepository | None = None,
    ) -> None:
        self._store = market_store
        self._bus = event_bus
        self._risk = risk_engine
        self._om = order_manager
        self._pm = portfolio_manager
        self._ks = kill_switch
        self._repo = trading_repo
        self._calendar = calendar_guard
        self._sessions = session_calendar or SessionCalendar()
        self._ml = ml_agent or MLAdvisoryAgent()
        self._fa = fundamental_agent or DeterministicFundamentalAgent(calendar_guard)
        self._ta = ta_agent or TechnicalAnalysisAgent()
        self._explainer = explainer or Tier0TemplateExplainer()
        self._llm = llm_gateway or LLMGateway(runtime_llm_enabled=False)
        self._generator = strategy_generator or HybridStrategyGenerator(technical_agent=self._ta)
        self._evaluator = strategy_evaluator or DeterministicStrategyEvaluator()
        self.signals = signal_registry or SignalRegistry()
        self.approvals = approval_queue or PendingApprovalQueue()
        self._automation_mode: Literal["semi_auto", "auto"] = automation_mode
        self._notify = notify_dashboard

    @property
    def automation_mode(self) -> Literal["semi_auto", "auto"]:
        return self._automation_mode

    @property
    def ml_agent(self) -> MLAdvisoryAgent:
        return self._ml

    @property
    def llm_gateway(self) -> LLMGateway:
        return self._llm

    @property
    def explainer(self) -> Tier0TemplateExplainer:
        return self._explainer

    @property
    def strategy_generator(self) -> HybridStrategyGenerator:
        return self._generator

    @property
    def strategy_evaluator(self) -> DeterministicStrategyEvaluator:
        return self._evaluator

    def register(self) -> None:
        self._bus.subscribe("analysis.technical.completed", self.handle_technical_snapshot)

    async def _emit_dashboard(self, event_type: str, payload: dict[str, Any]) -> None:
        if self._notify is not None:
            await self._notify(event_type, payload)

    async def handle_technical_snapshot(self, event: EventEnvelope[Any]) -> None:
        snapshot = event.payload
        if not isinstance(snapshot, TechnicalSnapshotDTO):
            return
        inst = self._store.get_instrument(snapshot.symbol)
        if inst is None:
            return
        ticks = {t.symbol: t for t in self._store.list_prices()}
        tick = ticks.get(snapshot.symbol)
        if tick is None:
            return

        now = tick.ts_utc.astimezone(UTC)
        bars = self._store.get_candles(snapshot.symbol, snapshot.timeframe, limit=300)
        atr_px = _latest_atr_decimal([(b.high, b.low, b.close) for b in bars if b.is_complete])

        ta_view = self._ta.assess(snapshot)
        ml_pred = self._ml.assess(snapshot.symbol, snapshot.timeframe, bars, now_utc=now)
        fa = self._fa.assess(
            snapshot.symbol, as_of_utc=now, correlation_id=event.correlation_id
        )
        decision = self._generator.evaluate_decision(
            snapshot=snapshot, ml_prediction=ml_pred, fundamental=fa
        )
        summary = StateSummaryBuilder.build(
            technical=snapshot, ml_prediction=ml_pred, fundamental=fa, as_of_utc=now
        )
        explanation = self._explainer.explain(
            correlation_id=event.correlation_id,
            action=decision.action,
            confidence=decision.confidence,
            summary=summary,
            notes=list(decision.reasons),
            now_utc=now,
        )

        proposal = self._generator.generate(
            snapshot=snapshot,
            tick=tick,
            instrument=inst,
            correlation_id=event.correlation_id,
            atr_price=atr_px,
            ml_prediction=ml_pred,
            fundamental=fa,
            now_utc=now,
        )
        if proposal is None:
            signal = HybridSignalDTO(
                correlation_id=event.correlation_id,
                symbol=snapshot.symbol,
                timeframe=snapshot.timeframe,
                action="HOLD",
                technical_bias=ta_view.bias,
                ml_prediction=ml_pred,
                fundamental_bias=fa,
                confidence=decision.confidence,
                explanation=explanation,
                created_at_utc=now,
            )
            self.signals.record(signal)
            await self._emit_dashboard("strategy.signal.updated", signal.model_dump(mode="json"))
            return

        if self._repo is not None:
            self._repo.record_proposal(proposal)
        evaluation = self._evaluator.evaluate(
            proposal=proposal,
            snapshot=snapshot,
            tick=tick,
            instrument=inst,
            now_utc=now,
        )
        if self._repo is not None:
            self._repo.record_evaluation(evaluation)
        if evaluation.verdict != "PASS":
            signal = HybridSignalDTO(
                correlation_id=event.correlation_id,
                symbol=snapshot.symbol,
                timeframe=snapshot.timeframe,
                action=decision.action,
                technical_bias=ta_view.bias,
                ml_prediction=ml_pred,
                fundamental_bias=fa,
                confidence=decision.confidence,
                explanation=explanation,
                proposal=proposal,
                evaluation=evaluation,
                risk_verdict="REJECTED",
                rejection_codes=list(evaluation.fail_codes),
                created_at_utc=now,
            )
            self.signals.record(signal)
            await self._emit_dashboard("strategy.signal.updated", signal.model_dump(mode="json"))
            return

        if self._automation_mode == "semi_auto":
            signal = HybridSignalDTO(
                correlation_id=event.correlation_id,
                symbol=snapshot.symbol,
                timeframe=snapshot.timeframe,
                action=decision.action,
                technical_bias=ta_view.bias,
                ml_prediction=ml_pred,
                fundamental_bias=fa,
                confidence=decision.confidence,
                explanation=explanation,
                proposal=proposal,
                evaluation=evaluation,
                risk_verdict="PENDING_HITL",
                created_at_utc=now,
            )
            self.signals.record(signal)
            approval_dto = self.approvals.enqueue(
                proposal=proposal, evaluation=evaluation, signal=signal
            )
            await self._emit_dashboard(
                "safety.approval.pending", approval_dto.model_dump(mode="json")
            )
            await self._emit_dashboard("strategy.signal.updated", signal.model_dump(mode="json"))
            return

        await self._execute_through_risk(
            proposal_signal=HybridSignalDTO(
                correlation_id=event.correlation_id,
                symbol=snapshot.symbol,
                timeframe=snapshot.timeframe,
                action=decision.action,
                technical_bias=ta_view.bias,
                ml_prediction=ml_pred,
                fundamental_bias=fa,
                confidence=decision.confidence,
                explanation=explanation,
                proposal=proposal,
                evaluation=evaluation,
                created_at_utc=now,
            ),
            now_utc=now,
        )

    async def resolve_hitl_decision(
        self,
        *,
        proposal_id: UUID,
        decision: Literal["APPROVE", "REJECT"],
        actor_id: str,
        reason: str | None = None,
        now_utc: datetime | None = None,
    ) -> HitlDecisionResponseDTO:
        """Re-run Risk Engine on live state to mint a fresh 5s Ed25519 token on APPROVE."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        entry = self.approvals.pop(proposal_id)
        if entry is None:
            return HitlDecisionResponseDTO(
                proposal_id=str(proposal_id),
                outcome="PROPOSAL_EXPIRED",
                order_id=None,
                rejection_codes=["PROPOSAL_NOT_FOUND_OR_EXPIRED"],
            )
        if entry.proposal.expires_at_utc.astimezone(UTC) < now:
            return HitlDecisionResponseDTO(
                proposal_id=str(proposal_id),
                outcome="PROPOSAL_EXPIRED",
                order_id=None,
                rejection_codes=["PROPOSAL_EXPIRED"],
            )
        if decision == "REJECT":
            rejected = entry.signal.model_copy(
                update={
                    "risk_verdict": "REJECTED",
                    "rejection_codes": ["REJECTED_BY_OPERATOR"],
                }
            )
            self.signals.update(rejected)
            await self._emit_dashboard("strategy.signal.updated", rejected.model_dump(mode="json"))
            return HitlDecisionResponseDTO(
                proposal_id=str(proposal_id),
                outcome="REJECTED_BY_OPERATOR",
                order_id=None,
                rejection_codes=[],
            )
        if self._ks.effective_state != KillSwitchState.ARMED:
            return HitlDecisionResponseDTO(
                proposal_id=str(proposal_id),
                outcome="KILL_SWITCH_ACTIVE",
                order_id=None,
                rejection_codes=["KILL_SWITCH_ACTIVE"],
            )

        risk_decision, order_id = await self._execute_through_risk(
            proposal_signal=entry.signal, now_utc=now
        )
        if risk_decision == "APPROVED":
            return HitlDecisionResponseDTO(
                proposal_id=str(proposal_id),
                outcome="RISK_APPROVED_ORDER_CREATED",
                order_id=order_id,
                rejection_codes=[],
            )
        updated = self.signals.get(entry.signal.correlation_id)
        codes = updated.rejection_codes if updated is not None else ["RISK_REJECTED"]
        return HitlDecisionResponseDTO(
            proposal_id=str(proposal_id),
            outcome="RISK_REJECTED",
            order_id=None,
            rejection_codes=codes,
        )

    async def _execute_through_risk(
        self,
        *,
        proposal_signal: HybridSignalDTO,
        now_utc: datetime,
    ) -> tuple[str, str | None]:
        proposal = proposal_signal.proposal
        evaluation = proposal_signal.evaluation
        if proposal is None or evaluation is None:
            return "REJECTED", None

        inst = self._store.get_instrument(proposal.symbol)
        tick = next((t for t in self._store.list_prices() if t.symbol == proposal.symbol), None)
        if inst is None or tick is None:
            updated = proposal_signal.model_copy(
                update={"risk_verdict": "REJECTED", "rejection_codes": ["STALE_MARKET_DATA"]}
            )
            self.signals.update(updated)
            return "REJECTED", None

        sess = self._sessions.evaluate(now_utc)
        rollover_active = (
            sess.active_blackout is not None and sess.active_blackout.kind == "ROLLOVER"
        )
        session_blocked = sess.active_blackout is not None and sess.active_blackout.kind in {
            "SESSION",
            "FRIDAY_CUTOFF",
        }
        median_spread = self._store.median_spread_pips(proposal.symbol)
        news_active = (
            self._calendar is not None
            and self._calendar.is_blackout_active_any(
                {inst.base_ccy, inst.quote_ccy}, now_utc
            )
            is not None
        )
        portfolio = self._pm.snapshot(now_utc=now_utc)

        risk_decision, token = self._risk.evaluate(
            proposal=proposal,
            evaluation=evaluation,
            instrument=inst,
            tick=tick,
            portfolio=portfolio,
            now_utc=now_utc,
            news_blackout_active=news_active,
            rollover_blackout_active=rollover_active,
            session_blocked=session_blocked,
            rolling_median_spread_pips=median_spread,
            open_positions=self._pm.list_open_positions(),
        )
        if self._repo is not None:
            self._repo.record_risk_decision(risk_decision)
        await self._emit_dashboard(
            "risk.verdict.issued", risk_decision.model_dump(mode="json")
        )

        if risk_decision.verdict != "APPROVED" or token is None:
            updated = proposal_signal.model_copy(
                update={
                    "risk_verdict": "REJECTED",
                    "rejection_codes": list(risk_decision.rejection_codes),
                }
            )
            self.signals.update(updated)
            await self._emit_dashboard("strategy.signal.updated", updated.model_dump(mode="json"))
            return "REJECTED", None

        order, _fill, _pos = self._om.submit_approved(
            decision=risk_decision, token=token, instrument=inst, now_utc=now_utc
        )
        updated = proposal_signal.model_copy(update={"risk_verdict": "APPROVED"})
        self.signals.update(updated)
        await self._emit_dashboard("execution.order.updated", order.model_dump(mode="json"))
        await self._emit_dashboard(
            "portfolio.snapshot.updated",
            self._pm.snapshot(now_utc=now_utc).model_dump(mode="json"),
        )
        await self._emit_dashboard("strategy.signal.updated", updated.model_dump(mode="json"))
        return "APPROVED", str(order.order_id)
