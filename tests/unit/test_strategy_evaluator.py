"""Unit and adversarial tests for DeterministicStrategyEvaluator fail-closed invariants."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.domain.analysis import SupportResistanceZone, TechnicalSnapshotDTO
from app.domain.enums import Side, Timeframe
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.strategy import TradeProposal
from app.strategies.evaluator import DeterministicStrategyEvaluator


def _fixture() -> tuple[TechnicalSnapshotDTO, TickEvent, InstrumentDTO, TradeProposal, datetime]:
    now = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)
    snap = TechnicalSnapshotDTO(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        status="ok",
        bars_available=250,
        bars_required=200,
        analyzer_version="phase2-v1",
        candle_open_time_utc=now,
        trend="bullish",
        trend_strength="strong",
        volatility_class="normal",
        market_condition="strong_bullish",
    )
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.08500"),
        ask=Decimal("1.08510"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    inst = InstrumentDTO(
        symbol="EURUSD",
        display_symbol="EUR/USD",
        broker_symbol="EURUSD",
        base_ccy="EUR",
        quote_ccy="USD",
        pip_size=Decimal("0.0001"),
        price_digits=5,
        contract_size=Decimal("100000"),
        min_lot=Decimal("0.01"),
        max_lot=Decimal("10.00"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.0"),
    )
    prop = TradeProposal(
        idempotency_key="EURUSD:M15:test:BUY",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08510"),
        proposed_sl=Decimal("1.08310"),
        proposed_tp=Decimal("1.08910"),
        confidence=Decimal("0.75"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    return snap, tick, inst, prop, now


@pytest.mark.unit
def test_evaluator_passes_valid_proposal_and_blocks_bad_regimes() -> None:
    snap, tick, inst, prop, now = _fixture()
    ev = DeterministicStrategyEvaluator()

    ok = ev.evaluate(proposal=prop, snapshot=snap, tick=tick, instrument=inst, now_utc=now)
    assert ok.verdict == "PASS"
    assert ok.evaluator_id != prop.strategy_id

    # Self-approval block
    self_prop = prop.model_copy(update={"strategy_id": ev.evaluator_id})
    bad_self = ev.evaluate(
        proposal=self_prop, snapshot=snap, tick=tick, instrument=inst, now_utc=now
    )
    assert bad_self.verdict == "FAIL"
    assert "SELF_APPROVAL_BLOCKED" in bad_self.fail_codes

    # Unavailable volatility (Gap G6)
    bad_vol_snap = snap.model_copy(update={"volatility_class": "unavailable"})
    bad_vol = ev.evaluate(
        proposal=prop, snapshot=bad_vol_snap, tick=tick, instrument=inst, now_utc=now
    )
    assert bad_vol.verdict == "FAIL"
    assert "VOLATILITY_UNAVAILABLE_OR_EXTREME" in bad_vol.fail_codes

    # Opposing strong resistance zone too close
    sr_snap = snap.model_copy(
        update={
            "sr_zones": [
                SupportResistanceZone(
                    zone_low=Decimal("1.08530"),
                    zone_high=Decimal("1.08550"),
                    zone_type="resistance",
                    touches=4,
                    strength=0.9,
                    timeframe=Timeframe.M15,
                )
            ]
        }
    )
    bad_sr = ev.evaluate(proposal=prop, snapshot=sr_snap, tick=tick, instrument=inst, now_utc=now)
    assert bad_sr.verdict == "FAIL"
    assert "OPPOSING_SR_TOO_CLOSE" in bad_sr.fail_codes
