"""API tests for Phase 2 read-only market, session, analysis, and calendar endpoints."""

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
def test_market_pairs_returns_canonical_phase1_universe(tmp_path: Path) -> None:
    c = _client(tmp_path)
    res = c.get("/api/v1/market/pairs")
    assert res.status_code == 200
    symbols = [p["symbol"] for p in res.json()]
    assert symbols == ["EURUSD", "GBPUSD", "USDJPY"]


@pytest.mark.unit
def test_market_prices_candles_and_analysis_empty_states(tmp_path: Path) -> None:
    c = _client(tmp_path)
    assert c.get("/api/v1/market/prices").json() == []
    assert c.get("/api/v1/market/candles?symbol=EURUSD&timeframe=M15").json() == []
    assert c.get("/api/v1/calendar/events").json() == []

    # Invalid symbol format rejected
    assert c.get("/api/v1/market/candles?symbol=EUR/USD").status_code == 422

    # Insufficient data state reported cleanly
    analysis = c.get("/api/v1/market/analysis/EURUSD?timeframe=M15").json()
    assert analysis["status"] == "insufficient_data"
    assert analysis["bars_available"] == 0
    assert analysis["bars_required"] == 200

    # Session state returns valid DST-safe response
    sess = c.get("/api/v1/market/session")
    assert sess.status_code == 200
    assert sess.json()["stale_regime"] in {"ACTIVE_5S", "OFFPEAK_15S"}
