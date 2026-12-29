"""Deterministic FakeMT5Client for Linux/CI unit, contract, and chaos testing."""

from __future__ import annotations

from decimal import Decimal

from services.mt5_gateway.demo_guard import (
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING,
    ACCOUNT_TRADE_MODE_DEMO,
    AccountSnapshot,
)
from services.mt5_gateway.protocol import (
    TRADE_RETCODE_DONE,
    BrokerOrderResult,
    BrokerPosition,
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
