"""Tests for structured DatabaseSettings (DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD)."""

from __future__ import annotations

import pytest
from pydantic import SecretStr

from app.core.config import ApiControlSettings, DatabaseSettings, resolve_database_url


def test_database_settings_unconfigured_returns_none(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"):
        monkeypatch.delenv(var, raising=False)
    ds = DatabaseSettings()
    assert not ds.is_configured
    assert ds.to_async_url() is None


def test_database_settings_builds_escaped_asyncpg_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_HOST", "127.0.0.1")
    monkeypatch.setenv("DB_PORT", "5433")
    monkeypatch.setenv("DB_NAME", "ai_forex_demo")
    monkeypatch.setenv("DB_USER", "forex_user")
    monkeypatch.setenv("DB_PASSWORD", "p@ss:w/rd#1")

    ds = DatabaseSettings()
    assert ds.is_configured
    url = ds.to_async_url()
    assert url is not None
    assert (
        url.get_secret_value()
        == "postgresql+asyncpg://forex_user:p%40ss%3Aw%2Frd%231@127.0.0.1:5433/ai_forex_demo"
    )


def test_resolve_database_url_prefers_explicit_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_NAME", "ai_forex_demo")
    monkeypatch.setenv("DB_USER", "forex_user")
    monkeypatch.setenv("DB_PASSWORD", "secret")

    explicit = SecretStr("postgresql+asyncpg://other:pw@127.0.0.1:5432/other_db")
    resolved = resolve_database_url(explicit)
    assert resolved is not None
    assert resolved.get_secret_value() == explicit.get_secret_value()


def test_api_control_settings_uses_structured_db_when_url_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("API_DATABASE_URL", raising=False)
    monkeypatch.setenv("DB_NAME", "ai_forex_demo")
    monkeypatch.setenv("DB_USER", "postgres")
    monkeypatch.setenv("DB_PASSWORD", "localpw")
    monkeypatch.setenv("DB_PORT", "5432")

    cfg = ApiControlSettings()
    eff = cfg.effective_database_url()
    assert eff is not None
    assert eff.get_secret_value() == "postgresql+asyncpg://postgres:localpw@127.0.0.1:5432/ai_forex_demo"
