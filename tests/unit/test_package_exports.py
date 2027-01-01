"""Unit tests verifying clean package-level exports across all new AI/trading modules."""

from __future__ import annotations

import pytest

import app.agents as agents_pkg
import app.db as db_pkg
import app.execution as exec_pkg
import app.ml as ml_pkg
import app.monitoring as mon_pkg
import app.strategies as strat_pkg


@pytest.mark.unit
def test_all_new_packages_export_expected_symbols() -> None:
    assert "MLTrainingPipeline" in ml_pkg.__all__
    assert "LLMGateway" in agents_pkg.__all__
    assert "HybridStrategyGenerator" in strat_pkg.__all__
    assert "OrderManager" in exec_pkg.__all__
    assert "DemoTradeRunner" in exec_pkg.__all__
    assert "HealthAndReconciliationWatchdog" in mon_pkg.__all__
    assert "PostgresTradingRepository" in db_pkg.__all__
