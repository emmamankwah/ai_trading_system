"""Contract test verifying MT5DemoAdapter maps timeouts strictly to UNKNOWN_RECONCILING."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest

from app.domain.enums import ExecutionMode, OrderStatus, Side
from app.domain.execution import OrderRequest
from app.domain.risk import RiskApprovalToken
from app.execution.mt5_adapter import MT5DemoAdapter


@pytest.mark.contract
def test_mt5_adapter_timeout_returns_unknown_reconciling_without_retry() -> None:
    calls = 0

    def _timeout_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("Simulated mid-send timeout")

    client = httpx.Client(transport=httpx.MockTransport(_timeout_handler))
    adapter = MT5DemoAdapter(ipc_auth_token="secret", http_client=client)
    now = datetime.now(UTC)
    tid = uuid4()
    did = uuid4()
    cid = uuid4()
    req = OrderRequest(
        client_order_id="AIFX-TMO",
        risk_decision_id=did,
        correlation_id=cid,
        execution_mode=ExecutionMode.DEMO_MT5,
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
        proposal_id=uuid4(),
        evaluation_id=uuid4(),
        idempotency_key="tmo-1",
        correlation_id=cid,
        execution_mode=ExecutionMode.DEMO_MT5,
        account_login="12345678",
        symbol="EURUSD",
        side=Side.BUY,
        approved_volume_lots=Decimal("0.10"),
        entry_ref_price=Decimal("1.08510"),
        stop_loss=Decimal("1.08310"),
        take_profit=Decimal("1.08910"),
        max_slippage_pips=Decimal("1.0"),
        policy_version="v1",
        issued_at_utc=now,
        expires_at_utc=now + timedelta(seconds=5),
        signature_b64="AAAA",
        key_id="k1",
    )
    order, fill = adapter.submit_order(request=req, token=tok, now_utc=now)
    assert order.status == OrderStatus.UNKNOWN_RECONCILING
    assert fill is None
    assert calls == 1  # ZERO blind retry!
