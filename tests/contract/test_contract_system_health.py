"""Contract test: /api/v1/system/health payload schema and live_trading_enabled lock."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.app import create_app


def test_system_health_endpoint_contract() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/v1/system/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["live_trading_enabled"] is False
    assert data["execution_mode"] in ("paper_sim", "demo_mt5")
    assert data["runtime_llm_enabled"] is False
    assert "reconciliation" in data
    assert "leds" in data
    assert "components" in data
