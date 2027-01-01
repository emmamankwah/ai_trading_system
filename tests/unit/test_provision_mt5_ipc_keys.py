"""Unit tests for scripts.provision_mt5_ipc_keys preserving credentials safely."""

from __future__ import annotations

import base64
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from scripts.provision_mt5_ipc_keys import provision_ipc_keys


def test_provision_ipc_keys_preserves_existing_mt5_env_and_matches_keypair(tmp_path: Path) -> None:
    mt5_env = tmp_path / ".env.mt5"
    risk_env = tmp_path / ".env.risk.local"
    mt5_env.write_text(
        "MT5_ALLOWED_DEMO_SERVERS=[\"MetaQuotes-Demo\"]\n"
        "MT5_ALLOWED_ACCOUNT_LOGINS=[12345678]\n"
        "MT5_DEMO_PASSWORD=dummy-secret-value\n",
        encoding="utf-8",
    )
    res = provision_ipc_keys(mt5_env_path=mt5_env, risk_env_path=risk_env)
    assert res["provisioned"] == "true"

    mt5_map = dict(
        line.split("=", 1)
        for line in mt5_env.read_text(encoding="utf-8").splitlines()
        if "=" in line
    )
    risk_map = dict(
        line.split("=", 1)
        for line in risk_env.read_text(encoding="utf-8").splitlines()
        if "=" in line
    )
    assert mt5_map["MT5_DEMO_PASSWORD"] == "dummy-secret-value"
    assert mt5_map["MT5_EXECUTION_ENABLED"] == "true"
    assert mt5_map["MT5_IPC_AUTH_TOKEN"] == risk_map["MT5_IPC_AUTH_TOKEN"]

    priv = Ed25519PrivateKey.from_private_bytes(
        base64.b64decode(risk_map["RISK_SIGNING_PRIVATE_KEY_B64"])
    )
    pub = Ed25519PublicKey.from_public_bytes(
        base64.b64decode(mt5_map["MT5_RISK_VERIFY_PUBLIC_KEY_B64"])
    )
    sig = priv.sign(b"demo-verify")
    pub.verify(sig, b"demo-verify")
