"""Security test: viewer role is blocked with 403 on all operator mutation routes."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api.app import create_app, create_dev_demo_user_hash
from app.core.config import ApiControlSettings


@pytest.mark.parametrize(
    "path,payload",
    [
        ("/api/v1/safety/kill-switch/trip", {"target_state": "HALT_NEW_ENTRIES", "reason": "x"}),
        ("/api/v1/safety/approvals/00000000-0000-0000-0000-000000000001/decision",
         {"decision": "APPROVE"}),
        ("/api/v1/trades/open/00000000-0000-0000-0000-000000000001/close", {"reason": "x"}),
    ],
)
def test_viewer_cannot_invoke_operator_mutations(
    tmp_path: Path, path: str, payload: dict[str, str]
) -> None:
    app = create_app(
        settings=ApiControlSettings(
            app_env="local_dev",
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
            viewer_username="vw",
            viewer_password_hash=SecretStr(create_dev_demo_user_hash("ViewerPass!1")),
        )
    )
    client = TestClient(app)
    login = client.post("/api/v1/auth/login", json={"username": "vw", "password": "ViewerPass!1"})
    csrf = login.json()["csrf_token"]
    res = client.post(path, json=payload, headers={"X-CSRF-Token": csrf})
    assert res.status_code == 403
