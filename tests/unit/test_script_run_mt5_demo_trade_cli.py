"""CLI tests for scripts/run_mt5_demo_trade_50.py operator-facing error handling."""

from __future__ import annotations

import base64
import os
import socket
import subprocess
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
)


def _free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _write_risk_env(path: Path, gateway_url: str) -> None:
    raw = Ed25519PrivateKey.generate().private_bytes(
        Encoding.Raw, PrivateFormat.Raw, NoEncryption()
    )
    path.write_text(
        "\n".join(
            [
                f"RISK_SIGNING_PRIVATE_KEY_B64={base64.b64encode(raw).decode()}",
                "MT5_IPC_AUTH_TOKEN=test-token-not-a-secret",
                f"MT5_GATEWAY_URL={gateway_url}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def _run_cli(*extra: str) -> subprocess.CompletedProcess[str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("DB_", "DATABASE_", "API_DATABASE_"))
    }
    env["AI_FOREX_DISABLE_DOTENV"] = "1"
    return subprocess.run(  # noqa: S603 - fixed interpreter/module; args are test-controlled
        [sys.executable, "-m", "scripts.run_mt5_demo_trade_50", *extra],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        env=env,
    )


def test_unreachable_gateway_prints_blocked_without_traceback(tmp_path: Path) -> None:
    url = f"http://127.0.0.1:{_free_loopback_port()}"
    risk_env = tmp_path / ".env.risk.local"
    _write_risk_env(risk_env, url)

    res = _run_cli(
        "--preflight-only",
        "--risk-env",
        str(risk_env),
        "--output-json",
        str(tmp_path / "out.json"),
    )

    assert res.returncode == 2
    assert "BLOCKED: MT5 Demo Gateway is unreachable" in res.stderr
    assert url in res.stderr
    assert "scripts.run_mt5_gateway" in res.stderr
    assert "Traceback" not in res.stderr
    assert "--approve was set" not in res.stderr
    assert "test-token-not-a-secret" not in res.stderr + res.stdout
    assert not (tmp_path / "out.json").exists()


def test_unreachable_gateway_with_approve_warns_to_check_terminal(tmp_path: Path) -> None:
    url = f"http://127.0.0.1:{_free_loopback_port()}"
    risk_env = tmp_path / ".env.risk.local"
    _write_risk_env(risk_env, url)

    res = _run_cli("--approve", "--risk-env", str(risk_env))

    assert res.returncode == 2
    assert "BLOCKED:" in res.stderr
    assert "--approve was set" in res.stderr
    assert "Traceback" not in res.stderr


def test_missing_risk_env_is_blocked(tmp_path: Path) -> None:
    res = _run_cli("--preflight-only", "--risk-env", str(tmp_path / "missing.env"))

    assert res.returncode == 2
    assert "BLOCKED: Run `python -m scripts.provision_mt5_ipc_keys`" in res.stderr
