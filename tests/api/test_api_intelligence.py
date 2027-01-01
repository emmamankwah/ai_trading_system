"""API tests for /api/v1/signals, /api/v1/intelligence/status, and /api/v1/telemetry/llm/*."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings
from app.domain.enums import Timeframe
from app.domain.strategy import HybridSignalDTO


@pytest.mark.unit
def test_intelligence_signals_and_llm_telemetry_routes(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)

    status_res = client.get("/api/v1/intelligence/status")
    assert status_res.status_code == 200
    assert status_res.json()["runtime_llm_enabled"] is False
    assert status_res.json()["evaluator_id"] == "eval_regime_rr_v1"

    budget_res = client.get("/api/v1/telemetry/llm/budget-status")
    assert budget_res.status_code == 200
    assert budget_res.json()["daily_cap_usd"] == "0.00"

    usage_res = client.get("/api/v1/telemetry/llm/summary")
    assert usage_res.status_code == 200
    assert usage_res.json()["total_cost_usd"] == "0.00"

    sig = HybridSignalDTO(
        correlation_id=uuid4(),
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        action="BUY",
        technical_bias="BULLISH",
        confidence=Decimal("0.72"),
    )
    app.state.ai_coordinator.signals.record(sig)

    list_res = client.get("/api/v1/signals?symbol=EURUSD")
    assert list_res.status_code == 200
    assert len(list_res.json()["items"]) == 1

    detail_res = client.get(f"/api/v1/signals/{sig.correlation_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["symbol"] == "EURUSD"

    assert client.get(f"/api/v1/signals/{uuid4()}").status_code == 404
