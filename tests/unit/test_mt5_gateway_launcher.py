"""Unit tests for MT5DemoGateway launcher fail-closed config validation."""

from __future__ import annotations

import pytest

from scripts.run_mt5_gateway import _load_verify_key
from services.mt5_gateway.config import MT5GatewaySettings


@pytest.mark.security
def test_gateway_launcher_refuses_ephemeral_key_when_execution_enabled() -> None:
    settings = MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        execution_enabled=True,
        risk_verify_public_key_b64=None,
    )
    with pytest.raises(RuntimeError, match="mandatory"):
        _load_verify_key(settings)
