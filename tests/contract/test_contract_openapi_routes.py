"""Contract test: OpenAPI spec exposes expected v1 routes and omits forbidden mutators."""

from __future__ import annotations

from app.api.app import create_app


def test_openapi_routes_contract_invariants() -> None:
    schema = create_app().openapi()
    paths: dict[str, dict[str, object]] = schema["paths"]
    assert "/api/v1/system/health" in paths
    assert "/api/v1/trades/reports/latest" in paths
    assert "/api/v1/safety/kill-switch" in paths
    assert "/api/v1/intelligence/status" in paths
    # Forbidden direct execution / policy mutation endpoints must never exist
    assert "post" not in paths.get("/api/v1/orders", {})
    assert "put" not in paths.get("/api/v1/risk/policy", {})
    assert "post" not in paths.get("/api/v1/risk/policy", {})
