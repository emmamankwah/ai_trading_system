"""Unit tests verifying the unified PostgreSQL 16 schema invariants (Mission 001 §5.1)."""

from __future__ import annotations

import pytest

from app.db import models  # noqa: F401
from app.db.base import Base


@pytest.mark.unit
def test_schema_contains_all_22_tables_plus_audit_log() -> None:
    expected = {
        "instruments",
        "market_ticks",
        "market_candles",
        "economic_events",
        "technical_snapshots",
        "fundamental_assessments",
        "model_versions",
        "strategy_proposals",
        "strategy_evaluations",
        "risk_policies",
        "risk_decisions",
        "executed_tokens",
        "orders",
        "order_fills",
        "positions",
        "portfolio_snapshots",
        "system_control",
        "kill_switch_events",
        "llm_model_pricing",
        "llm_usage_events",
        "llm_budget_policies",
        "llm_circuit_breaker_events",
        "audit_log",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))


@pytest.mark.security
def test_strategy_proposals_table_has_no_lot_size_column() -> None:
    cols = set(Base.metadata.tables["strategy_proposals"].columns.keys())
    assert "lot_size" not in cols
    assert "approved_lot_size" not in cols


@pytest.mark.security
def test_orders_table_enforces_unique_risk_decision_fk() -> None:
    col = Base.metadata.tables["orders"].columns["risk_decision_id"]
    assert col.unique is True
    assert col.nullable is False
