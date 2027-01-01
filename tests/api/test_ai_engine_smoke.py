"""End-to-end AI Engine + FastAPI control plane + audit chain regression smoke test."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.market_data.replay_feed import HistoricalReplayFeed


@pytest.mark.integration
@pytest.mark.asyncio
async def test_ai_engine_full_stack_smoke_and_audit_chain(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            automation_mode="auto",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            operator_username="op",
            operator_password_hash=SecretStr(create_dev_demo_user_hash("op-pass-123")),
        )
    )
    client = TestClient(app)

    # Re-arm Kill Switch as authenticated operator
    login = client.post("/api/v1/auth/login", json={"username": "op", "password": "op-pass-123"})
    assert login.status_code == 200
    csrf = login.json()["csrf_token"]
    client.post(
        "/api/v1/auth/reauth", headers={"X-CSRF-Token": csrf}, json={"password": "op-pass-123"}
    )
    rearm = client.post(
        "/api/v1/safety/kill-switch/rearm",
        headers={"X-CSRF-Token": csrf},
        json={
            "note": "Smoke test re-arm for end-to-end AI engine verification.",
            "phrase": REQUIRED_REARM_PHRASE,
            "preflight_evaluated_at": datetime.now(UTC).isoformat(),
        },
    )
    assert rearm.status_code == 200

    # Replay 215 completed trending bars
    start = datetime(2026, 10, 5, 13, 0, tzinfo=UTC)
    bars = [
        CandleEvent(
            symbol="EURUSD",
            timeframe=Timeframe.M15,
            open_time_utc=start + timedelta(minutes=15 * i),
            open=Decimal("1.08000") + Decimal(i) * Decimal("0.00020") - Decimal("0.00005"),
            high=Decimal("1.08000") + Decimal(i) * Decimal("0.00020") + Decimal("0.00025"),
            low=Decimal("1.08000") + Decimal(i) * Decimal("0.00020") - Decimal("0.00015"),
            close=Decimal("1.08000") + Decimal(i) * Decimal("0.00020") + Decimal("0.00015"),
            tick_volume=100,
            is_complete=True,
        )
        for i in range(215)
    ]
    replay = HistoricalReplayFeed(
        market_store=app.state.market_store, event_bus=app.state.event_bus
    )
    await replay.replay_bars(bars, warmup_bars=210)

    # Verify intelligence, LLM telemetry, and audit chain integrity
    status_res = client.get("/api/v1/intelligence/status")
    assert status_res.status_code == 200
    assert status_res.json()["signals_count"] >= 1
    assert status_res.json()["runtime_llm_enabled"] is False

    signals = client.get("/api/v1/signals").json()["items"]
    assert len(signals) >= 1
    assert client.get("/api/v1/telemetry/llm/summary").json()["total_cost_usd"] == "0.00"

    chain_ok, _ = app.state.audit_log.verify_chain()
    assert chain_ok is True
    assert client.get("/api/v1/system/health").json()["live_trading_enabled"] is False
