"""Tests for dynamic live /api/v1/system/health LEDs and 6-point DemoGuard checks."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings
from app.domain.enums import KillSwitchState
from app.domain.market import TickEvent
from app.domain.risk import REQUIRED_REARM_PHRASE
from app.market_data.calendar_feed import CalendarFeedWorker
from app.market_data.mt5_feed import MT5MarketFeedWorker
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


class _NoopBroadcaster:
    async def broadcast(self, channel: str, event_type: str, payload: dict[str, Any]) -> None:
        del channel, event_type, payload


def _make_app(tmp_path: Path, **cfg_kwargs: Any) -> Any:
    cfg = ApiControlSettings(
        app_env="local_dev",
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        **cfg_kwargs,
    )
    return create_app(settings=cfg)


@pytest.mark.unit
def test_gateway_health_exposes_6_point_checks_and_margin_mode() -> None:
    settings = MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
    )
    gw = MT5DemoGateway(
        settings=settings,
        client=FakeMT5Client(),
        verify_public_key=Ed25519PrivateKey.generate().public_key(),
    )
    gw.startup()
    tc = TestClient(create_gateway_app(gw))
    res = tc.get("/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["margin_mode"] == "HEDGING"
    assert body["account_login_masked"] == "****5678"
    assert isinstance(body["checks"], list)
    assert len(body["checks"]) == 6
    assert all(item["passed"] is True for item in body["checks"])
    gw.shutdown()


@pytest.mark.unit
def test_system_health_default_disabled_keeps_mt5_and_feed_unknown(tmp_path: Path) -> None:
    app = _make_app(tmp_path)
    tc = TestClient(app)
    res = tc.get("/api/v1/system/health")
    assert res.status_code == 200
    body = res.json()
    assert body["live_trading_enabled"] is False
    assert body["demo_verified"] is False
    assert body["leds"]["mt5"] == "UNKNOWN"
    assert body["leds"]["feed"] == "UNKNOWN"
    assert body["leds"]["db"] == "HEALTHY"
    assert body["leds"]["risk"] == "DEGRADED"  # initial LOCKED_OUT


@pytest.mark.asyncio
async def test_system_health_lights_up_live_mt5_feed_and_calendar(tmp_path: Path) -> None:
    app = _make_app(tmp_path)
    now = datetime.now(UTC)

    gw_checks = [
        {"check": "trade_mode_demo", "passed": True},
        {"check": "server_allowlist", "passed": True},
        {"check": "login_allowlist", "passed": True},
        {"check": "margin_mode", "passed": True},
        {"check": "terminal_connected", "passed": True},
        {"check": "symbol_specs_match", "passed": True},
    ]

    def gw_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/health":
            return httpx.Response(
                200,
                json={
                    "status": "ok",
                    "mode": "DEMO_MT5",
                    "account_login_masked": "****5678",
                    "margin_mode": "HEDGING",
                    "checks": gw_checks,
                    "failure_reasons": [],
                },
            )
        return httpx.Response(404)

    def cal_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                {
                    "title": "FOMC Rate Decision",
                    "country": "USD",
                    "date": (now + timedelta(hours=2)).isoformat(),
                    "impact": "High",
                    "forecast": "4.50%",
                    "previous": "4.50%",
                }
            ],
        )

    feed_worker = MT5MarketFeedWorker(
        gateway_url="http://127.0.0.1:8787",
        market_store=app.state.market_store,
        ws_hub=_NoopBroadcaster(),
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(gw_handler)) as gw_client:
        assert await feed_worker.poll_gateway_health(gw_client) is True

    cal_worker = CalendarFeedWorker(
        feed_url="https://example.com/calendar.json",
        calendar_guard=app.state.calendar_guard,
        ws_hub=_NoopBroadcaster(),
        allowed_currencies={"USD", "EUR"},
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(cal_handler)) as cal_client:
        assert await cal_worker.refresh_once(cal_client) == 1

    app.state.market_feed_worker = feed_worker
    app.state.calendar_feed_worker = cal_worker
    app.state.market_store.record_tick(
        TickEvent(
            symbol="EURUSD",
            bid=Decimal("1.06265"),
            ask=Decimal("1.06268"),
            spread_pips=Decimal("0.3"),
            ts_utc=now,
        )
    )

    tc = TestClient(app)
    body = tc.get("/api/v1/system/health").json()
    assert body["demo_verified"] is True
    assert body["account_login_masked"] == "****5678"
    assert body["margin_mode"] == "HEDGING"
    assert len(body["demo_verification"]) == 6
    assert body["leds"]["mt5"] == "HEALTHY"
    assert body["leds"]["feed"] == "HEALTHY"
    cal_comp = next(c for c in body["components"] if c["id"] == "calendar_feed")
    assert cal_comp["level"] == "HEALTHY"
    assert "1 event(s) loaded" in cal_comp["detail"]


@pytest.mark.unit
def test_system_health_down_on_gateway_error_and_risk_led_states(tmp_path: Path) -> None:
    app = _make_app(tmp_path)
    feed_worker = MT5MarketFeedWorker(
        gateway_url="http://127.0.0.1:8787",
        market_store=app.state.market_store,
        ws_hub=_NoopBroadcaster(),
    )
    feed_worker._last_error = "Connection refused"
    app.state.market_feed_worker = feed_worker

    tc = TestClient(app)
    body = tc.get("/api/v1/system/health").json()
    assert body["leds"]["mt5"] == "DOWN"
    assert body["demo_verified"] is False
    assert body["leds"]["feed"] == "DOWN"

    # Rearm -> ARMED -> risk LED HEALTHY
    app.state.kill_switch.rearm(
        actor_id="op",
        note="All preflight checks clear for automated test.",
        phrase=REQUIRED_REARM_PHRASE,
    )
    assert tc.get("/api/v1/system/health").json()["leds"]["risk"] == "HEALTHY"

    # Trip -> EMERGENCY_FLATTEN -> risk LED DOWN
    app.state.kill_switch.trip(
        target_state=KillSwitchState.EMERGENCY_FLATTEN,
        actor_id="op",
        trigger_source="test",
        reason="Test flatten",
    )
    assert tc.get("/api/v1/system/health").json()["leds"]["risk"] == "DOWN"
