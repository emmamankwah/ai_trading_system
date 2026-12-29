"""API tests for Phase 3 read-only portfolio, risk, trades, and analytics routes."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


def _client(tmp_path: Path) -> TestClient:
    cfg = ApiControlSettings(
        app_env="local_dev",
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    return TestClient(create_app(settings=cfg))


@pytest.mark.unit
def test_phase3_read_only_routes_return_real_empty_state(tmp_path: Path) -> None:
    c = _client(tmp_path)

    port = c.get("/api/v1/portfolio")
    assert port.status_code == 200
    assert port.json()["balance"] == "10000.00"
    assert port.json()["open_positions_count"] == 0

    policy = c.get("/api/v1/risk/policy")
    assert policy.status_code == 200
    assert policy.json()["daily_dd_limit_pct"] == "2.0"

    assert c.get("/api/v1/risk/verdicts").json()["items"] == []
    assert c.get("/api/v1/trades/open").json() == []
    assert c.get("/api/v1/trades/orders").json()["items"] == []
    assert c.get("/api/v1/trades/history").json()["items"] == []

    perf = c.get("/api/v1/analytics/performance").json()
    assert perf["trades_count"] == 0
    assert perf["profit_factor"] is None
