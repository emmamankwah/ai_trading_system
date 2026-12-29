"""Canonical immutable domain DTOs, enums, and protocols (Trust Zone 0–6 shared contract).

This package MUST NEVER import from any other `app.*` or `services.*` module.
"""

from app.domain.enums import (
    ExecutionMode,
    HealthLevel,
    KillSwitchState,
    OrderStatus,
    Role,
    Side,
    Timeframe,
)

__all__ = [
    "ExecutionMode",
    "HealthLevel",
    "KillSwitchState",
    "OrderStatus",
    "Role",
    "Side",
    "Timeframe",
]
