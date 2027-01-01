"""Contract test: EventEnvelope v1 JSON round-trip and extra-field rejection."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.domain.enums import ExecutionMode
from app.domain.events import EventEnvelope


def test_event_envelope_json_round_trip_and_strict_schema() -> None:
    env = EventEnvelope[dict[str, str]](
        event_type="market.tick",
        idempotency_key="evt-1",
        source_service="market_feed",
        execution_mode=ExecutionMode.PAPER_SIM,
        occurred_at_utc=datetime(2026, 10, 5, 14, 0, tzinfo=UTC),
        payload={"symbol": "EURUSD", "bid": "1.10801"},
    )
    raw = env.model_dump_json()
    restored = EventEnvelope[dict[str, str]].model_validate_json(raw)
    assert restored.event_id == env.event_id
    assert restored.schema_version == "1.0.0"
    assert restored.execution_mode == ExecutionMode.PAPER_SIM
    assert restored.payload == {"symbol": "EURUSD", "bid": "1.10801"}

    with pytest.raises(ValidationError):
        EventEnvelope[dict[str, str]].model_validate(
            {
                "event_id": str(uuid4()),
                "event_type": "x",
                "idempotency_key": "k",
                "source_service": "s",
                "execution_mode": "paper_sim",
                "payload": {},
                "unexpected": True,
            }
        )
