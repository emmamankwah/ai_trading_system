"""Standalone launcher entrypoint for the isolated Windows MT5 Demo Gateway (Phase 4)."""

from __future__ import annotations

import base64
import sys

import uvicorn
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.real_client import RealMT5Client
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


def _load_verify_key(settings: MT5GatewaySettings) -> Ed25519PublicKey:
    if settings.risk_verify_public_key_b64 is not None:
        raw = base64.b64decode(settings.risk_verify_public_key_b64.get_secret_value())
        return Ed25519PublicKey.from_public_bytes(raw)
    # Read-only market mode: ephemeral key (no execution endpoints exposed over HTTP).
    ephemeral = Ed25519PrivateKey.generate()
    pub_bytes = ephemeral.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return Ed25519PublicKey.from_public_bytes(pub_bytes)


def main() -> int:
    settings = MT5GatewaySettings()
    if not settings.allowed_demo_servers or not settings.allowed_account_logins:
        print(
            "BLOCKED: MT5_ALLOWED_DEMO_SERVERS and MT5_ALLOWED_ACCOUNT_LOGINS must be set "
            "via out-of-band secure configuration (Windows Credential Manager / DPAPI) "
            "before starting services/mt5_gateway.",
            file=sys.stderr,
        )
        return 2
    client = RealMT5Client(settings)
    gateway = MT5DemoGateway(
        settings=settings,
        client=client,
        verify_public_key=_load_verify_key(settings),
    )
    report = gateway.startup()
    print(
        f"MT5 Demo Gateway started on http://{settings.bind_host}:{settings.port} "
        f"(account={report.account_login_masked}, "
        f"enforce_demo_trade_mode={settings.enforce_demo_trade_mode}, "
        f"live_trading_enabled={settings.live_trading_enabled})."
    )
    try:
        uvicorn.run(
            create_gateway_app(gateway),
            host=settings.bind_host,
            port=settings.port,
            log_level="info",
        )
    finally:
        gateway.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
