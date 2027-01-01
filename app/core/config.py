"""Zone-scoped Pydantic BaseSettings (Harmonized C2: no single mega-settings class)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.enums import ExecutionMode, Timeframe


class AgentRuntimeSettings(BaseSettings):
    """Settings scoped strictly to Trust Zone 2 (ML / Strategies / Advisory Agents)."""

    model_config = SettingsConfigDict(env_prefix="AI_", extra="ignore")

    runtime_llm_enabled: Literal[False] = False
    agents_config_path: Path = Path("config/agents.yaml")
    ml_models_dir: Path = Path("models/trained_models")
    ml_min_confidence: Decimal = Field(default=Decimal("0.55"), ge=0, le=1)
    strategy_timeframes: list[Timeframe] = Field(default_factory=lambda: [Timeframe.M15])
    automation_mode: Literal["semi_auto", "auto"] = "semi_auto"
    daily_llm_usd_cap: Decimal = Field(default=Decimal("0.00"), ge=0)
    monthly_llm_usd_cap: Decimal = Field(default=Decimal("0.00"), ge=0)


class RiskEngineSettings(BaseSettings):
    """Settings scoped strictly to Trust Zone 3 (Deterministic Risk Engine)."""

    model_config = SettingsConfigDict(env_prefix="RISK_", extra="ignore")

    policy_path: Path = Path("config/risk_policy.yaml")
    kill_switch_sentinel_path: Path = Path(r"C:\ProgramData\ai_forex\KILL_SWITCH.LOCK")
    signing_key_id: str = "demo-key-v1"
    signing_private_key_b64: SecretStr | None = None
    database_url: SecretStr | None = None


class ExecutionCoreSettings(BaseSettings):
    """Settings scoped strictly to Trust Zone 3 (Order Manager / Paper Simulator)."""

    model_config = SettingsConfigDict(env_prefix="EXEC_", extra="ignore")

    execution_mode: ExecutionMode = ExecutionMode.PAPER_SIM
    automation_mode: Literal["semi_auto", "auto"] = "semi_auto"
    database_url: SecretStr | None = None
    mt5_gateway_url: str = "http://127.0.0.1:8787"


class ApiControlSettings(BaseSettings):
    """Settings scoped strictly to Trust Zone 6 (FastAPI Control Plane)."""

    model_config = SettingsConfigDict(env_prefix="API_", extra="ignore")

    app_env: Literal["local_dev", "staging"] = "local_dev"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    execution_mode: ExecutionMode = ExecutionMode.PAPER_SIM
    automation_mode: Literal["semi_auto", "auto"] = "semi_auto"
    live_trading_enabled: Literal[False] = False
    runtime_llm_enabled: Literal[False] = False
    allowed_origins: list[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:5173", "https://127.0.0.1:5173"]
    )
    database_url: SecretStr | None = None
    kill_switch_sentinel_path: Path = Path(r"C:\ProgramData\ai_forex\KILL_SWITCH.LOCK")
    session_secret: SecretStr | None = None
    operator_username: str = "operator"
    operator_password_hash: SecretStr | None = None
    viewer_username: str = "viewer"
    viewer_password_hash: SecretStr | None = None
    mt5_market_feed_enabled: bool = False
    mt5_gateway_url: str = "http://127.0.0.1:8787"
    mt5_ipc_auth_token: SecretStr | None = None
    mt5_account_login: str | None = None
    risk_signing_private_key_b64: SecretStr | None = None
    mt5_poll_interval_seconds: float = Field(default=1.0, ge=0.25, le=10.0)
    mt5_backfill_bars: int = Field(default=250, ge=1, le=1000)
    calendar_feed_enabled: bool = False
    calendar_feed_url: str = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
    calendar_poll_interval_seconds: float = Field(default=900.0, ge=60.0, le=86400.0)
    smtp_enabled: bool = False
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_use_tls: bool = True
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from_email: str | None = None
    smtp_from_name: str = "AI Forex Demo Terminal"
    smtp_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)

    @field_validator("host")
    @classmethod
    def enforce_loopback_in_local_dev(cls, value: str) -> str:
        # Phase 1 default: local-only loopback binding (ADR-001 §4).
        if value not in {"127.0.0.1", "::1", "localhost"}:
            raise ValueError("API_HOST must be loopback (127.0.0.1) in Phase 1")
        return value

    @field_validator("mt5_gateway_url")
    @classmethod
    def enforce_loopback_mt5_gateway(cls, value: str) -> str:
        if not (
            value.startswith("http://127.0.0.1")
            or value.startswith("http://localhost")
            or value.startswith("http://[::1]")
        ):
            raise ValueError("API_MT5_GATEWAY_URL must target loopback (http://127.0.0.1:...)")
        return value

    @field_validator("calendar_feed_url")
    @classmethod
    def enforce_https_calendar_feed(cls, value: str) -> str:
        if not value.startswith("https://"):
            raise ValueError("API_CALENDAR_FEED_URL must use https://")
        return value

    @model_validator(mode="after")
    def validate_smtp_settings(self) -> ApiControlSettings:
        if not self.smtp_enabled:
            return self
        if not self.smtp_host.strip():
            raise ValueError("API_SMTP_HOST must be non-empty when API_SMTP_ENABLED=true")
        if not self.smtp_username or not self.smtp_username.strip():
            raise ValueError("API_SMTP_USERNAME is required when API_SMTP_ENABLED=true")
        if self.smtp_password is None or not self.smtp_password.get_secret_value().strip():
            raise ValueError("API_SMTP_PASSWORD is required when API_SMTP_ENABLED=true")
        return self
