"""Negative security tests proving AI modules remain isolated from execution and MT5."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from app.core.config import AgentRuntimeSettings
from app.domain.strategy import TradeProposal

_FORBIDDEN_IMPORTS = frozenset(
    {
        "MetaTrader5",
        "app.execution",
        "app.api",
        "services",
        "services.mt5_gateway",
        "pickle",
        "joblib",
    }
)


@pytest.mark.security
def test_ai_packages_contain_no_forbidden_imports_or_pickle() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    for pkg in ("app/ml", "app/agents", "app/strategies"):
        for py_file in (repo_root / pkg).rglob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        for bad in _FORBIDDEN_IMPORTS:
                            assert alias.name != bad and not alias.name.startswith(f"{bad}."), (
                                f"Forbidden import {alias.name!r} in {py_file}"
                            )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    for bad in _FORBIDDEN_IMPORTS:
                        assert node.module != bad and not node.module.startswith(f"{bad}."), (
                            f"Forbidden import-from {node.module!r} in {py_file}"
                        )


@pytest.mark.security
def test_trade_proposal_has_no_lot_size_and_runtime_llm_locked_off() -> None:
    assert "lot_size" not in TradeProposal.model_fields
    assert "volume_lots" not in TradeProposal.model_fields
    cfg = AgentRuntimeSettings()
    assert cfg.runtime_llm_enabled is False
