"""Smoke test confirming scripts/kill_switch.py parses --help cleanly."""

from __future__ import annotations

import subprocess
import sys


def test_kill_switch_cli_help() -> None:
    res = subprocess.run(
        [sys.executable, "-m", "scripts.kill_switch", "--help"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert res.returncode == 0
    assert "usage" in res.stdout.lower()
