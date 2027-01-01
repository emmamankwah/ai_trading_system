"""Smoke test confirming scripts/run_demo_trade_50.py parses --help cleanly."""

from __future__ import annotations

import subprocess
import sys


def test_run_demo_trade_50_cli_help() -> None:
    res = subprocess.run(
        [sys.executable, "-m", "scripts.run_demo_trade_50", "--help"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert res.returncode == 0
    assert "usage" in res.stdout.lower()
