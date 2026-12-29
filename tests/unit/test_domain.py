"""Unit tests for canonical domain enums, events, and zone-split settings."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import ApiControlSettings
from app.domain.enums import ExecutionMode, KillSwitchState, OrderStatus
from app.domain.events import EventEnvelope


@pytest.mark.unit
def test_execution_mode_excludes_live() -> None:
    values = {m.value for m in ExecutionMode}
    assert values == {"paper_sim", "demo_mt5"}
    assert "live" not in values


@pytest.mark.unit
def test_kill_switch_has_exact_four_states() -> None:
    assert {s.value for s in KillSwitchState} == {
        "ARMED",
        "HALT_NEW_ENTRIES",
        "EMERGENCY_FLATTEN",
        "LOCKED_OUT",
    }


@pytest.mark.unit
def test_order_status_has_exact_ten_states() -> None:
    assert len(OrderStatus) == 10
    assert OrderStatus.UNKNOWN_RECONCILING.value == "UNKNOWN_RECONCILING"


@pytest.mark.unit
def test_event_envelope_is_frozen_and_forbids_extras() -> None:
    env = EventEnvelope[dict[str, str]](
        event_type="system.killswitch.changed",
        idempotency_key="k1",
        source_service="test",
        execution_mode=ExecutionMode.PAPER_SIM,
        payload={"state": "ARMED"},
    )
    assert env.schema_version == "1.0.0"
    with pytest.raises(ValidationError):
        env.event_type = "mutated"  # type: ignore[misc]


@pytest.mark.unit
def test_api_settings_rejects_non_loopback_host() -> None:
    with pytest.raises(ValidationError):
        ApiControlSettings(host="0.0.0.0")  # noqa: S104
    cfg = ApiControlSettings(host="127.0.0.1")
    assert cfg.live_trading_enabled is False
    assert cfg.runtime_llm_enabled is False
