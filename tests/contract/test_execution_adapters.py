"""Shared ExecutionAdapter contract tests for PaperSimulatorAdapter and MT5DemoAdapter."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.crypto import generate_ed25519_keypair, sign_payload
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, OrderStatus, Side
from app.domain.execution import OrderRequest
from app.domain.risk import RiskApprovalToken
from app.execution.mt5_adapter import MT5DemoAdapter
from app.execution.paper_sim import PaperSimulatorAdapter
from app.risk.kill_switch import KillSwitchController
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


def _make_signed(
    mode: ExecutionMode,
    account_login: str,
    priv,  # type: ignore[no-untyped-def]
    now: datetime,
    *,
    expired: bool = False,
) -> tuple[OrderRequest, RiskApprovalToken]:
    tid = uuid4()
    did = uuid4()
    pid = uuid4()
    eid = uuid4()
    cid = uuid4()
    expires = now + (timedelta(seconds=-10) if expired else timedelta(seconds=5))
    canonical = {
        "token_id": str(tid),
        "decision_id": str(did),
        "proposal_id": str(pid),
        "evaluation_id": str(eid),
        "idempotency_key": f"idem-{tid}",
        "correlation_id": str(cid),
        "execution_mode": mode.value,
        "account_login": account_login,
        "symbol": "EURUSD",
        "side": Side.BUY.value,
        "approved_volume_lots": "0.10",
        "entry_ref_price": "1.08510",
        "stop_loss": "1.08310",
        "take_profit": "1.08910",
        "max_slippage_pips": "1.0",
        "policy_version": "v1",
        "issued_at_utc": now.isoformat(),
        "expires_at_utc": expires.isoformat(),
    }
    sig = sign_payload(priv, canonical)
    req = OrderRequest(
        client_order_id=f"AIFX-{did.hex[:10]}",
        risk_decision_id=did,
        correlation_id=cid,
        execution_mode=mode,
        symbol="EURUSD",
        side=Side.BUY,
        volume_lots=Decimal("0.10"),
        entry_ref_price=Decimal("1.08510"),
        stop_loss=Decimal("1.08310"),
        take_profit=Decimal("1.08910"),
        max_slippage_pips=Decimal("1.0"),
        approval_token_id=tid,
    )
    tok = RiskApprovalToken(
        token_id=tid,
        decision_id=did,
        proposal_id=pid,
        evaluation_id=eid,
        idempotency_key=f"idem-{tid}",
        correlation_id=cid,
        execution_mode=mode,
        account_login=account_login,
        symbol="EURUSD",
        side=Side.BUY,
        approved_volume_lots=Decimal("0.10"),
        entry_ref_price=Decimal("1.08510"),
        stop_loss=Decimal("1.08310"),
        take_profit=Decimal("1.08910"),
        max_slippage_pips=Decimal("1.0"),
        policy_version="v1",
        issued_at_utc=now,
        expires_at_utc=expires,
        signature_b64=sig,
        key_id="k1",
    )
    return req, tok


@pytest.mark.contract
def test_paper_and_mt5_adapters_enforce_signature_expiry_and_replay(tmp_path: Path) -> None:
    priv, pub = generate_ed25519_keypair()
    now = datetime.now(UTC)

    # PaperSimulatorAdapter checks
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    paper = PaperSimulatorAdapter(public_key=pub, kill_switch=ks)
    req, tok = _make_signed(ExecutionMode.PAPER_SIM, "PAPER_SIM", priv, now)
    tampered = tok.model_copy(update={"signature_b64": "AAAA"})
    bad_ord, bad_fill = paper.submit_order(request=req, token=tampered, now_utc=now)
    assert bad_ord.status == OrderStatus.GATEWAY_REJECTED and bad_fill is None

    exp_req, exp_tok = _make_signed(ExecutionMode.PAPER_SIM, "PAPER_SIM", priv, now, expired=True)
    exp_ord, _ = paper.submit_order(request=exp_req, token=exp_tok, now_utc=now)
    assert exp_ord.status == OrderStatus.EXPIRED

    ok_ord, ok_fill = paper.submit_order(request=req, token=tok, now_utc=now)
    assert ok_ord.status == OrderStatus.FILLED and ok_fill is not None
    rep_ord, _ = paper.submit_order(request=req, token=tok, now_utc=now)
    assert rep_ord.status == OrderStatus.GATEWAY_REJECTED

    # MT5DemoAdapter via TestClient loopback
    gw_cfg = MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        execution_enabled=True,
        kill_switch_sentinel_path=tmp_path / "LOCK",
    )
    gw = MT5DemoGateway(settings=gw_cfg, client=FakeMT5Client(), verify_public_key=pub)
    gw.startup()
    gw_app = create_gateway_app(gw, execution_enabled=True, ipc_auth_token="ipc-secret")
    with TestClient(gw_app) as http_client:
        adapter = MT5DemoAdapter(
            gateway_url="http://127.0.0.1:8787",
            ipc_auth_token="ipc-secret",
            http_client=http_client,
        )
        m_req, m_tok = _make_signed(ExecutionMode.DEMO_MT5, "12345678", priv, now)
        m_tampered = m_tok.model_copy(update={"signature_b64": "AAAA"})
        mb_ord, _ = adapter.submit_order(request=m_req, token=m_tampered, now_utc=now)
        assert mb_ord.status == OrderStatus.GATEWAY_REJECTED

        mo_ord, mo_fill = adapter.submit_order(request=m_req, token=m_tok, now_utc=now)
        assert mo_ord.status == OrderStatus.FILLED and mo_fill is not None
        mr_ord, _ = adapter.submit_order(request=m_req, token=m_tok, now_utc=now)
        assert mr_ord.status == OrderStatus.GATEWAY_REJECTED

    # Suppress unused import warning on httpx
    assert httpx.__name__ == "httpx"
