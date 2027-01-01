"""Unit tests for OrderManager rejecting non-APPROVED decisions and mode mismatches."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from app.core.crypto import generate_ed25519_keypair
from app.db.audit import InMemoryAuditLog
from app.domain.enums import ExecutionMode, KillSwitchState, Side
from app.domain.portfolio import RiskDecisionDTO
from app.domain.risk import RiskApprovalToken
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager
from app.risk.kill_switch import KillSwitchController


@pytest.mark.security
def test_order_manager_refuses_rejected_decision_and_wrong_mode(tmp_path: Path) -> None:
    _priv, pub = generate_ed25519_keypair()
    ks = KillSwitchController(
        sentinel_path=tmp_path / "LOCK",
        audit_log=InMemoryAuditLog(),
        initial_state=KillSwitchState.ARMED,
    )
    om = OrderManager(
        adapter=PaperSimulatorAdapter(public_key=pub, kill_switch=ks),
        portfolio_manager=PortfolioManager(),
    )
    inst = MarketDataStore().get_instrument("EURUSD")
    assert inst is not None
    now = datetime.now(UTC)
    tok = RiskApprovalToken(
        token_id=uuid4(),
        decision_id=uuid4(),
        proposal_id=uuid4(),
        evaluation_id=uuid4(),
        idempotency_key="x",
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.DEMO_MT5,
        account_login="1",
        symbol="EURUSD",
        side=Side.BUY,
        approved_volume_lots=Decimal("0.1"),
        entry_ref_price=Decimal("1.085"),
        stop_loss=Decimal("1.083"),
        take_profit=Decimal("1.089"),
        max_slippage_pips=Decimal("1"),
        policy_version="v1",
        issued_at_utc=now,
        expires_at_utc=now + timedelta(seconds=5),
        signature_b64="AAAA",
        key_id="k",
    )
    rej = RiskDecisionDTO(
        proposal_id=uuid4(),
        evaluation_id=uuid4(),
        correlation_id=uuid4(),
        symbol="EURUSD",
        side=Side.BUY,
        verdict="REJECTED",
        policy_version_id="v1",
    )
    with pytest.raises(ValueError, match="non-APPROVED"):
        om.submit_approved(decision=rej, token=tok, instrument=inst)

    appr = rej.model_copy(update={"verdict": "APPROVED", "approved_lot_size": Decimal("0.1")})
    with pytest.raises(ValueError, match="Execution mode mismatch"):
        om.submit_approved(decision=appr, token=tok, instrument=inst)
