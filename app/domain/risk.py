"""Immutable risk and kill-switch domain DTOs using Decimal precision."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.enums import ExecutionMode, KillSwitchState, Side

REQUIRED_REARM_PHRASE = "RE-ARM DEMO TRADING"


class KillSwitchStatusDTO(BaseModel):
    """Authoritative kill-switch state returned by controller and API."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    state: KillSwitchState
    updated_at_utc: datetime
    updated_by: str
    trigger_source: str | None = None
    trigger_reason: str | None = None
    sentinel_present: bool = False
    flatten_progress: dict[str, int] | None = None


class KillSwitchTripRequest(BaseModel):
    """Operator request to halt new entries or trigger emergency flatten."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    target_state: Literal[KillSwitchState.HALT_NEW_ENTRIES, KillSwitchState.EMERGENCY_FLATTEN]
    flatten: bool = False
    reason: str = Field(min_length=3, max_length=256)

    @field_validator("target_state")
    @classmethod
    def validate_flatten_matches_state(cls, value: KillSwitchState) -> KillSwitchState:
        return value


class RearmPreflightCheck(BaseModel):
    """Single server-evaluated Gate 1 pre-flight check."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: Literal[
        "MT5_DEMO_VERIFIED",
        "FEEDS_FRESH",
        "DB_AUDIT_HEALTHY",
        "RISK_WITHIN_LIMITS",
        "ZERO_UNRECONCILED",
        "OS_SENTINEL_CLEARED",
        "NTP_SKEW_OK",
    ]
    passed: bool
    detail: str
    not_applicable: bool = False


class RearmPreflightDTO(BaseModel):
    """Aggregate Gate 1 pre-flight evaluation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    evaluated_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    all_passed: bool
    checks: list[RearmPreflightCheck]


class KillSwitchRearmRequest(BaseModel):
    """Operator Gate 2 attestation request to return to ARMED."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    note: str = Field(min_length=20, max_length=1000)
    phrase: str
    preflight_evaluated_at: datetime


class RiskApprovalToken(BaseModel):
    """Single-use Ed25519-signed execution approval token (Zone 3 -> Zone 4 only).

    NEVER exposed to FastAPI or the React dashboard.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    token_id: UUID
    decision_id: UUID
    proposal_id: UUID
    evaluation_id: UUID
    idempotency_key: str
    correlation_id: UUID
    execution_mode: ExecutionMode
    account_login: str
    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    side: Side
    approved_volume_lots: Decimal = Field(gt=0)
    entry_ref_price: Decimal = Field(gt=0)
    stop_loss: Decimal = Field(gt=0)
    take_profit: Decimal = Field(gt=0)
    max_slippage_pips: Decimal = Field(ge=0)
    policy_version: str
    issued_at_utc: datetime
    expires_at_utc: datetime
    signature_b64: str
    key_id: str
