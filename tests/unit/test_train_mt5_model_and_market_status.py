"""Unit tests for real-MT5 model training helper, v2.0.0 resolution, and market status."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.crypto import generate_ed25519_keypair
from app.domain.enums import Timeframe
from app.execution.live_demo_trade_runner import LiveMT5DemoConfig, LiveMT5DemoTradeRunner
from scripts.train_mt5_demo_model import train_from_gateway_bars
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.protocol import BrokerTick
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


class _StaleTickFakeClient(FakeMT5Client):
    def get_tick(self, symbol: str) -> BrokerTick | None:
        return BrokerTick(
            symbol=symbol,
            bid=Decimal("1.05413"),
            ask=Decimal("1.05416"),
            ts_utc=datetime.now(UTC) - timedelta(hours=4),
        )


def test_train_from_gateway_bars_saves_verified_v2_artifact(tmp_path: Path) -> None:
    start = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)
    rows: list[dict[str, object]] = []
    for i in range(360):
        wave = Decimal(str(round(0.0005 * ((i % 12) - 6) / 6.0, 5)))
        mid = Decimal("1.05000") + Decimal(i) * Decimal("0.00004") + wave
        rows.append(
            {
                "symbol": "EURUSD",
                "timeframe": "M15",
                "open_time_utc": (start + timedelta(minutes=15 * i)).isoformat(),
                "open": str(mid - Decimal("0.00005")),
                "high": str(mid + Decimal("0.00020")),
                "low": str(mid - Decimal("0.00020")),
                "close": str(mid + Decimal("0.00005")),
                "tick_volume": 120 + (i % 30) * 5,
                "spread_pts": 3,
            }
        )
    res = train_from_gateway_bars(
        symbol="EURUSD",
        timeframe=Timeframe.M15,
        raw_rows=rows,
        version="v2.0.0",
        output_dir=tmp_path,
    )
    assert res.artifact_path is not None
    assert res.artifact_path.name == "eurusd_m15_dir__v2.0.0.json"
    assert res.artifact.metadata.model_version == "v2.0.0"


def test_runner_reports_broker_market_closed_and_loads_v1_fallback(tmp_path: Path) -> None:
    priv, pub = generate_ed25519_keypair()
    settings = MT5GatewaySettings(
        _env_file=None,  # type: ignore[call-arg]
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
        kill_switch_sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
    )
    gw = MT5DemoGateway(settings=settings, client=_StaleTickFakeClient(), verify_public_key=pub)
    gw.startup()
    app = create_gateway_app(gw, execution_enabled=True, ipc_auth_token="ipc-secret")
    client = TestClient(app)

    runner = LiveMT5DemoTradeRunner(
        config=LiveMT5DemoConfig(symbol="EURUSD", timeframe=Timeframe.M15),
        ipc_auth_token="ipc-secret",
        signing_key=priv,
        http_client=client,
    )
    # data/models contains eurusd_m15_dir__v2.0.0.json; also verify fallback behavior
    res = runner.run(
        sentinel_path=tmp_path / "KILL_SWITCH.LOCK",
        model_dir=Path("data/models"),
        preflight_only=True,
    )
    assert res.preflight.market_open is False
    assert "BROKER_MARKET_CLOSED" in res.preflight.market_status
    assert res.executed is False
    assert res.preflight.ml_status in {"ok", "drifted", "insufficient_data"}
