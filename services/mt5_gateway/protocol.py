"""Abstract MT5 client protocol decoupling gateway logic from the Windows C-extension."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from services.mt5_gateway.demo_guard import AccountSnapshot

TRADE_RETCODE_DONE = 10009
TRADE_RETCODE_DONE_PARTIAL = 10010
TRADE_RETCODE_PLACED = 10008


@dataclass(frozen=True)
class BrokerTick:
    symbol: str
    bid: Decimal
    ask: Decimal
    ts_utc: datetime


@dataclass(frozen=True)
class BrokerBar:
    symbol: str
    timeframe: str
    open_time_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    tick_volume: int
    spread_pts: int | None = None


@dataclass(frozen=True)
class BrokerPosition:
    ticket: str
    symbol: str
    side: str
    volume_lots: Decimal
    entry_price: Decimal


@dataclass(frozen=True)
class BrokerOrderResult:
    retcode: int
    order_ticket: str | None
    deal_ticket: str | None
    fill_price: Decimal | None
    comment: str = ""
    position_ticket: str | None = None


@dataclass(frozen=True)
class BrokerAccountFinancials:
    balance: Decimal
    equity: Decimal
    margin: Decimal
    free_margin: Decimal
    margin_level: Decimal | None
    currency: str
    leverage: int
    account_login: int | None = None


@dataclass(frozen=True)
class BrokerDeal:
    deal_ticket: str
    order_ticket: str
    position_ticket: str
    symbol: str
    side: str
    volume_lots: Decimal
    price: Decimal
    profit: Decimal
    commission: Decimal
    swap: Decimal
    time_utc: datetime


@dataclass(frozen=True)
class BrokerSymbolSpec:
    symbol: str
    point: Decimal
    digits: int
    contract_size: Decimal
    volume_min: Decimal
    volume_max: Decimal
    volume_step: Decimal
    stops_level: int


class MT5ClientProtocol(Protocol):
    """Protocol implemented by FakeMT5Client (CI) and RealMT5Client (Windows staging)."""

    def initialize(self) -> bool: ...

    def shutdown(self) -> None: ...

    def get_account_snapshot(self) -> AccountSnapshot: ...

    def get_account_financials(self) -> BrokerAccountFinancials: ...

    def get_symbol_spec(self, symbol: str) -> BrokerSymbolSpec | None: ...

    def list_positions(self) -> list[BrokerPosition]: ...

    def list_recent_deals(self, since_utc: datetime) -> list[BrokerDeal]: ...

    def get_tick(self, symbol: str) -> BrokerTick | None: ...

    def get_rates(self, symbol: str, timeframe: str, count: int) -> list[BrokerBar]: ...

    def order_check(
        self,
        *,
        symbol: str,
        side: str,
        volume_lots: Decimal,
        price: Decimal,
        stop_loss: Decimal,
        take_profit: Decimal,
    ) -> bool: ...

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
    ) -> BrokerOrderResult: ...

    def close_position(
        self,
        *,
        ticket: str,
        symbol: str,
        side: str,
        volume_lots: Decimal,
        price: Decimal,
        magic: int,
        comment: str,
    ) -> BrokerOrderResult: ...
