"""Smoke test confirming scripts/verify_audit_chain.py parses --help cleanly."""

from __future__ import annotations

import subprocess
import sys


def test_verify_audit_chain_cli_help() -> None:
    res = subprocess.run(
        [sys.executable, "-m", "scripts.verify_audit_chain", "--help"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert res.returncode == 0
    assert "audit chain status" in res.stdout.lower()
