"""Deterministic FakeMT5Client for Linux/CI unit, contract, and chaos testing."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from services.mt5_gateway.demo_guard import (
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
    ACCOUNT_TRADE_MODE_DEMO,
    AccountSnapshot,
)
from services.mt5_gateway.protocol import (
    TRADE_RETCODE_DONE,
    BrokerBar,
    BrokerOrderResult,
    BrokerPosition,
    BrokerTick,
)


class FakeMT5Client:
    """In-memory mock MT5 terminal supporting simulated failures, disconnects, and REAL blocks."""

    def __init__(
        self,
        account: AccountSnapshot | None = None,
        *,
        simulate_timeout: bool = False,
        simulate_retcode: int = TRADE_RETCODE_DONE,
    ) -> None:
        self.account = account or AccountSnapshot(
            login=12345678,
            server="DemoBroker-Demo01",
            trade_mode=ACCOUNT_TRADE_MODE_DEMO,
            margin_mode=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
            currency="USD",
            connected=True,
            trade_allowed=True,
        )
        self.simulate_timeout = simulate_timeout
        self.simulate_retcode = simulate_retcode
        self.initialized = False
        self.shutdown_called = False
        self.positions: list[BrokerPosition] = []
        self.sent_orders: list[dict[str, object]] = []
        self._next_ticket = 1000

    def initialize(self) -> bool:
        self.initialized = True
        return True

    def shutdown(self) -> None:
        self.initialized = False
        self.shutdown_called = True

    def get_account_snapshot(self) -> AccountSnapshot:
        return self.account

    def list_positions(self) -> list[BrokerPosition]:
        return list(self.positions)

    def get_tick(self, symbol: str) -> BrokerTick | None:
        base_prices = {
            "EURUSD": (Decimal("1.08500"), Decimal("1.08512")),
            "GBPUSD": (Decimal("1.26500"), Decimal("1.26515")),
            "USDJPY": (Decimal("154.200"), Decimal("154.212")),
        }
        quote = base_prices.get(symbol)
        if quote is None:
            return None
        bid, ask = quote
        return BrokerTick(symbol=symbol, bid=bid, ask=ask, ts_utc=datetime.now(UTC))

    def get_rates(self, symbol: str, timeframe: str, count: int) -> list[BrokerBar]:
        tf_seconds = {
            "M1": 60,
            "M5": 300,
            "M15": 900,
            "H1": 3600,
            "H4": 14400,
            "D1": 86400,
        }.get(timeframe, 900)
        base = {
            "EURUSD": Decimal("1.08500"),
            "GBPUSD": Decimal("1.26500"),
            "USDJPY": Decimal("154.200"),
        }.get(symbol)
        if base is None or count <= 0:
            return []
        now = datetime.now(UTC)
        aligned_epoch = int(now.timestamp()) - (int(now.timestamp()) % tf_seconds)
        last_closed_open = datetime.fromtimestamp(aligned_epoch - tf_seconds, tz=UTC)
        bars: list[BrokerBar] = []
        for idx in range(count):
            open_time = last_closed_open - timedelta(seconds=tf_seconds * (count - 1 - idx))
            bars.append(
                BrokerBar(
                    symbol=symbol,
                    timeframe=timeframe,
                    open_time_utc=open_time,
                    open=base,
                    high=base,
                    low=base,
                    close=base,
                    tick_volume=10,
                    spread_pts=12,
                )
            )
        return bars

    def order_check(
        self,
        *,
        symbol: str,
        side: str,
        volume_lots: Decimal,
        price: Decimal,
        stop_loss: Decimal,
        take_profit: Decimal,
    ) -> bool:
        del symbol, side, stop_loss, take_profit
        return volume_lots > 0 and price > 0

    def order_send(
        self,
        *,
        symbol: str,
        side: str,
        volume_lots: Decimal,
        price: Decimal,
        stop_loss: Decimal,
        take_profit: Decimal,
        magic: int,
        comment: str,
    ) -> BrokerOrderResult:
        if self.simulate_timeout:
            raise TimeoutError("Simulated MT5 IPC timeout mid-send")
        self._next_ticket += 1
        ticket = str(self._next_ticket)
        self.sent_orders.append(
            {
                "ticket": ticket,
                "symbol": symbol,
                "side": side,
                "volume_lots": str(volume_lots),
                "price": str(price),
                "sl": str(stop_loss),
                "tp": str(take_profit),
                "magic": magic,
                "comment": comment,
            }
        )
        if self.simulate_retcode == TRADE_RETCODE_DONE:
            self.positions.append(
                BrokerPosition(
                    ticket=ticket,
                    symbol=symbol,
                    side=side,
                    volume_lots=volume_lots,
                    entry_price=price,
                )
            )
            return BrokerOrderResult(
                retcode=TRADE_RETCODE_DONE,
                order_ticket=ticket,
                deal_ticket=f"D{ticket}",
                fill_price=price,
                comment="OK",
            )
        return BrokerOrderResult(
            retcode=self.simulate_retcode,
            order_ticket=None,
            deal_ticket=None,
            fill_price=None,
            comment=f"REJECTED_{self.simulate_retcode}",
        )
