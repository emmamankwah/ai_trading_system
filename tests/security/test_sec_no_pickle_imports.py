"""Security test: zero pickle, joblib, or dill imports exist inside app/ or services/."""

from __future__ import annotations

import ast
from pathlib import Path

_FORBIDDEN_IMPORTS = {"pickle", "cPickle", "joblib", "dill", "shelve", "marshal"}


def test_zero_unsafe_deserialization_imports_in_production_code() -> None:
    offenders: list[str] = []
    for root in (Path("app"), Path("services")):
        for py_file in root.rglob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        if top in _FORBIDDEN_IMPORTS:
                            offenders.append(f"{py_file}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    if top in _FORBIDDEN_IMPORTS:
                        offenders.append(f"{py_file}: from {node.module}")
    assert offenders == []
