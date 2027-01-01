"""Integration test: HTTP security headers are attached to API responses."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


def test_api_responses_include_hardened_security_headers(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)
    res = client.get("/api/v1/system/health")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert "no-referrer" in res.headers.get("referrer-policy", "").lower() or (
        "same-origin" in res.headers.get("referrer-policy", "").lower()
    )
