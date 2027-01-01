"""Security test: public system health and reports never leak secrets or password hashes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.api.app import create_app
from app.core.config import ApiControlSettings


def test_public_endpoints_expose_zero_secret_markers(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    client = TestClient(app)
    for url in ("/api/v1/system/health", "/api/v1/trades/reports/latest", "/api/v1/risk/policy"):
        text = client.get(url).text.lower()
        for forbidden in ("password_hash", "demo_password", "ipc_auth_token", "scrypt$"):
            assert forbidden not in text
