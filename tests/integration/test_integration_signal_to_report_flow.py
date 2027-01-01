"""Integration test: trade report listing, latest lookup, and detail fetch by UUID."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


def test_trade_reports_list_latest_and_detail_endpoints(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)
    latest = client.get("/api/v1/trades/reports/latest")
    assert latest.status_code == 200
    rep = latest.json()
    assert rep["risk_audit"]["risk_budget_usd"] == "50.00"

    listed = client.get("/api/v1/trades/reports")
    assert listed.status_code == 200
    assert any(r["report_id"] == rep["report_id"] for r in listed.json()["items"])

    detail = client.get(f"/api/v1/trades/reports/{rep['correlation_id']}")
    assert detail.status_code == 200
    assert detail.json()["net_pnl_usd"] == rep["net_pnl_usd"]
