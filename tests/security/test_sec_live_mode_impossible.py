"""Security test: live trading mode is strictly unrepresentable in ExecutionMode and settings."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.domain.enums import ExecutionMode
from services.mt5_gateway.config import MT5GatewaySettings


def test_execution_mode_enum_contains_only_paper_and_demo() -> None:
    values = {m.value for m in ExecutionMode}
    assert values == {"paper_sim", "demo_mt5"}
    assert "live" not in values


@pytest.mark.parametrize("bad_srv", ["Broker-Live01", "MetaQuotes-Real", "FX-REAL-2"])
def test_gateway_settings_block_live_and_real_servers(bad_srv: str) -> None:
    with pytest.raises(ValidationError):
        MT5GatewaySettings(_env_file=None, allowed_demo_servers=[bad_srv])  # type: ignore[call-arg]
