"""API test verifying /api/v1/system/health includes reconciliation status."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


@pytest.mark.unit
def test_system_health_reflects_live_reconciliation_outcome(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)
    assert client.get("/api/v1/system/health").json()["reconciliation"]["status"] == "NEVER"

    app.state.reconciliation_service.reconcile(broker_tickets=set(), local_tickets=set())
    assert client.get("/api/v1/system/health").json()["reconciliation"]["status"] == "OK"

    app.state.reconciliation_service.reconcile(broker_tickets={"99"}, local_tickets=set())
    assert client.get("/api/v1/system/health").json()["reconciliation"]["status"] == "MISMATCH"
