"""Security tests verifying close-only endpoint and absence of POST /api/v1/orders."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings
from app.domain.enums import ExecutionMode, Side
from app.domain.market import TickEvent
from app.domain.portfolio import PositionDTO


@pytest.mark.security
def test_close_only_endpoint_rbac_and_no_order_creation_route(tmp_path: Path) -> None:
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
    client = TestClient(app)

    # Zero POST /api/v1/orders or PUT /api/v1/risk/policy
    assert client.post("/api/v1/orders", json={}).status_code == 404
    assert client.put("/api/v1/risk/policy", json={}).status_code in {404, 405}

    now = datetime.now(UTC)
    pos = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.10"),
        remaining_lot=Decimal("0.10"),
        entry_price=Decimal("1.08500"),
        current_sl=Decimal("1.08300"),
        current_tp=Decimal("1.08900"),
    )
    app.state.portfolio_manager.open_position(pos)
    app.state.market_store.record_tick(
        TickEvent(
            symbol="EURUSD",
            bid=Decimal("1.08600"),
            ask=Decimal("1.08610"),
            spread_pips=Decimal("1.0"),
            ts_utc=now,
        )
    )

    vw = client.post("/api/v1/auth/login", json={"username": "vw", "password": "vw-pass-123"})
    assert (
        client.post(
            f"/api/v1/trades/open/{pos.position_id}/close",
            headers={"X-CSRF-Token": vw.json()["csrf_token"]},
        ).status_code
        == 403
    )

    op = client.post("/api/v1/auth/login", json={"username": "op", "password": "op-pass-123"})
    res = client.post(
        f"/api/v1/trades/open/{pos.position_id}/close",
        headers={"X-CSRF-Token": op.json()["csrf_token"]},
    )
    assert res.status_code == 200
    assert res.json()["trade"]["close_reason"] == "manual_close"
    assert len(client.get("/api/v1/trades/open").json()) == 0
    assert len(client.get("/api/v1/trades/orders").json()["items"]) == 1
