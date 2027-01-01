"""API test verifying /api/v1/trades/reports/latest returns 404 when store is empty."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings
from app.execution.report_store import TradeReportStore


@pytest.mark.unit
def test_trade_reports_latest_returns_404_when_empty(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    app.state.trade_report_store = TradeReportStore()
    client = TestClient(app)
    assert client.get("/api/v1/trades/reports/latest").status_code == 404
    assert client.get("/api/v1/trades/reports").json()["items"] == []
