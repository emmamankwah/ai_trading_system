"""Provision Ed25519 signing/verify keys and loopback IPC auth token for demo_mt5.

Preserves all existing lines in `.env.mt5` (never prints or logs `MT5_DEMO_PASSWORD`) and
writes matching Zone 2/3 signing settings to gitignored `.env.risk.local`.
"""

from __future__ import annotations

import base64
import secrets
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)


def _upsert_env_lines(path: Path, updates: dict[str, str]) -> None:
    existing_lines: list[str] = (
        path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    )
    remaining = dict(updates)
    out: list[str] = []
    for line in existing_lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in remaining:
                out.append(f"{key}={remaining.pop(key)}")
                continue
        out.append(line)
    for key, value in remaining.items():
        out.append(f"{key}={value}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def provision_ipc_keys(
    *,
    mt5_env_path: Path = Path(".env.mt5"),
    risk_env_path: Path = Path(".env.risk.local"),
    replay_ledger_path: str = "data/mt5_replay_ledger.sqlite3",
    gateway_url: str = "http://127.0.0.1:8787",
) -> dict[str, str]:
    """Generate and persist matching Ed25519 keypair and loopback IPC token."""
    priv = Ed25519PrivateKey.generate()
    priv_raw = priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_raw = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    priv_b64 = base64.b64encode(priv_raw).decode("ascii")
    pub_b64 = base64.b64encode(pub_raw).decode("ascii")
    ipc_token = secrets.token_urlsafe(32)

    _upsert_env_lines(
        mt5_env_path,
        {
            "MT5_EXECUTION_ENABLED": "true",
            "MT5_IPC_AUTH_TOKEN": ipc_token,
            "MT5_RISK_VERIFY_PUBLIC_KEY_B64": pub_b64,
            "MT5_REPLAY_LEDGER_PATH": replay_ledger_path,
        },
    )
    _upsert_env_lines(
        risk_env_path,
        {
            "RISK_SIGNING_PRIVATE_KEY_B64": priv_b64,
            "MT5_IPC_AUTH_TOKEN": ipc_token,
            "MT5_GATEWAY_URL": gateway_url,
        },
    )
    return {
        "provisioned": "true",
        "mt5_env_updated": str(mt5_env_path),
        "risk_env_updated": str(risk_env_path),
        "replay_ledger_path": replay_ledger_path,
    }


def main() -> int:
    result = provision_ipc_keys()
    print(
        f"provisioned={result['provisioned']} "
        f"mt5_env={result['mt5_env_updated']} "
        f"risk_env={result['risk_env_updated']} "
        f"ledger={result['replay_ledger_path']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
