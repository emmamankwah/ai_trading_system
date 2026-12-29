"""Unit tests for core crypto, clock, redacting logger, and AsyncIOEventBus."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.core.clock import FixedClock
from app.core.crypto import generate_ed25519_keypair, sign_payload, verify_payload
from app.core.event_bus import AsyncIOEventBus
from app.core.logging import redact_text
from app.domain.enums import ExecutionMode
from app.domain.events import EventEnvelope


@pytest.mark.unit
def test_redact_text_hides_credentials() -> None:
    raw = "login failed password=supersecret token=abc123 api_key:xyz"
    clean = redact_text(raw)
    assert "supersecret" not in clean
    assert "abc123" not in clean
    assert "xyz" not in clean
    assert "[REDACTED]" in clean


@pytest.mark.unit
def test_fixed_clock_requires_timezone_and_advances() -> None:
    with pytest.raises(ValueError):
        FixedClock(datetime(2026, 12, 29, 0, 0, 0))
    clk = FixedClock(datetime(2026, 12, 29, 0, 0, 0, tzinfo=UTC))
    clk.advance(15)
    assert clk.now_utc().second == 15


@pytest.mark.unit
def test_ed25519_sign_verify_and_tamper_rejection() -> None:
    priv, pub = generate_ed25519_keypair()
    payload = {"symbol": "EURUSD", "lots": "0.10", "account_login": "123456"}
    sig = sign_payload(priv, payload)
    assert verify_payload(pub, payload, sig) is True
    assert verify_payload(pub, {**payload, "lots": "1.00"}, sig) is False
    assert verify_payload(pub, payload, "not-valid-base64!") is False


@pytest.mark.unit
async def test_event_bus_delivers_and_captures_dlq() -> None:
    bus = AsyncIOEventBus()
    received: list[str] = []

    async def ok_handler(event: EventEnvelope[dict[str, str]]) -> None:
        received.append(event.event_type)

    async def failing_handler(_event: EventEnvelope[dict[str, str]]) -> None:
        raise RuntimeError("boom")

    bus.subscribe("test.topic", ok_handler)
    bus.subscribe("test.topic", failing_handler)

    env = EventEnvelope[dict[str, str]](
        event_type="test.topic",
        idempotency_key="id-1",
        source_service="unit",
        execution_mode=ExecutionMode.PAPER_SIM,
        payload={"a": "b"},
    )
    await bus.publish(env)

    assert received == ["test.topic"]
    assert len(bus.dead_letters) == 1
    assert "boom" in bus.dead_letters[0][1]
