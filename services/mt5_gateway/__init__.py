"""Isolated Windows MT5 Demo Gateway (Trust Zone 4 — sole holder of demo credentials)."""

from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.demo_guard import DemoGuard, DemoGuardError, DemoGuardReport

__all__ = [
    "DemoGuard",
    "DemoGuardError",
    "DemoGuardReport",
    "MT5GatewaySettings",
]
