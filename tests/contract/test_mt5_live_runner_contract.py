"""Contract tests for authenticated gateway read routes and LiveMT5DemoTradeRunner."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.core.crypto import generate_ed25519_keypair
from app.domain.enums import Timeframe
from app.execution.live_demo_trade_runner import LiveMT5DemoConfig, LiveMT5DemoTradeRunner
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.protocol import BrokerBar, BrokerTick
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


class _TrendingFakeMT5Client(FakeMT5Client):
    def get_tick(self, symbol: str) -> BrokerTick | None:
        if symbol != "EURUSD":
            return super().get_tick(symbol)
        return BrokerTick(
            symbol="EURUSD",
            bid=Decimal("1.10801"),
            ask=Decimal("1.10809"),
            ts_utc=datetime.now(UTC),
        )

    def get_rates(self, symbol: str, timeframe: str, count: int) -> list[BrokerBar]:
        now = datetime.now(UTC)
        aligned = int(now.timestamp()) - (int(now.timestamp()) % 900)
        last_open = datetime.fromtimestamp(aligned - 900, tz=UTC)
        bars: list[BrokerBar] = []
        base = Decimal("1.09500")
        for idx in range(count):
            step = Decimal(idx) * Decimal("0.00005")
            op = base + step
            cl = op + Decimal("0.00004")
            bars.append(
                BrokerBar(
                    symbol=symbol,
                    timeframe=timeframe,
                    open_time_utc=last_open - timedelta(minutes=15 * (count - 1 - idx)),
                    open=op,
                    high=cl + Decimal("0.00025"),
                    low=op - Decimal("0.00020"),
                    close=cl,
                    tick_volume=120 + idx,
                    spread_pts=8,
                )
            )
        return bars


def test_gateway_reconciliation_routes_and_live_runner_roundtrip(tmp_path: Path) -> None:
    priv, pub = generate_ed25519_keypair()
    settings = MT5GatewaySettings(
        _env_file=None,  # type: ignore[call-arg]
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    fake = _TrendingFakeMT5Client()
    gw = MT5DemoGateway(settings=settings, client=fake, verify_public_key=pub)
    gw.startup()
    app = create_gateway_app(gw, execution_enabled=True, ipc_auth_token="ipc-secret-xyz")
    client = TestClient(app)

    # Unauthenticated /v1/health stays masked and omits full account_login
    health = client.get("/v1/health").json()
    assert health["status"] == "ok"
    assert "account_login" not in health
    assert health["account_login_masked"] == "****5678"

    # Protected read routes reject missing auth token
    assert client.get("/v1/positions").status_code == 401
    assert client.get("/v1/deals").status_code == 401
    assert client.get("/v1/symbol-spec?symbol=EURUSD").status_code == 401

    # Authenticated /v1/account returns real demo login for Ed25519 signing
    headers = {"X-Gateway-Auth": "ipc-secret-xyz"}
    assert client.get("/v1/account", headers=headers).json()["account_login"] == 12345678
    assert client.get("/v1/symbol-spec?symbol=EURUSD", headers=headers).status_code == 200

    # 1. Preflight-only never sends an order
    runner = LiveMT5DemoTradeRunner(
        config=LiveMT5DemoConfig(
            gateway_url="http://127.0.0.1:8787",
            symbol="EURUSD",
            timeframe=Timeframe.M15,
            model_version="v1.0.0",
            max_risk_usd=Decimal("50.00"),
            close_after_seconds=0,
        ),
        ipc_auth_token="ipc-secret-xyz",
        signing_key=priv,
        http_client=client,
    )
    pre = runner.run(
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        model_dir=Path("data/models"),
        preflight_only=True,
    )
    assert pre.executed is False
    assert pre.preflight.balance_usd == Decimal("10000.00")
    assert pre.preflight.tick_valid is True
    assert len(fake.sent_orders) == 0

    # 2. Approved run executes, reconciles integer broker ticket, and closes cleanly
    res = runner.run(
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        model_dir=Path("data/models"),
        output_json_path=tmp_path / "mt5_demo.json",
        preflight_only=False,
        approved_by_human=True,
    )
    assert res.executed is True
    assert res.order_status == "FILLED"
    assert res.broker_position_ticket is not None
    assert res.broker_position_ticket.isdigit()
    assert res.reconciled is True
    assert res.closed is True
    assert res.report is not None
    assert res.report.execution_mode.value == "demo_mt5"
    assert res.report.audit_chain_verified is True
    assert (tmp_path / "mt5_demo.json").exists()
    assert len(fake.positions) == 0


def test_live_runner_hold_decision_fails_closed(tmp_path: Path) -> None:
    priv, pub = generate_ed25519_keypair()
    settings = MT5GatewaySettings(
        _env_file=None,  # type: ignore[call-arg]
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    fake = FakeMT5Client()
    gw = MT5DemoGateway(settings=settings, client=fake, verify_public_key=pub)
    gw.startup()
    app = create_gateway_app(gw, execution_enabled=True, ipc_auth_token="ipc-secret-xyz")
    client: httpx.Client = TestClient(app)

    runner = LiveMT5DemoTradeRunner(
        config=LiveMT5DemoConfig(symbol="EURUSD"),
        ipc_auth_token="ipc-secret-xyz",
        signing_key=priv,
        http_client=client,
    )
    res = runner.run(
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        model_dir=None,
        preflight_only=False,
        approved_by_human=True,
    )
    assert res.executed is False
    assert "HOLD" in res.notes
    assert len(fake.sent_orders) == 0
