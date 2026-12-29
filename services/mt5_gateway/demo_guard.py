"""Six-point startup and per-order Demo-Only verification handshake (Harmonized G2).

MT5 trade_mode constants:
  ACCOUNT_TRADE_MODE_DEMO    = 0
  ACCOUNT_TRADE_MODE_CONTEST = 1
  ACCOUNT_TRADE_MODE_REAL    = 2
"""

from __future__ import annotations

from dataclasses import dataclass

from services.mt5_gateway.config import MT5GatewaySettings

ACCOUNT_TRADE_MODE_DEMO = 0
ACCOUNT_TRADE_MODE_CONTEST = 1
ACCOUNT_TRADE_MODE_REAL = 2

ACCOUNT_MARGIN_MODE_NETTING = 0
ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2


class DemoGuardError(RuntimeError):
    """Raised when any of the 6 demo-only safety assertions fails."""


@dataclass(frozen=True)
class AccountSnapshot:
    """Minimal normalized MT5 account_info() snapshot."""

    login: int
    server: str
    trade_mode: int
    margin_mode: int
    currency: str
    connected: bool
    trade_allowed: bool


@dataclass(frozen=True)
class DemoGuardReport:
    """Audit-ready result of the 6-point Demo-Only handshake."""

    passed: bool
    checks: dict[str, bool]
    failure_reasons: list[str]
    account_login_masked: str


def mask_login(login: int) -> str:
    """Mask broker account login before exposing to logs/API/UI (Security P2-1)."""
    s = str(login)
    if len(s) <= 4:
        return "****"
    return f"{'*' * (len(s) - 4)}{s[-4:]}"


class DemoGuard:
    """Hard-blocks CONTEST, REAL, unlisted servers/logins, and margin-mode drift."""

    def __init__(self, settings: MT5GatewaySettings) -> None:
        self._settings = settings

    def verify(
        self, account: AccountSnapshot, *, symbol_specs_match: bool = True
    ) -> DemoGuardReport:
        checks: dict[str, bool] = {}
        reasons: list[str] = []

        # 1. ACCOUNT_TRADE_MODE_DEMO strictly required
        is_demo = account.trade_mode == ACCOUNT_TRADE_MODE_DEMO
        checks["trade_mode_demo"] = is_demo
        if not is_demo:
            reasons.append(f"Rejected non-demo trade_mode={account.trade_mode}")

        # 2. Exact server allowlist (and no "live"/"real" substring)
        server_ok = (
            bool(self._settings.allowed_demo_servers)
            and account.server in self._settings.allowed_demo_servers
            and "live" not in account.server.lower()
            and "real" not in account.server.lower()
        )
        checks["server_allowlisted"] = server_ok
        if not server_ok:
            reasons.append(f"Server {account.server!r} not in MT5_ALLOWED_DEMO_SERVERS")

        # 3. Exact account login allowlist
        login_ok = (
            bool(self._settings.allowed_account_logins)
            and account.login in self._settings.allowed_account_logins
        )
        checks["login_allowlisted"] = login_ok
        if not login_ok:
            reasons.append(f"Account {mask_login(account.login)} not in allowlist")

        # 4. Margin mode startup assertion (G2)
        expected_code = (
            ACCOUNT_MARGIN_MODE_RETAIL_HEDGING
            if self._settings.expected_margin_mode == "HEDGING"
            else ACCOUNT_MARGIN_MODE_NETTING
        )
        margin_ok = account.margin_mode == expected_code
        checks["margin_mode_match"] = margin_ok
        if not margin_ok:
            reasons.append(
                f"Margin mode mismatch: got {account.margin_mode}, expected {expected_code}"
            )

        # 5. Terminal connected and trade_allowed
        conn_ok = account.connected and account.trade_allowed
        checks["terminal_connected_trade_allowed"] = conn_ok
        if not conn_ok:
            reasons.append("MT5 terminal not connected or trade_allowed is False")

        # 6. Broker symbol specs match canonical instruments
        checks["symbol_specs_match"] = symbol_specs_match
        if not symbol_specs_match:
            reasons.append("Broker symbol specs diverge from instruments table")

        return DemoGuardReport(
            passed=all(checks.values()),
            checks=checks,
            failure_reasons=reasons,
            account_login_masked=mask_login(account.login),
        )

    def assert_demo(
        self, account: AccountSnapshot, *, symbol_specs_match: bool = True
    ) -> DemoGuardReport:
        """Raise DemoGuardError (fail-closed) if any check fails."""
        report = self.verify(account, symbol_specs_match=symbol_specs_match)
        if not report.passed:
            raise DemoGuardError("; ".join(report.failure_reasons))
        return report
