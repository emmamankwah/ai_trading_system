"""FastAPI request/response DTOs matching docs/frontend/frontend_spec.md §5.2."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import ExecutionMode, HealthLevel, Role


class ApiErrorResponse(BaseModel):
    """Standard error envelope returned by FastAPI exception handlers."""

    model_config = ConfigDict(frozen=True)

    code: str
    message: str
    request_id: str
    details: dict[str, object] | None = None


class SessionInfoResponse(BaseModel):
    """Authenticated operator/viewer session metadata."""

    model_config = ConfigDict(frozen=True)

    user_id: str
    username: str
    role: Role
    session_expires_at_utc: datetime
    reauth_valid_until_utc: datetime | None = None
    csrf_token: str | None = None


class LoginRequest(BaseModel):
    """Operator/viewer login credentials."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class ReauthRequest(BaseModel):
    """Single-use step-up password re-entry for Kill Switch re-arm."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    password: str = Field(min_length=1, max_length=256)


class SignupRequest(BaseModel):
    """Self-registration request (always provisions least-privilege viewer role)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str = Field(min_length=5, max_length=128)
    full_name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=10, max_length=256)
    accepted_demo_terms: bool


class SignupResponse(BaseModel):
    """Signup initiation response containing OTP verification challenge metadata."""

    model_config = ConfigDict(frozen=True)

    challenge_id: str
    purpose: Literal["signup"] = "signup"
    masked_email: str
    expires_in_seconds: int
    resend_cooldown_seconds: int
    delivery_channel: Literal["email", "local_dev_preview"] = "local_dev_preview"
    dev_otp_preview: str | None = None


class ForgotPasswordRequest(BaseModel):
    """Password recovery request accepting a username or registered email."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    identifier: str = Field(min_length=1, max_length=128)


class ForgotPasswordResponse(BaseModel):
    """Anti-enumeration forgot-password response with OTP challenge metadata."""

    model_config = ConfigDict(frozen=True)

    message: str
    challenge_id: str
    masked_email: str
    expires_in_seconds: int
    resend_cooldown_seconds: int
    delivery_channel: Literal["email", "local_dev_preview"] = "local_dev_preview"
    dev_otp_preview: str | None = None


class VerifyOtpRequest(BaseModel):
    """Six-digit OTP verification payload."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    challenge_id: str = Field(min_length=1, max_length=128)
    code: str = Field(pattern=r"^\d{6}$")


class VerifyOtpResponse(BaseModel):
    """OTP verification result for signup activation or password reset handoff."""

    model_config = ConfigDict(frozen=True)

    verified: bool
    purpose: Literal["signup", "password_reset"]
    message: str
    reset_token: str | None = None
    session: SessionInfoResponse | None = None


class ResendOtpRequest(BaseModel):
    """Request to rotate and resend an active OTP challenge."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    challenge_id: str = Field(min_length=1, max_length=128)


class ResendOtpResponse(BaseModel):
    """Response after rotating an OTP challenge."""

    model_config = ConfigDict(frozen=True)

    challenge_id: str
    masked_email: str
    expires_in_seconds: int
    resend_cooldown_seconds: int
    delivery_channel: Literal["email", "local_dev_preview"] = "local_dev_preview"
    dev_otp_preview: str | None = None


class ResetPasswordRequest(BaseModel):
    """Password reset completion payload using single-use reset token."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    reset_token: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=10, max_length=256)


class ResetPasswordResponse(BaseModel):
    """Password reset confirmation payload."""

    model_config = ConfigDict(frozen=True)

    status: Literal["password_reset"] = "password_reset"
    message: str


