"""API tests for /api/v1/trades/reports, /latest, and /{correlation_id}."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


@pytest.mark.unit
def test_trade_reports_api_serves_latest_and_404_missing(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)

    latest = client.get("/api/v1/trades/reports/latest")
    assert latest.status_code == 200
    body = latest.json()
    assert body["data_class"] == "DEMO_DATA"
    assert body["risk_audit"]["risk_budget_usd"] == "50.00"

    listed = client.get("/api/v1/trades/reports")
    assert listed.status_code == 200
    assert len(listed.json()["items"]) >= 1

    detail = client.get(f"/api/v1/trades/reports/{body['correlation_id']}")
    assert detail.status_code == 200

    assert client.get(f"/api/v1/trades/reports/{uuid4()}").status_code == 404
