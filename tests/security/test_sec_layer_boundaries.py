"""Security test: risk and domain layers never import AI agents, ML, or broker gateway."""

from __future__ import annotations

import ast
from pathlib import Path

_FORBIDDEN_ROOTS = ("app.agents", "app.ml", "services")


def test_risk_engine_does_not_import_ai_or_broker_layers() -> None:
    offenders: list[str] = []
    for py_file in Path("app/risk").rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if any(node.module.startswith(prefix) for prefix in _FORBIDDEN_ROOTS):
                    offenders.append(f"{py_file}: from {node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if any(alias.name.startswith(prefix) for prefix in _FORBIDDEN_ROOTS):
                        offenders.append(f"{py_file}: import {alias.name}")
    assert offenders == []
