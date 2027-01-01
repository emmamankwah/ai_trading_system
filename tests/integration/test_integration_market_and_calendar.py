"""Integration test: market pairs, session state, and calendar endpoints."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


def test_market_pairs_session_and_calendar_endpoints(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)
    pairs = client.get("/api/v1/market/pairs")
    assert pairs.status_code == 200
    symbols = {p["symbol"] for p in pairs.json()}
    assert "EURUSD" in symbols

    session = client.get("/api/v1/market/session")
    assert session.status_code == 200
    assert session.json()["stale_regime"] in {"ACTIVE_5S", "OFFPEAK_15S"}

    cal = client.get("/api/v1/calendar/events")
    assert cal.status_code == 200
    assert isinstance(cal.json(), list)
