"""Independent DeterministicStrategyEvaluator with no-self-approval and fail-closed gates."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from app.domain.analysis import TechnicalSnapshotDTO
from app.domain.enums import Side
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.strategy import StrategyEvaluation, TradeProposal

_UNTRADABLE_VOLATILITY = frozenset({"unavailable", "extreme", "unstable"})


class DeterministicStrategyEvaluator:
    """Independent verifier (`evaluator_id != proposal.strategy_id`) before Risk Engine."""

    evaluator_id: str = "eval_regime_rr_v1"

    def __init__(
        self,
        *,
        min_net_rr: Decimal = Decimal("1.5"),
        min_sr_clearance_pips: Decimal = Decimal("5.0"),
        commission_pips: Decimal = Decimal("0.7"),
    ) -> None:
        self._min_net_rr = min_net_rr
        self._min_sr_clearance_pips = min_sr_clearance_pips
        self._commission_pips = commission_pips

    def evaluate(
        self,
        *,
        proposal: TradeProposal,
        snapshot: TechnicalSnapshotDTO,
        tick: TickEvent,
        instrument: InstrumentDTO,
        now_utc: datetime | None = None,
    ) -> StrategyEvaluation:
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        fail_codes: list[str] = []

        # 1. Explicit no-self-approval guard
        if self.evaluator_id == proposal.strategy_id:
            fail_codes.append("SELF_APPROVAL_BLOCKED")

        # 2. Proposal expiry
        if proposal.expires_at_utc.astimezone(UTC) < now:
            fail_codes.append("PROPOSAL_EXPIRED")

        # 3. Fail-closed on insufficient data or unavailable/extreme volatility (Gap G6)
        regime_ok = True
        if snapshot.status != "ok":
            fail_codes.append("INSUFFICIENT_DATA")
            regime_ok = False
        vol_cls = (snapshot.volatility_class or "unavailable").lower()
        if vol_cls in _UNTRADABLE_VOLATILITY:
            fail_codes.append("VOLATILITY_UNAVAILABLE_OR_EXTREME")
            regime_ok = False

        # 4. Trend alignment check
        trend = (snapshot.trend or "").lower()
        if proposal.side == Side.BUY and "bear" in trend:
            fail_codes.append("REGIME_TREND_CONFLICT")
            regime_ok = False
        elif proposal.side == Side.SELL and "bull" in trend:
            fail_codes.append("REGIME_TREND_CONFLICT")
            regime_ok = False

        # 5. Geometry and spread+commission adjusted net R:R
        entry_exec = tick.ask if proposal.side == Side.BUY else tick.bid
        if proposal.side == Side.BUY:
            geom_ok = proposal.proposed_sl < entry_exec < proposal.proposed_tp
        else:
            geom_ok = proposal.proposed_tp < entry_exec < proposal.proposed_sl

        net_rr = Decimal("0")
        if not geom_ok:
            fail_codes.append("INVALID_SL_TP_GEOMETRY")
        else:
            risk_pips = abs(entry_exec - proposal.proposed_sl) / instrument.pip_size
            reward_pips = abs(proposal.proposed_tp - entry_exec) / instrument.pip_size
            cost_pips = tick.spread_pips + self._commission_pips
            denom = risk_pips + cost_pips
            if denom > 0:
                net_rr = ((reward_pips - cost_pips) / denom).quantize(Decimal("0.0001"))
            if net_rr < self._min_net_rr:
                fail_codes.append("INSUFFICIENT_NET_RR")

        # 6. Opposing strong S/R clearance check
        clearance = self._min_sr_clearance_pips * instrument.pip_size
        for zone in snapshot.sr_zones:
            if zone.strength < 0.7:
                continue
            if (
                proposal.side == Side.BUY
                and zone.zone_type == "resistance"
                and entry_exec <= zone.zone_low <= entry_exec + clearance
            ):
                fail_codes.append("OPPOSING_SR_TOO_CLOSE")
                break
            if (
                proposal.side == Side.SELL
                and zone.zone_type == "support"
                and entry_exec - clearance <= zone.zone_high <= entry_exec
            ):
                fail_codes.append("OPPOSING_SR_TOO_CLOSE")
                break

        verdict: Literal["PASS", "FAIL"] = "PASS" if not fail_codes else "FAIL"
        return StrategyEvaluation(
            proposal_id=proposal.proposal_id,
            evaluator_id=self.evaluator_id,
            verdict=verdict,
            regime_compatible=regime_ok,
            expected_net_rr=net_rr,
            fail_codes=fail_codes,
            evaluated_at_utc=now,
        )
