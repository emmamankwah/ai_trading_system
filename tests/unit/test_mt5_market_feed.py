"""Unit and contract tests for MT5 read-only market data gateway & feed worker."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient

from app.api.ws import WsConnectionHub
from app.core.config import ApiControlSettings
from app.domain.enums import Timeframe
from app.market_data.mt5_feed import MT5MarketFeedWorker
from app.market_data.store import MarketDataStore
from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.demo_guard import (
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
    ACCOUNT_TRADE_MODE_REAL,
    AccountSnapshot,
    DemoGuardError,
)
from services.mt5_gateway.fake_client import FakeMT5Client
from services.mt5_gateway.server import MT5DemoGateway, create_gateway_app


def _make_gateway(client: FakeMT5Client | None = None) -> MT5DemoGateway:
    settings = MT5GatewaySettings(
        allowed_demo_servers=["DemoBroker-Demo01"],
        allowed_account_logins=[12345678],
    )
    pub = Ed25519PrivateKey.generate().public_key()
    return MT5DemoGateway(
        settings=settings,
        client=client or FakeMT5Client(),
        verify_public_key=pub,
    )


def test_fake_client_tick_and_rates_contract() -> None:
    client = FakeMT5Client()
    tick = client.get_tick("EURUSD")
    assert tick is not None
    assert tick.symbol == "EURUSD"
    assert isinstance(tick.bid, Decimal)
    assert isinstance(tick.ask, Decimal)
    assert tick.ask > tick.bid
    assert tick.ts_utc.tzinfo is not None

    assert client.get_tick("UNKNOWN") is None

    bars = client.get_rates("EURUSD", "M15", 250)
    assert len(bars) == 250
    assert bars[0].open_time_utc < bars[-1].open_time_utc
    assert all(b.open_time_utc.tzinfo is not None for b in bars)


def test_gateway_blocks_market_reads_before_startup() -> None:
    gw = _make_gateway()
    with pytest.raises(DemoGuardError, match="not started"):
        gw.get_tick("EURUSD")
    with pytest.raises(DemoGuardError, match="not started"):
        gw.get_rates("EURUSD", "M15", 10)
    gw.shutdown()


def test_gateway_shuts_down_if_account_switches_to_real() -> None:
    client = FakeMT5Client()
    gw = _make_gateway(client)
    gw.startup()
    # Simulate account flip to REAL mid-session
    client.account = AccountSnapshot(
        login=12345678,
        server="DemoBroker-Demo01",
        trade_mode=ACCOUNT_TRADE_MODE_REAL,
        margin_mode=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
        currency="USD",
        connected=True,
        trade_allowed=True,
    )
    with pytest.raises(DemoGuardError, match="DemoGuard check failed"):
        gw.get_tick("EURUSD")
    assert client.shutdown_called is True
    gw.shutdown()


def test_gateway_http_app_read_only_routes() -> None:
    gw = _make_gateway()
    gw.startup()
    app = create_gateway_app(gw)
    tc = TestClient(app)

    health = tc.get("/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["account_login_masked"] == "****5678"

    tick = tc.get("/v1/market/tick", params={"symbol": "EURUSD"})
    assert tick.status_code == 200
    assert tick.json()["symbol"] == "EURUSD"

    rates = tc.get("/v1/market/rates", params={"symbol": "EURUSD", "timeframe": "M15", "count": 5})
    assert rates.status_code == 200
    assert len(rates.json()) == 5

    bad_tf = tc.get("/v1/market/rates", params={"symbol": "EURUSD", "timeframe": "W1"})
    assert bad_tf.status_code == 422

    # Zero order execution endpoints exposed
    assert tc.post("/v1/orders", json={}).status_code == 404
    gw.shutdown()


class _RecordingHub(WsConnectionHub):
    def __init__(self) -> None:
        super().__init__()
        self.broadcasts: list[tuple[str, str, dict[str, object]]] = []

    async def broadcast(self, channel: str, event_type: str, payload: dict[str, object]) -> None:
        self.broadcasts.append((channel, event_type, payload))


@pytest.mark.asyncio
async def test_feed_worker_backfills_validates_and_broadcasts() -> None:
    now = datetime.now(UTC)
    stale_ts = (now - timedelta(seconds=60)).isoformat()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/market/rates":
            sym = request.url.params["symbol"]
            tf = request.url.params["timeframe"]
            count = int(request.url.params["count"])
            bars = [
                {
                    "symbol": sym,
                    "timeframe": tf,
                    "open_time_utc": (now - timedelta(minutes=15 * (count - i))).isoformat(),
                    "open": "1.08500",
                    "high": "1.08520",
                    "low": "1.08490",
                    "close": "1.08510",
                    "tick_volume": 10,
                    "spread_pts": 12,
                }
                for i in range(count)
            ]
            return httpx.Response(200, json=bars)
        if request.url.path == "/v1/market/tick":
            sym = request.url.params["symbol"]
            if sym == "GBPUSD":
                # Stale tick -> must be rejected
                return httpx.Response(
                    200,
                    json={"symbol": sym, "bid": "1.26500", "ask": "1.26515", "ts_utc": stale_ts},
                )
            if sym == "USDJPY":
                # Crossed quote -> must be rejected
                return httpx.Response(
                    200,
                    json={
                        "symbol": sym,
                        "bid": "154.250",
                        "ask": "154.200",
                        "ts_utc": now.isoformat(),
                    },
                )
            return httpx.Response(
                200,
                json={
                    "symbol": sym,
                    "bid": "1.08500",
                    "ask": "1.08512",
                    "ts_utc": now.isoformat(),
                },
            )
        return httpx.Response(404)

    store = MarketDataStore()
    hub = _RecordingHub()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        worker = MT5MarketFeedWorker(
            gateway_url="http://127.0.0.1:8787",
            market_store=store,
            ws_hub=hub,
            backfill_bars=250,
            http_client=client,
        )
        inserted = await worker.backfill_once(client)
        assert inserted == 3 * 6 * 250
        assert len(store.get_candles("EURUSD", Timeframe.M15, limit=300)) == 250

        accepted = await worker.poll_ticks_once(client)
        assert accepted == 1
        prices = store.list_prices()
        assert [p.symbol for p in prices] == ["EURUSD"]
        assert prices[0].spread_pips == Decimal("1.2")
        assert len(hub.broadcasts) == 1
        assert hub.broadcasts[0][0] == "market"
        assert hub.broadcasts[0][1] == "market.tick.valid"


@pytest.mark.asyncio
async def test_feed_worker_leaves_store_empty_when_gateway_offline() -> None:
    def offline_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    store = MarketDataStore()
    hub = _RecordingHub()
    async with httpx.AsyncClient(transport=httpx.MockTransport(offline_handler)) as client:
        worker = MT5MarketFeedWorker(
            gateway_url="http://127.0.0.1:8787",
            market_store=store,
            ws_hub=hub,
            http_client=client,
        )
        with pytest.raises(httpx.ConnectError):
            await worker.backfill_once(client)
    assert store.list_prices() == []
    assert store.get_candles("EURUSD", Timeframe.M15) == []


def test_api_settings_rejects_non_loopback_gateway_url() -> None:
    with pytest.raises(ValueError, match="loopback"):
        ApiControlSettings(mt5_gateway_url="http://10.0.0.5:8787")


@pytest.mark.asyncio
async def test_feed_worker_normalizes_broker_utc_plus_2_offset_and_keeps_stale_check() -> None:
    now = datetime.now(UTC)
    call_count = {"EURUSD": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        sym = request.url.params["symbol"]
        if request.url.path == "/v1/market/tick":
            if sym == "EURUSD":
                call_count["EURUSD"] += 1
                # First tick is fresh on UTC+2 broker clock; second tick is stale (-30s)
                offset_s = 7200 if call_count["EURUSD"] == 1 else 7200 - 30
                return httpx.Response(
                    200,
                    json={
                        "symbol": sym,
                        "bid": "1.06265",
                        "ask": "1.06268",
                        "ts_utc": (now + timedelta(seconds=offset_s)).isoformat(),
                    },
                )
            return httpx.Response(404)
        return httpx.Response(404)

    store = MarketDataStore()
    hub = _RecordingHub()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        worker = MT5MarketFeedWorker(
            gateway_url="http://127.0.0.1:8787",
            market_store=store,
            ws_hub=hub,
            http_client=client,
        )
        # Fresh UTC+2 tick is normalized and accepted
        assert await worker.poll_ticks_once(client) == 1
        assert len(hub.broadcasts) == 1
        # Subsequent stale tick on the same UTC+2 clock is STILL rejected
        assert await worker.poll_ticks_once(client) == 0
        assert len(hub.broadcasts) == 1
