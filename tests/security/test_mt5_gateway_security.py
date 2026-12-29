"""Security & contract tests for isolated Phase 4 MT5 Demo Gateway (Trust Zone 4)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, OrderStatus, Side, Timeframe
from app.domain.execution import OrderRequest
from app.domain.market import InstrumentDTO, TickEvent
from app.domain.portfolio import PortfolioSnapshotDTO
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.domain.strategy import StrategyEvaluation, TradeProposal
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import RiskPolicy
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.demo_guard import (
    ACCOUNT_MARGIN_MODE_NETTING,
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
    ACCOUNT_TRADE_MODE_CONTEST,
    ACCOUNT_TRADE_MODE_DEMO,
    ACCOUNT_TRADE_MODE_REAL,
    AccountSnapshot,
    DemoGuardError,
    mask_login,
)
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.server import MT5DemoGateway


def _settings(tmp_path: Path) -> MT5GatewaySettings:
    return MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        expected_margin_mode="HEDGING",
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )


def _signed_demo_order(
    tmp_path: Path, now: datetime
) -> tuple[DeterministicRiskEngine, OrderRequest, object]:
    audit = InMemoryAuditLog()
    ks = KillSwitchController(sentinel_path=tmp_path / "KS.LOCK", audit_log=audit)
    ks.rearm(
        actor_id="op",
        note="Verified clean test startup for MT5 demo gateway.",
        phrase=REQUIRED_REARM_PHRASE,
    )
    eng = DeterministicRiskEngine(
        policy=RiskPolicy(),
        kill_switch=ks,
        execution_mode=ExecutionMode.DEMO_MT5,
        account_login="12345678",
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
        max_lot=Decimal("10"),
        lot_step=Decimal("0.01"),
        max_spread_pips=Decimal("2.0"),
    )
    tick = TickEvent(
        symbol="EURUSD",
        bid=Decimal("1.1000"),
        ask=Decimal("1.1001"),
        spread_pips=Decimal("1.0"),
        ts_utc=now,
    )
    port = PortfolioSnapshotDTO(
        execution_mode=ExecutionMode.DEMO_MT5,
        balance=Decimal("10000"),
        equity=Decimal("10000"),
        margin_used=Decimal("0"),
        free_margin=Decimal("10000"),
        floating_pnl=Decimal("0"),
        daily_pnl=Decimal("0"),
        daily_start_equity=Decimal("10000"),
        peak_equity=Decimal("10000"),
        daily_dd_pct=Decimal("0"),
        weekly_dd_pct=Decimal("0"),
        max_dd_pct=Decimal("0"),
        open_positions_count=0,
    )
    prop = TradeProposal(
        idempotency_key="mt5-order-1",
        strategy_id="strat_a",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.1001"),
        proposed_sl=Decimal("1.0981"),
        proposed_tp=Decimal("1.1041"),
        confidence=Decimal("0.8"),
        expires_at_utc=now + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_b",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    dec, tok = eng.evaluate(
        proposal=prop, evaluation=ev, instrument=inst, tick=tick, portfolio=port, now_utc=now
    )
    assert dec.verdict == "APPROVED" and tok is not None
    req = OrderRequest(
        client_order_id="cid-mt5-1",
        risk_decision_id=dec.decision_id,
        correlation_id=prop.correlation_id,
        execution_mode=ExecutionMode.DEMO_MT5,
        symbol="EURUSD",
        side=Side.BUY,
        volume_lots=tok.approved_volume_lots,
        entry_ref_price=tok.entry_ref_price,
        stop_loss=tok.stop_loss,
        take_profit=tok.take_profit,
        max_slippage_pips=tok.max_slippage_pips,
        approval_token_id=tok.token_id,
    )
    return eng, req, tok


@pytest.mark.security
def test_gateway_settings_reject_live_server_and_non_loopback() -> None:
    with pytest.raises(ValidationError):
        MT5GatewaySettings(allowed_demo_servers=["MyBroker-Live"])
    with pytest.raises(ValidationError):
        MT5GatewaySettings(allowed_demo_servers=["MyBroker-Real01"])
    with pytest.raises(ValidationError):
        MT5GatewaySettings(bind_host="0.0.0.0")  # noqa: S104
    assert mask_login(12345678) == "****5678"
    assert mask_login(42) == "****"


@pytest.mark.security
@pytest.mark.parametrize(
    "bad_mode,bad_margin",
    [
        (ACCOUNT_TRADE_MODE_REAL, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING),
        (ACCOUNT_TRADE_MODE_CONTEST, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING),
        (ACCOUNT_TRADE_MODE_DEMO, ACCOUNT_MARGIN_MODE_NETTING),
    ],
)
def test_gateway_blocks_non_demo_and_margin_mode_mismatch(
    tmp_path: Path, bad_mode: int, bad_margin: int
) -> None:
    now = datetime(2026, 7, 15, 14, 0, tzinfo=UTC)
    eng, _req, _tok = _signed_demo_order(tmp_path, now)
    client = FakeMT5Client(
        account=AccountSnapshot(
            login=12345678,
            server="DemoBroker-Demo01",
            trade_mode=bad_mode,
            margin_mode=bad_margin,
            currency="USD",
            connected=True,
            trade_allowed=True,
        )
    )
    gw = MT5DemoGateway(
        settings=_settings(tmp_path),
        client=client,
        verify_public_key=eng.public_key,
    )
    with pytest.raises(DemoGuardError):
        gw.startup()
    assert client.shutdown_called is True


@pytest.mark.security
def test_gateway_executes_valid_demo_order_blocks_replay_and_sentinel(tmp_path: Path) -> None:
    now = datetime(2026, 7, 15, 14, 0, tzinfo=UTC)
    eng, req, tok = _signed_demo_order(tmp_path, now)
    client = FakeMT5Client()
    cfg = _settings(tmp_path)
    gw = MT5DemoGateway(settings=cfg, client=client, verify_public_key=eng.public_key)

    report = gw.startup()
    assert report.passed is True
    assert report.account_login_masked == "****5678"

    # Valid execution fills
    order, fill = gw.execute_order(request=req, token=tok, now_utc=now)  # type: ignore[arg-type]
    assert order.status == OrderStatus.FILLED
    assert fill is not None
    assert gw.reconcile(known_tickets={order.order_id and client.positions[0].ticket}).matched

    # Replay blocked
    replay_order, replay_fill = gw.execute_order(
        request=req.model_copy(update={"order_id": uuid4(), "client_order_id": "cid-replay"}),
        token=tok,  # type: ignore[arg-type]
        now_utc=now,
    )
    assert replay_order.status == OrderStatus.GATEWAY_REJECTED
    assert replay_fill is None

    # Reconciliation flags unmapped broker position
    assert gw.reconcile(known_tickets=set()).matched is False

    # OS sentinel blocks execution
    cfg.kill_switch_sentinel_path.write_text("LOCKED\n", encoding="utf-8")
    blocked_order, _ = gw.execute_order(
        request=req.model_copy(update={"order_id": uuid4(), "client_order_id": "cid-sent"}),
        token=tok,  # type: ignore[arg-type]
        now_utc=now,
    )
    assert blocked_order.status == OrderStatus.GATEWAY_REJECTED
    gw.shutdown()


@pytest.mark.security
def test_gateway_turns_mid_send_timeout_into_unknown_reconciling(tmp_path: Path) -> None:
    now = datetime(2026, 7, 15, 14, 0, tzinfo=UTC)
    eng, req, tok = _signed_demo_order(tmp_path, now)
    client = FakeMT5Client(simulate_timeout=True)
    gw = MT5DemoGateway(
        settings=_settings(tmp_path), client=client, verify_public_key=eng.public_key
    )
    gw.startup()
    order, fill = gw.execute_order(request=req, token=tok, now_utc=now)  # type: ignore[arg-type]
    assert order.status == OrderStatus.UNKNOWN_RECONCILING
    assert fill is None
    gw.shutdown()
