"""API, RBAC, CSRF, Kill Switch, and WebSocket ticket security tests."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from starlette.websockets import WebSocketDisconnect

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings
from app.domain.risk import REQUIRED_REARM_PHRASE


def _make_client(tmp_path: Path) -> TestClient:
    settings = ApiControlSettings(
        app_env="local_dev",
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        operator_username="op",
        operator_password_hash=SecretStr(create_dev_demo_user_hash("op-pass-123")),
        viewer_username="vw",
        viewer_password_hash=SecretStr(create_dev_demo_user_hash("vw-pass-123")),
    )
    return TestClient(create_app(settings=settings))


@pytest.mark.security
def test_forbidden_endpoints_do_not_exist(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    assert client.post("/api/v1/orders", json={}).status_code == 404
    assert client.put("/api/v1/risk/policy", json={}).status_code == 404


@pytest.mark.security
def test_system_health_hard_locks_live_trading_false(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    res = client.get("/api/v1/system/health")
    assert res.status_code == 200
    body = res.json()
    assert body["live_trading_enabled"] is False
    assert body["runtime_llm_enabled"] is False
    assert body["execution_mode"] == "paper_sim"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"


@pytest.mark.security
def test_rbac_csrf_and_single_use_reauth_flow(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # Unauthenticated trip rejected
    assert (
        client.post(
            "/api/v1/safety/kill-switch/trip",
            json={"target_state": "HALT_NEW_ENTRIES", "reason": "test halt"},
        ).status_code
        == 401
    )

    # Login as viewer -> forbidden from tripping
    vw_login = client.post(
        "/api/v1/auth/login", json={"username": "vw", "password": "vw-pass-123"}
    )
    assert vw_login.status_code == 200
    vw_csrf = vw_login.json()["csrf_token"]
    assert (
        client.post(
            "/api/v1/safety/kill-switch/trip",
            headers={"X-CSRF-Token": vw_csrf},
            json={"target_state": "HALT_NEW_ENTRIES", "reason": "viewer attempt"},
        ).status_code
        == 403
    )

    # Login as operator
    op_login = client.post(
        "/api/v1/auth/login", json={"username": "op", "password": "op-pass-123"}
    )
    assert op_login.status_code == 200
    op_csrf = op_login.json()["csrf_token"]

    # Missing CSRF rejected
    assert (
        client.post(
            "/api/v1/safety/kill-switch/rearm",
            json={
                "note": "No CSRF token included in request body check.",
                "phrase": REQUIRED_REARM_PHRASE,
                "preflight_evaluated_at": datetime.now(UTC).isoformat(),
            },
        ).status_code
        == 403
    )

    # Re-arm without step-up reauth rejected
    assert (
        client.post(
            "/api/v1/safety/kill-switch/rearm",
            headers={"X-CSRF-Token": op_csrf},
            json={
                "note": "Missing step-up re-authentication token test.",
                "phrase": REQUIRED_REARM_PHRASE,
                "preflight_evaluated_at": datetime.now(UTC).isoformat(),
            },
        ).status_code
        == 403
    )

    # Step-up reauth -> rearm succeeds once
    assert (
        client.post(
            "/api/v1/auth/reauth",
            headers={"X-CSRF-Token": op_csrf},
            json={"password": "op-pass-123"},
        ).status_code
        == 200
    )
    rearm_res = client.post(
        "/api/v1/safety/kill-switch/rearm",
        headers={"X-CSRF-Token": op_csrf, "Idempotency-Key": "rearm-api-1"},
        json={
            "note": "All pre-flight checks verified clear on demo.",
            "phrase": REQUIRED_REARM_PHRASE,
            "preflight_evaluated_at": datetime.now(UTC).isoformat(),
        },
    )
    assert rearm_res.status_code == 200
    assert rearm_res.json()["state"] == "ARMED"

    # Trip to HALT_NEW_ENTRIES
    trip_res = client.post(
        "/api/v1/safety/kill-switch/trip",
        headers={"X-CSRF-Token": op_csrf, "Idempotency-Key": "trip-api-1"},
        json={"target_state": "HALT_NEW_ENTRIES", "flatten": False, "reason": "Manual test halt"},
    )
    assert trip_res.status_code == 200
    assert trip_res.json()["state"] == "HALT_NEW_ENTRIES"

    # Step-up grant was consumed (single-use) -> second re-arm rejected with 403
    second_rearm = client.post(
        "/api/v1/safety/kill-switch/rearm",
        headers={"X-CSRF-Token": op_csrf},
        json={
            "note": "Attempting replay of consumed step-up grant.",
            "phrase": REQUIRED_REARM_PHRASE,
            "preflight_evaluated_at": datetime.now(UTC).isoformat(),
        },
    )
    assert second_rearm.status_code == 403


@pytest.mark.security
def test_websocket_first_frame_ticket_auth_and_replay_rejection(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    login = client.post("/api/v1/auth/login", json={"username": "op", "password": "op-pass-123"})
    csrf = login.json()["csrf_token"]

    ticket_res = client.post(
        "/api/v1/auth/ws-ticket",
        headers={"X-CSRF-Token": csrf},
        json={"channel": "dashboard"},
    )
    assert ticket_res.status_code == 200
    ticket = ticket_res.json()["ticket"]

    # Valid first-frame auth succeeds and returns hello
    with client.websocket_connect("/ws/v1/dashboard") as ws:
        ws.send_json({"type": "auth", "ticket": ticket})
        hello = ws.receive_json()
        assert hello["type"] == "hello"
        assert hello["seq"] == 0
        assert hello["payload"]["user"] == "op"

    # Replaying consumed ticket is rejected with 4401
    with client.websocket_connect("/ws/v1/dashboard") as ws:
        ws.send_json({"type": "auth", "ticket": ticket})
        with pytest.raises(WebSocketDisconnect) as exc_info:
            ws.receive_json()
        assert exc_info.value.code == 4401