class WsTicketRequest(BaseModel):
    """Channel-scoped single-use WebSocket ticket request."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    channel: Literal["market", "dashboard"]


class WsTicketResponse(BaseModel):
    """Single-use WS ticket valid for 30 seconds."""

    model_config = ConfigDict(frozen=True)

    ticket: str
    expires_at_utc: datetime


class ComponentHealthDTO(BaseModel):
    """Single component heartbeat row."""

    model_config = ConfigDict(frozen=True)

    id: str
    label: str
    level: HealthLevel
    last_heartbeat_utc: datetime | None = None
    detail: str | None = None


class ReconciliationStatusDTO(BaseModel):
    """Last broker/DB reconciliation state."""

    model_config = ConfigDict(frozen=True)

    last_run_utc: datetime | None = None
    status: Literal["OK", "MISMATCH", "RUNNING", "NEVER"] = "NEVER"


class SystemHealthResponse(BaseModel):
    """Aggregate health response; `live_trading_enabled` is hard-locked to False."""

    model_config = ConfigDict(frozen=True)

    execution_mode: ExecutionMode
    demo_verified: bool
    live_trading_enabled: Literal[False] = False
    runtime_llm_enabled: bool = False
    leds: dict[Literal["mt5", "feed", "db", "risk"], HealthLevel]
    components: list[ComponentHealthDTO]
    ntp_skew_ms: int | None = None
    demo_verification: list[dict[str, object]] | None = None
    account_login_masked: str | None = None
    margin_mode: str | None = None
    reconciliation: ReconciliationStatusDTO


class AuditEventResponse(BaseModel):
    """Read-only hash-chained audit log entry."""

    model_config = ConfigDict(frozen=True)

    seq_id: int
    event_id: str
    occurred_at_utc: datetime
    actor_zone: str
    actor_id: str
    event_type: str
    entity_type: str
    entity_id: str
    correlation_id: str | None = None
    payload: dict[str, object]
    record_hash: str


class AuditEventsPageResponse(BaseModel):
    """Paginated audit events list."""

    model_config = ConfigDict(frozen=True)

    items: list[AuditEventResponse]
    next_cursor: str | None = None


class LlmBudgetStatusDTO(BaseModel):
    """Runtime LLM budget and circuit breaker status (Phases 1-4 = $0)."""

    model_config = ConfigDict(frozen=True)

    runtime_llm_enabled: Literal[False] = False
    circuit_state: Literal["NORMAL", "THROTTLED", "LLM_OFFLINE_DEGRADED"] = "NORMAL"
    daily_spend_usd: Decimal = Decimal("0.00")
    daily_cap_usd: Decimal = Decimal("0.00")
    monthly_spend_usd: Decimal = Decimal("0.00")
    monthly_cap_usd: Decimal = Decimal("0.00")
    daily_tokens_used: int = 0
    daily_token_cap: int = 0
    degradation_mode: Literal["DETERMINISTIC_CONTINUE", "STRICT_HOLD"] = "DETERMINISTIC_CONTINUE"


class LlmUsageSummaryDTO(BaseModel):
    """Aggregated runtime LLM usage metrics (strictly $0 when disabled)."""

    model_config = ConfigDict(frozen=True)

    runtime_llm_enabled: Literal[False] = False
    total_calls: int = 0
    cache_hits: int = 0
    blocked_calls: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_cost_usd: Decimal = Decimal("0.00")
    tier0_template_explanations: int = 0


class IntelligenceStatusDTO(BaseModel):
    """Aggregate health/configuration view of Trust Zone 2 AI Engine."""

    model_config = ConfigDict(frozen=True)

    runtime_llm_enabled: Literal[False] = False
    automation_mode: Literal["semi_auto", "auto"] = "semi_auto"
    active_strategies: list[str] = Field(default_factory=list)
    evaluator_id: str
    ml_model_name: str | None = None
    ml_model_version: str | None = None
    ml_status: Literal["ok", "model_unavailable", "drifted"] = "model_unavailable"
    signals_count: int = 0
    pending_approvals_count: int = 0


class AlertItemDTO(BaseModel):
    """Alert feed record matching `frontend/src/types/domain.ts` AlertItem."""

    model_config = ConfigDict(frozen=True)

    id: str
    severity: Literal["INFO", "WARNING", "CRITICAL"]
    code: str
    message: str
    correlation_id: str | None = None
    created_at_utc: datetime
    acked_at_utc: datetime | None = None
    acked_by: str | None = None
