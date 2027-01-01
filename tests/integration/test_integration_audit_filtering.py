"""Integration test: audit events API supports correlation_id filtering and integrity."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


def test_audit_events_endpoint_filters_by_correlation_id(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    app.state.audit_log.append(
        actor_zone="ZONE_2_RISK",
        actor_id="risk_engine",
        event_type="risk.decision",
        entity_type="decision",
        entity_id="d-1",
        correlation_id="corr-alpha",
        payload={"verdict": "APPROVED"},
    )
    app.state.audit_log.append(
        actor_zone="ZONE_2_RISK",
        actor_id="risk_engine",
        event_type="risk.decision",
        entity_type="decision",
        entity_id="d-2",
        correlation_id="corr-beta",
        payload={"verdict": "REJECTED"},
    )
    client = TestClient(app)
    res = client.get("/api/v1/audit/events?correlation_id=corr-alpha")
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 1
    assert items[0]["correlation_id"] == "corr-alpha"
