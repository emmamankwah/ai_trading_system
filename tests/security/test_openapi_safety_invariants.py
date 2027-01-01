"""Security test verifying zero live-mode enums or order-creation routes in OpenAPI schema."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.api.app import create_app
from app.core.config import ApiControlSettings
from app.domain.enums import ExecutionMode


@pytest.mark.security
def test_openapi_schema_has_no_order_creation_or_risk_policy_mutation(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK")
    )
    schema = app.openapi()
    paths = schema["paths"]

    assert "/api/v1/orders" not in paths
    assert "put" not in paths.get("/api/v1/risk/policy", {})
    assert "post" not in paths.get("/api/v1/risk/policy", {})
    assert "live" not in {m.value for m in ExecutionMode}
