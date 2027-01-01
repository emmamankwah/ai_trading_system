"""Zone-scoped MT5GatewaySettings (Harmonized C2 — sole holder of demo credentials).

Zero hardcoded broker servers, logins, or passwords. Live trading is strictly unrepresentable.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class MT5GatewaySettings(BaseSettings):
    """Settings scoped strictly to Trust Zone 4 (`services/mt5_gateway`)."""

    model_config = SettingsConfigDict(
        env_prefix="MT5_",
        env_file=".env.mt5",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    enforce_demo_trade_mode: Literal[True] = True
    live_trading_enabled: Literal[False] = False
    execution_enabled: bool = False

    bind_host: str = "127.0.0.1"
    port: int = Field(default=8787, ge=1, le=65535)

    allowed_demo_servers: list[str] = Field(default_factory=list)
    allowed_account_logins: list[int] = Field(default_factory=list)
    expected_margin_mode: Literal["HEDGING", "NETTING"] = "HEDGING"
    terminal_path: Path | None = None
    demo_password: SecretStr | None = None
    magic_number: int = 20261229

    risk_verify_public_key_b64: SecretStr | None = None
    ipc_auth_token: SecretStr | None = None
    replay_ledger_path: Path | None = None
    kill_switch_sentinel_path: Path = Path(r"C:\ProgramData\ai_forex\KILL_SWITCH.LOCK")

    @field_validator("bind_host")
    @classmethod
    def enforce_loopback(cls, value: str) -> str:
        if value not in {"127.0.0.1", "::1", "localhost"}:
            raise ValueError("MT5_BIND_HOST must be loopback (127.0.0.1)")
        return value

    @field_validator("allowed_demo_servers")
    @classmethod
    def block_live_or_real_servers(cls, servers: list[str]) -> list[str]:
        for srv in servers:
            lowered = srv.lower()
            if "live" in lowered or "real" in lowered:
                raise ValueError(f"Refusing non-demo server name in allowlist: {srv!r}")
        return servers
