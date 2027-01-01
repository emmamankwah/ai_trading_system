"""Independent pure-Python Decimal DeterministicRiskEngine (Gates 0–9, Ed25519 token)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.core.crypto import generate_ed25519_keypair, sign_payload
from app.domain.enums import ExecutionMode, KillSwitchState, Side
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.portfolio import PortfolioSnapshotDTO, PositionDTO, RiskDecisionDTO, RuleCheckDTO
from app.domain.risk import RiskApprovalToken
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy
from app.risk.sizing import compute_pip_value_per_std_lot, compute_position_size_lots


class DeterministicRiskEngine:
    """Zero-LLM, fail-closed risk validation pipeline issuing 5s Ed25519 approval tokens."""

    def __init__(
        self,
        *,
        policy: RiskPolicy,
        kill_switch: KillSwitchController,
        execution_mode: ExecutionMode = ExecutionMode.PAPER_SIM,
        signing_key: Ed25519PrivateKey | None = None,
        key_id: str = "demo-key-v1",
        account_login: str = "PAPER_SIM",
    ) -> None:
        self._policy = policy
        self._ks = kill_switch
        self._mode = execution_mode
        if signing_key is None:
            priv, pub = generate_ed25519_keypair()
            self._private_key = priv
            self.public_key = pub
        else:
            self._private_key = signing_key
            self.public_key = signing_key.public_key()
        self._key_id = key_id
        self._account_login = account_login
        self._seen_keys: set[str] = set()
        self._decisions: list[RiskDecisionDTO] = []
        self._approved_timestamps: list[datetime] = []
        self._sl_hits: dict[str, datetime] = {}

    def record_sl_hit(self, symbol: str, ts_utc: datetime | None = None) -> None:
        """Record a stop-loss exit timestamp to enforce post-SL symbol cooldown (Gate 8)."""
        self._sl_hits[symbol] = (ts_utc or datetime.now(UTC)).astimezone(UTC)

    @property
    def policy(self) -> RiskPolicy:
        return self._policy

    def list_decisions(self, limit: int = 50) -> list[RiskDecisionDTO]:
        return list(reversed(self._decisions))[:limit]

    def evaluate(
        self,
        *,
        proposal: TradeProposal,
        evaluation: StrategyEvaluation,
        instrument: InstrumentDTO,
        tick: TickEvent,
        portfolio: PortfolioSnapshotDTO,
        now_utc: datetime | None = None,
        news_blackout_active: bool = False,
        rollover_blackout_active: bool = False,
        session_blocked: bool = False,
        rolling_median_spread_pips: Decimal | None = None,
        open_positions: list[PositionDTO] | None = None,
        margin_per_lot: Decimal = Decimal("1000.00"),
    ) -> tuple[RiskDecisionDTO, RiskApprovalToken | None]:
        """Run Gates 0–9 deterministically. Never raises on business rejection."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        checks: list[RuleCheckDTO] = []
        rejections: list[str] = []

        def fail(gate: int, rule: str, code: str, observed: str, limit: str) -> None:
            checks.append(
                RuleCheckDTO(
                    gate=gate, rule=rule, passed=False, observed=observed, limit=limit, code=code
                )
            )
            rejections.append(code)

        def ok(gate: int, rule: str, observed: str, limit: str) -> None:
            checks.append(
                RuleCheckDTO(gate=gate, rule=rule, passed=True, observed=observed, limit=limit)
            )

        # Gate 0: Global safety & Kill Switch
        ks_state = self._ks.effective_state
        if ks_state != KillSwitchState.ARMED:
            fail(0, "Kill Switch", "KILL_SWITCH_ACTIVE", ks_state.value, "ARMED")
        else:
            ok(0, "Kill Switch", ks_state.value, "ARMED")

        # Gate 1: Proposal & Evaluation integrity (no self-approval, no replay)
        if proposal.expires_at_utc.astimezone(UTC) < now:
            fail(1, "Proposal Expiry", "PROPOSAL_EXPIRED", str(proposal.expires_at_utc), str(now))
        elif evaluation.verdict != "PASS":
            fail(1, "Evaluation Verdict", "EVALUATION_FAILED", evaluation.verdict, "PASS")
        elif evaluation.evaluator_id == proposal.strategy_id:
            fail(
                1,
                "No Self-Approval",
                "SELF_APPROVAL_BLOCKED",
                evaluation.evaluator_id,
                f"!= {proposal.strategy_id}",
            )
        elif proposal.idempotency_key in self._seen_keys:
            fail(1, "Idempotency", "DUPLICATE_PROPOSAL", proposal.idempotency_key, "unique")
        else:
            ok(1, "Proposal & Eval Integrity", evaluation.verdict, "PASS & independent")

        # Gate 2: Freshness & price sanity
        age_sec = (now - tick.ts_utc.astimezone(UTC)).total_seconds()
        if tick.bid <= 0 or tick.ask < tick.bid:
            fail(2, "Price Sanity", "INVALID_PRICE", f"{tick.bid}/{tick.ask}", "bid>0, ask>=bid")
        elif tick.is_stale or age_sec > (tick.stale_threshold_ms / 1000.0):
            fail(
                2,
                "Tick Freshness",
                "STALE_MARKET_DATA",
                f"{age_sec:.1f}s",
                f"<={tick.stale_threshold_ms / 1000.0:.1f}s",
            )
        else:
            ok(2, "Data Freshness", f"{age_sec:.1f}s", f"<={tick.stale_threshold_ms / 1000.0:.1f}s")

        # Gate 3: Spread & blackouts
        median_limit = (
            rolling_median_spread_pips * Decimal("2.5")
            if rolling_median_spread_pips is not None and rolling_median_spread_pips > 0
            else None
        )
        median_cap_hit = median_limit is not None and tick.spread_pips > median_limit
        if tick.spread_pips > instrument.max_spread_pips:
            fail(
                3,
                "Spread Cap",
                "SPREAD_TOO_WIDE",
                str(tick.spread_pips),
                str(instrument.max_spread_pips),
            )
        elif median_cap_hit:
            fail(
                3,
                "Rolling Median Spread Spike",
                "SPREAD_TOO_WIDE",
                str(tick.spread_pips),
                f"<={median_limit}",
            )
        elif session_blocked:
            fail(3, "Session Guard", "SESSION_BLOCKED", "closed", "tradable")
        elif rollover_blackout_active:
            fail(3, "Rollover Guard", "ROLLOVER_BLACKOUT", "active", "inactive")
        elif news_blackout_active:
            fail(3, "News Blackout", "NEWS_BLACKOUT", "active", "inactive")
        else:
            ok(3, "Spread & Blackouts", str(tick.spread_pips), str(instrument.max_spread_pips))

        # Gate 4: Mandatory SL/TP geometry & Net R:R
        entry_exec = tick.ask if proposal.side == Side.BUY else tick.bid
        sl = proposal.proposed_sl
        tp = proposal.proposed_tp
        geom_ok = (sl < entry_exec < tp) if proposal.side == Side.BUY else (tp < entry_exec < sl)
        sl_pips = abs(entry_exec - sl) / instrument.pip_size
        tp_pips = abs(tp - entry_exec) / instrument.pip_size
        if not geom_ok:
            fail(
                4, "SL/TP Direction", "INVALID_SL_TP_DIRECTION", f"sl={sl},tp={tp}", str(entry_exec)
            )
        elif sl_pips < self._policy.min_sl_pips:
            fail(4, "Min SL", "SL_TOO_TIGHT", f"{sl_pips:.1f}p", f">={self._policy.min_sl_pips}p")
        elif sl_pips > self._policy.max_sl_pips:
            fail(4, "Max SL", "SL_TOO_WIDE", f"{sl_pips:.1f}p", f"<={self._policy.max_sl_pips}p")
        else:
            rr = tp_pips / sl_pips if sl_pips > 0 else Decimal("0")
            if rr < self._policy.min_net_rr:
                fail(4, "Min R:R", "INSUFFICIENT_RR", f"{rr:.2f}", f">={self._policy.min_net_rr}")
            else:
                ok(4, "SL/TP & R:R", f"{rr:.2f}R / {sl_pips:.1f}p", f">={self._policy.min_net_rr}R")

        # Gate 5: Drawdown circuit breakers
        if portfolio.daily_dd_pct >= self._policy.daily_dd_limit_pct:
            fail(
                5,
                "Daily DD",
                "DAILY_DD_BREACHED",
                f"{portfolio.daily_dd_pct}%",
                f"<{self._policy.daily_dd_limit_pct}%",
            )
            self._ks.trip(
                target_state=KillSwitchState.HALT_NEW_ENTRIES,
                actor_id="risk_engine",
                trigger_source="daily_dd_breaker",
                reason=f"Daily DD {portfolio.daily_dd_pct}% >= {self._policy.daily_dd_limit_pct}%",
            )
        elif portfolio.weekly_dd_pct >= self._policy.weekly_dd_limit_pct:
            fail(
                5,
                "Weekly DD",
                "WEEKLY_DD_BREACHED",
                f"{portfolio.weekly_dd_pct}%",
                f"<{self._policy.weekly_dd_limit_pct}%",
            )
            self._ks.trip(
                target_state=KillSwitchState.HALT_NEW_ENTRIES,
                actor_id="risk_engine",
                trigger_source="weekly_dd_breaker",
                reason=(
                    f"Weekly DD {portfolio.weekly_dd_pct}% >= "
                    f"{self._policy.weekly_dd_limit_pct}%"
                ),
            )
        elif portfolio.max_dd_pct >= self._policy.max_dd_limit_pct:
            fail(
                5,
                "Max DD",
                "MAX_DD_BREACHED",
                f"{portfolio.max_dd_pct}%",
                f"<{self._policy.max_dd_limit_pct}%",
            )
            self._ks.trip(
                target_state=KillSwitchState.LOCKED_OUT,
                actor_id="risk_engine",
                trigger_source="max_dd_breaker",
                reason=f"Max DD {portfolio.max_dd_pct}% >= {self._policy.max_dd_limit_pct}%",
            )
        else:
            ok(
                5,
                "Drawdown Breakers",
                f"{portfolio.daily_dd_pct}%",
                f"<{self._policy.daily_dd_limit_pct}%",
            )

        # Gate 6: Exact Decimal position sizing
        approved_lots: Decimal | None = None
        if not rejections:
            pip_val = compute_pip_value_per_std_lot(
                symbol=instrument.symbol,
                pip_size=instrument.pip_size,
                contract_size=instrument.contract_size,
                entry_price=entry_exec,
            )
            lots = compute_position_size_lots(
                equity=portfolio.equity,
                risk_pct=self._policy.risk_per_trade_pct,
                sl_pips=sl_pips,
                pip_value_per_std_lot=pip_val,
                lot_step=instrument.lot_step,
                min_lot=instrument.min_lot,
                max_lot=instrument.max_lot,
            )
            if lots < instrument.min_lot:
                fail(
                    6, "Position Sizing", "LOT_BELOW_MINIMUM", str(lots), f">={instrument.min_lot}"
                )
            else:
                projected_margin = portfolio.margin_used + (lots * margin_per_lot)
                projected_level = (
                    (portfolio.equity / projected_margin) * Decimal("100")
                    if projected_margin > 0
                    else Decimal("99999")
                )
                if projected_level < self._policy.margin_level_floor_pct:
                    fail(
                        6,
                        "Margin Level Floor",
                        "INSUFFICIENT_MARGIN",
                        f"{projected_level:.1f}%",
                        f">={self._policy.margin_level_floor_pct}%",
                    )
                else:
                    approved_lots = lots
                    risk_pct_frac = self._policy.risk_per_trade_pct / Decimal("100")
                    risk_budget = (portfolio.equity * risk_pct_frac).quantize(Decimal("0.01"))
                    checks.append(
                        RuleCheckDTO(
                            gate=6,
                            rule="Position Sizing",
                            passed=True,
                            observed=str(lots),
                            limit=f">={instrument.min_lot}",
                            math=f"budget=${risk_budget} @ {self._policy.risk_per_trade_pct}%",
                        )
                    )

        # Gate 7: Position count, per-pair, single-currency, total risk, and leverage caps
        active_positions = open_positions or []
        pair_count = sum(1 for p in active_positions if p.symbol == proposal.symbol)
        base_ccy = proposal.symbol[:3]
        quote_ccy = proposal.symbol[3:6]
        ccy_risk_pct = Decimal("0")
        total_risk_pct = Decimal("0")
        notional_usd = Decimal("0")
        for p in active_positions:
            p_sl_dist = abs(p.entry_price - p.current_sl)
            p_pip = Decimal("0.01") if p.symbol.endswith("JPY") else Decimal("0.0001")
            p_sl_pips = p_sl_dist / p_pip if p_pip > 0 else Decimal("0")
            p_pip_val = compute_pip_value_per_std_lot(
                symbol=p.symbol,
                pip_size=p_pip,
                contract_size=instrument.contract_size,
                entry_price=p.entry_price,
            )
            p_risk = (p_sl_pips * p_pip_val * p.remaining_lot)
            p_risk_pct = (
                (p_risk / portfolio.equity) * Decimal("100")
                if portfolio.equity > 0
                else Decimal("100")
            )
            total_risk_pct += p_risk_pct
            if base_ccy in {p.symbol[:3], p.symbol[3:6]} or quote_ccy in {
                p.symbol[:3],
                p.symbol[3:6],
            }:
                ccy_risk_pct += p_risk_pct
            notional_usd += p.remaining_lot * instrument.contract_size

        cand_risk_pct = self._policy.risk_per_trade_pct
        cand_notional = (approved_lots or Decimal("0")) * instrument.contract_size
        eff_leverage = (
            (notional_usd + cand_notional) / portfolio.equity
            if portfolio.equity > 0
            else Decimal("999")
        )
        if portfolio.open_positions_count >= self._policy.max_open_positions:
            fail(
                7,
                "Max Open Positions",
                "MAX_POSITIONS_REACHED",
                str(portfolio.open_positions_count),
                f"<{self._policy.max_open_positions}",
            )
        elif pair_count >= 1:
            fail(7, "Per-Pair Limit", "PAIR_EXPOSURE_EXCEEDED", str(pair_count), "<1")
        elif (ccy_risk_pct + cand_risk_pct) > self._policy.max_currency_exposure_pct:
            fail(
                7,
                "Single-Currency Exposure",
                "CURRENCY_EXPOSURE_EXCEEDED",
                f"{ccy_risk_pct + cand_risk_pct:.2f}%",
                f"<={self._policy.max_currency_exposure_pct}%",
            )
        elif (total_risk_pct + cand_risk_pct) > self._policy.max_total_open_risk_pct:
            fail(
                7,
                "Total Open Risk",
                "TOTAL_RISK_EXCEEDED",
                f"{total_risk_pct + cand_risk_pct:.2f}%",
                f"<={self._policy.max_total_open_risk_pct}%",
            )
        elif eff_leverage > self._policy.max_effective_leverage:
            fail(
                7,
                "Effective Leverage",
                "LEVERAGE_CAP_EXCEEDED",
                f"{eff_leverage:.2f}x",
                f"<={self._policy.max_effective_leverage}x",
            )
        else:
            ok(
                7,
                "Open Positions & Exposure",
                str(portfolio.open_positions_count),
                f"<{self._policy.max_open_positions}",
            )

        # Gate 8: Sliding-window rate limits (min/hr/day) and post-SL symbol cooldown
        one_min_ago = now - timedelta(minutes=1)
        one_hr_ago = now - timedelta(hours=1)
        one_day_ago = now - timedelta(days=1)
        self._approved_timestamps = [t for t in self._approved_timestamps if t >= one_day_ago]
        in_min = sum(1 for t in self._approved_timestamps if t >= one_min_ago)
        in_hr = sum(1 for t in self._approved_timestamps if t >= one_hr_ago)
        in_day = len(self._approved_timestamps)
        last_sl = self._sl_hits.get(proposal.symbol)
        cooldown_active = (
            last_sl is not None
            and (now - last_sl) < timedelta(minutes=self._policy.post_sl_symbol_cooldown_minutes)
        )
        if cooldown_active:
            fail(
                8,
                "Post-SL Cooldown",
                "SYMBOL_COOLDOWN_ACTIVE",
                "active",
                f">={self._policy.post_sl_symbol_cooldown_minutes}m",
            )
        elif in_min >= self._policy.max_orders_per_min:
            fail(
                8,
                "Rate Limit (1m)",
                "RATE_LIMIT_EXCEEDED",
                f"{in_min}/min",
                f"<{self._policy.max_orders_per_min}/min",
            )
        elif in_hr >= self._policy.max_orders_per_hour:
            fail(
                8,
                "Rate Limit (1h)",
                "RATE_LIMIT_EXCEEDED",
                f"{in_hr}/hr",
                f"<{self._policy.max_orders_per_hour}/hr",
            )
        elif in_day >= self._policy.max_orders_per_day:
            fail(
                8,
                "Rate Limit (24h)",
                "RATE_LIMIT_EXCEEDED",
                f"{in_day}/day",
                f"<{self._policy.max_orders_per_day}/day",
            )
        else:
            ok(8, "Rate Limits & Cooldown", f"{in_min}/m {in_hr}/h {in_day}/d", "within limits")

        if rejections or approved_lots is None:
            decision = RiskDecisionDTO(
                proposal_id=proposal.proposal_id,
                evaluation_id=evaluation.evaluation_id,
                correlation_id=proposal.correlation_id,
                symbol=proposal.symbol,
                side=proposal.side,
                verdict="REJECTED",
                primary_code=rejections[0] if rejections else "UNKNOWN",
                rejection_codes=rejections,
                rule_checks=checks,
                policy_version_id=self._policy.policy_version_id,
                decided_at_utc=now,
            )
            self._decisions.append(decision)
            return decision, None

        # Gate 9: Record idempotency key & mint 5s Ed25519 RiskApprovalToken
        self._seen_keys.add(proposal.idempotency_key)
        self._approved_timestamps.append(now)
        decision = RiskDecisionDTO(
            proposal_id=proposal.proposal_id,
            evaluation_id=evaluation.evaluation_id,
            correlation_id=proposal.correlation_id,
            symbol=proposal.symbol,
            side=proposal.side,
            verdict="APPROVED",
            approved_lot_size=approved_lots,
            approved_sl=sl,
            approved_tp=tp,
            rule_checks=checks,
            policy_version_id=self._policy.policy_version_id,
            decided_at_utc=now,
        )
        token_id = uuid4()
        expires = now + timedelta(seconds=5)
        canonical_payload = {
            "token_id": str(token_id),
            "decision_id": str(decision.decision_id),
            "proposal_id": str(proposal.proposal_id),
            "evaluation_id": str(evaluation.evaluation_id),
            "idempotency_key": proposal.idempotency_key,
            "correlation_id": str(proposal.correlation_id),
            "execution_mode": self._mode.value,
            "account_login": self._account_login,
            "symbol": proposal.symbol,
            "side": proposal.side.value,
            "approved_volume_lots": str(approved_lots),
            "entry_ref_price": str(entry_exec),
            "stop_loss": str(sl),
            "take_profit": str(tp),
            "max_slippage_pips": "1.0",
            "policy_version": self._policy.policy_version_id,
            "issued_at_utc": now.isoformat(),
            "expires_at_utc": expires.isoformat(),
        }
        sig = sign_payload(self._private_key, canonical_payload)
        token = RiskApprovalToken(
            token_id=token_id,
            decision_id=decision.decision_id,
            proposal_id=proposal.proposal_id,
            evaluation_id=evaluation.evaluation_id,
            idempotency_key=proposal.idempotency_key,
            correlation_id=proposal.correlation_id,
            execution_mode=self._mode,
            account_login=self._account_login,
            symbol=proposal.symbol,
            side=proposal.side,
            approved_volume_lots=approved_lots,
            entry_ref_price=entry_exec,
            stop_loss=sl,
            take_profit=tp,
            max_slippage_pips=Decimal("1.0"),
            policy_version=self._policy.policy_version_id,
            issued_at_utc=now,
            expires_at_utc=expires,
            signature_b64=sig,
            key_id=self._key_id,
        )
        self._decisions.append(decision)
        return decision, token
