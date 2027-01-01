"""RBAC, CSRF, and fresh-token re-evaluation tests for HITL approval routes."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings
from app.domain.enums import Side, Timeframe
from app.domain.market import TickEvent
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.domain.strategy import HybridSignalDTO, StrategyEvaluation, TradeProposal


def _setup(tmp_path: Path) -> tuple[TestClient, TradeProposal]:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("op-pass-123")),
            viewer_username="vw",
            viewer_password_hash=SecretStr(create_dev_demo_user_hash("vw-pass-123")),
        )
    )
    now = datetime.now(UTC)
    app.state.market_store.record_tick(
        TickEvent(
            symbol="EURUSD",
            bid=Decimal("1.08500"),
            ask=Decimal("1.08510"),
            spread_pips=Decimal("1.0"),
            ts_utc=now,
        )
    )
    prop = TradeProposal(
        idempotency_key="hitl-api-1",
        strategy_id="strat_hybrid_v1",
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        side=Side.BUY,
        entry_price_ref=Decimal("1.08510"),
        proposed_sl=Decimal("1.08310"),
        proposed_tp=Decimal("1.08910"),
        confidence=Decimal("0.78"),
        created_at_utc=now,
        expires_at_utc=now + timedelta(seconds=60),
    )
    ev = StrategyEvaluation(
        proposal_id=prop.proposal_id,
        evaluator_id="eval_regime_rr_v1",
        verdict="PASS",
        regime_compatible=True,
        expected_net_rr=Decimal("2.0"),
    )
    sig = HybridSignalDTO(
        correlation_id=prop.correlation_id,
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        action="BUY",
        technical_bias="BULLISH",
        confidence=Decimal("0.78"),
        proposal=prop,
        evaluation=ev,
        risk_verdict="PENDING_HITL",
    )
    app.state.ai_coordinator.signals.record(sig)
    app.state.ai_coordinator.approvals.enqueue(proposal=prop, evaluation=ev, signal=sig)
    return TestClient(app), prop


@pytest.mark.security
def test_hitl_approval_requires_operator_and_reruns_risk_engine(tmp_path: Path) -> None:
    client, prop = _setup(tmp_path)

    # Viewer forbidden from deciding approvals
    vw = client.post("/api/v1/auth/login", json={"username": "vw", "password": "vw-pass-123"})
    vw_csrf = vw.json()["csrf_token"]
    assert (
        client.post(
            f"/api/v1/safety/approvals/{prop.proposal_id}/decision",
            headers={"X-CSRF-Token": vw_csrf},
            json={"decision": "APPROVE"},
        ).status_code
        == 403
    )

    # Pending list visible
    assert len(client.get("/api/v1/safety/approvals").json()) == 1

    # Operator re-arms kill switch first
    op = client.post("/api/v1/auth/login", json={"username": "op", "password": "op-pass-123"})
    op_csrf = op.json()["csrf_token"]
    client.post(
        "/api/v1/auth/reauth", headers={"X-CSRF-Token": op_csrf}, json={"password": "op-pass-123"}
    )
    rearm = client.post(
        "/api/v1/safety/kill-switch/rearm",
        headers={"X-CSRF-Token": op_csrf},
        json={
            "note": "Re-arming for HITL fresh Ed25519 token test.",
            "phrase": REQUIRED_REARM_PHRASE,
            "preflight_evaluated_at": datetime.now(UTC).isoformat(),
        },
    )
    assert rearm.status_code == 200

    res = client.post(
        f"/api/v1/safety/approvals/{prop.proposal_id}/decision",
        headers={"X-CSRF-Token": op_csrf},
        json={"decision": "APPROVE", "reason": "Confirmed setup"},
    )
    assert res.status_code == 200
    assert res.json()["outcome"] == "RISK_APPROVED_ORDER_CREATED"
    assert res.json()["order_id"] is not None
    assert len(client.get("/api/v1/trades/open").json()) == 1
