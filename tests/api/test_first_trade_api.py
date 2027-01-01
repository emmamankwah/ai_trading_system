"""API test verifying FastAPI autoloads first $50 trade on startup."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


@pytest.mark.integration
def test_fastapi_serves_autoloaded_first_trade_report(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)
    res = client.get("/api/v1/trades/reports/latest")
    assert res.status_code == 200
    data = res.json()
    assert data["symbol"] == "EURUSD"
    assert data["side"] == "BUY"
    assert data["audit_chain_verified"] is True
