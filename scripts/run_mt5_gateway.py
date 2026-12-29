"""Standalone launcher entrypoint for the isolated Windows MT5 Demo Gateway (Phase 4)."""

from __future__ import annotations

import sys

from services.mt5_gateway.config import MT5GatewaySettings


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
    print(
        f"MT5 Demo Gateway configured on {settings.bind_host}:{settings.port} "
        f"(enforce_demo_trade_mode={settings.enforce_demo_trade_mode}, "
        f"live_trading_enabled={settings.live_trading_enabled})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
