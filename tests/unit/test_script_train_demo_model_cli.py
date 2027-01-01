"""Smoke test confirming scripts/train_demo_model.py parses --help cleanly."""

from __future__ import annotations

import subprocess
import sys


def test_train_demo_model_cli_help() -> None:
    res = subprocess.run(
        [sys.executable, "-m", "scripts.train_demo_model", "--help"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert res.returncode == 0
    assert "usage" in res.stdout.lower()
