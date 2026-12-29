"""Canonical enums locked by Mission 001 (C4, C5) and ADR-001."""

from enum import StrEnum


class ExecutionMode(StrEnum):
    """Hard demo-only execution ceiling. Live execution is NOT representable."""

    PAPER_SIM = "paper_sim"
    DEMO_MT5 = "demo_mt5"


class KillSwitchState(StrEnum):
    """Four-state fail-closed Emergency Kill Switch model (Harmonized C4)."""

    ARMED = "ARMED"
    HALT_NEW_ENTRIES = "HALT_NEW_ENTRIES"
    EMERGENCY_FLATTEN = "EMERGENCY_FLATTEN"
    LOCKED_OUT = "LOCKED_OUT"


class OrderStatus(StrEnum):
    """Full 10-state idempotent order lifecycle (Harmonized C5)."""

    RISK_APPROVED = "RISK_APPROVED"
    SUBMITTING = "SUBMITTING"
    ACCEPTED_PENDING = "ACCEPTED_PENDING"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    GATEWAY_REJECTED = "GATEWAY_REJECTED"
    BROKER_REJECTED = "BROKER_REJECTED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"
    UNKNOWN_RECONCILING = "UNKNOWN_RECONCILING"


class Role(StrEnum):
    """Dashboard RBAC roles exposed to FastAPI (GAP-30: admin is out-of-band)."""

    VIEWER = "viewer"
    OPERATOR = "operator"


class HealthLevel(StrEnum):
    """Component health level reported in `/api/v1/system/health`."""

    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    DOWN = "DOWN"
    UNKNOWN = "UNKNOWN"


class Side(StrEnum):
    """Order/position side."""

    BUY = "BUY"
    SELL = "SELL"


class Timeframe(StrEnum):
    """Supported Forex bar timeframes."""

    M1 = "M1"
    M5 = "M5"
    M15 = "M15"
    H1 = "H1"
    H4 = "H4"
    D1 = "D1"
