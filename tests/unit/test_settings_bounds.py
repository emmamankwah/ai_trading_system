"""Unit tests for ExecutionCoreSettings and AgentRuntimeSettings bounds."""

from __future__ import annotations

import pytest

from app.core.config import ApiControlSettings, ExecutionCoreSettings


@pytest.mark.unit
def test_settings_enforce_loopback_and_demo_defaults() -> None:
    exec_cfg = ExecutionCoreSettings()
    assert exec_cfg.automation_mode == "semi_auto"
    assert exec_cfg.execution_mode.value == "paper_sim"

    api_cfg = ApiControlSettings()
    assert api_cfg.live_trading_enabled is False
    assert api_cfg.runtime_llm_enabled is False
    with pytest.raises(ValueError, match="loopback"):
        ApiControlSettings(host="0.0.0.0")  # noqa: S104
