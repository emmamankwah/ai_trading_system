"""Unit tests verifying DEMO_MT5 FastAPI wiring and live preflight checks."""

from __future__ import annotations

import base64
from pathlib import Path

from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
from pydantic import SecretStr

from app.api.app import create_app
from app.core.config import ApiControlSettings
from app.core.crypto import generate_ed25519_keypair
from app.domain.enums import ExecutionMode
from app.execution.mt5_adapter import MT5DemoAdapter


def test_create_app_wires_mt5_demo_adapter_and_signing_key(tmp_path: Path) -> None:
    priv, _ = generate_ed25519_keypair()
    priv_b64 = base64.b64encode(
        priv.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    ).decode("ascii")
    app = create_app(
        settings=ApiControlSettings(
            execution_mode=ExecutionMode.DEMO_MT5,
            mt5_ipc_auth_token=SecretStr("ipc-token-abc"),
            mt5_account_login="12345678",
            risk_signing_private_key_b64=SecretStr(priv_b64),
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        )
    )
    assert isinstance(app.state.execution_adapter, MT5DemoAdapter)
    assert app.state.risk_engine._account_login == "12345678"


def test_preflight_reflects_live_reconciliation_mismatch(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            execution_mode=ExecutionMode.DEMO_MT5,
            mt5_market_feed_enabled=True,
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        )
    )
    app.state.reconciliation_service.reconcile(
        broker_tickets={"GHOST-1"},
        local_tickets=set(),
    )
    pf = app.state.kill_switch.evaluate_preflight()
    checks = {c.id: c.passed for c in pf.checks}
    assert checks["ZERO_UNRECONCILED"] is False
    assert checks["FEEDS_FRESH"] is False


def test_create_app_demo_mt5_falls_back_cleanly_when_gateway_offline(tmp_path: Path) -> None:
    app = create_app(
        settings=ApiControlSettings(
            execution_mode=ExecutionMode.DEMO_MT5,
            mt5_gateway_url="http://127.0.0.1:18999",
            mt5_ipc_auth_token=SecretStr("ipc-token-offline"),
            kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        )
    )
    assert isinstance(app.state.execution_adapter, MT5DemoAdapter)
    assert app.state.risk_engine._account_login == "DEMO_MT5"
