"""Windows-only RealMT5Client wrapping the MetaTrader5 C-extension (Trust Zone 4).

Imports `MetaTrader5` lazily inside `initialize()` so Linux/CI imports never fail.
Never logs or exposes broker passwords or account credentials.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.demo_guard import AccountSnapshot
from services.mt5_gateway.protocol import (
    BrokerBar,
    BrokerOrderResult,
    BrokerPosition,
    BrokerTick,
)


class RealMT5Client:
    """Thin adapter around the official Windows `MetaTrader5` package."""

    def __init__(self, settings: MT5GatewaySettings) -> None:
        self._settings = settings
        self._mt5: Any = None

    def initialize(self) -> bool:
        import MetaTrader5 as mt5  # type: ignore[import-not-found]

        self._mt5 = mt5
        kwargs: dict[str, Any] = {}
        if self._settings.terminal_path is not None:
            kwargs["path"] = str(self._settings.terminal_path)
        if self._settings.allowed_account_logins and self._settings.demo_password is not None:
            kwargs["login"] = self._settings.allowed_account_logins[0]
            kwargs["password"] = self._settings.demo_password.get_secret_value()
            if self._settings.allowed_demo_servers:
                kwargs["server"] = self._settings.allowed_demo_servers[0]
        return bool(mt5.initialize(**kwargs))

    def shutdown(self) -> None:
        if self._mt5 is not None:
            self._mt5.shutdown()
            self._mt5 = None

    def get_account_snapshot(self) -> AccountSnapshot:
        info = self._mt5.account_info()
        term = self._mt5.terminal_info()
        if info is None or term is None:
            raise RuntimeError("MT5 account_info() or terminal_info() returned None")
        return AccountSnapshot(
            login=int(info.login),
            server=str(info.server),
            trade_mode=int(info.trade_mode),
            margin_mode=int(info.margin_mode),
            currency=str(info.currency),
            connected=bool(term.connected),
            trade_allowed=bool(info.trade_allowed),
        )

    def list_positions(self) -> list[BrokerPosition]:
        raw = self._mt5.positions_get() or ()
        result: list[BrokerPosition] = []
        for pos in raw:
            side = "BUY" if int(pos.type) == 0 else "SELL"
            result.append(
                BrokerPosition(
                    ticket=str(pos.ticket),
                    symbol=str(pos.symbol),
                    side=side,
                    volume_lots=Decimal(str(pos.volume)),
                    entry_price=Decimal(str(pos.price_open)),
                )
            )
        return result

    def get_tick(self, symbol: str) -> BrokerTick | None:
        self._mt5.symbol_select(symbol, True)
        tick = self._mt5.symbol_info_tick(symbol)
        if tick is None:
            return None
        ts_sec = getattr(tick, "time_msc", None)
        if ts_sec is not None and ts_sec > 0:
            ts_utc = datetime.fromtimestamp(float(ts_sec) / 1000.0, tz=UTC)
        else:
            ts_utc = datetime.fromtimestamp(float(tick.time), tz=UTC)
        return BrokerTick(
            symbol=symbol,
            bid=Decimal(str(tick.bid)),
            ask=Decimal(str(tick.ask)),
            ts_utc=ts_utc,
        )

    def get_rates(self, symbol: str, timeframe: str, count: int) -> list[BrokerBar]:
        tf_map = {
            "M1": self._mt5.TIMEFRAME_M1,
            "M5": self._mt5.TIMEFRAME_M5,
            "M15": self._mt5.TIMEFRAME_M15,
            "H1": self._mt5.TIMEFRAME_H1,
            "H4": self._mt5.TIMEFRAME_H4,
            "D1": self._mt5.TIMEFRAME_D1,
        }
        mt5_tf = tf_map.get(timeframe)
        if mt5_tf is None or count <= 0:
            return []
        self._mt5.symbol_select(symbol, True)
        # start_pos=1 skips the currently forming bar so only completed bars are returned.
        rates = self._mt5.copy_rates_from_pos(symbol, mt5_tf, 1, count)
        if rates is None:
            return []
        bars: list[BrokerBar] = []
        for row in rates:
            bars.append(
                BrokerBar(
                    symbol=symbol,
                    timeframe=timeframe,
                    open_time_utc=datetime.fromtimestamp(int(row["time"]), tz=UTC),
                    open=Decimal(str(row["open"])),
                    high=Decimal(str(row["high"])),
                    low=Decimal(str(row["low"])),
                    close=Decimal(str(row["close"])),
                    tick_volume=int(row["tick_volume"]),
                    spread_pts=int(row["spread"]) if "spread" in row.dtype.names else None,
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
        order_type = self._mt5.ORDER_TYPE_BUY if side == "BUY" else self._mt5.ORDER_TYPE_SELL
        req = {
            "action": self._mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(volume_lots),
            "type": order_type,
            "price": float(price),
            "sl": float(stop_loss),
            "tp": float(take_profit),
            "type_time": self._mt5.ORDER_TIME_GTC,
            "type_filling": self._mt5.ORDER_FILLING_IOC,
        }
        res = self._mt5.order_check(req)
        return bool(res is not None and int(res.retcode) == 0)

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
        order_type = self._mt5.ORDER_TYPE_BUY if side == "BUY" else self._mt5.ORDER_TYPE_SELL
        req = {
            "action": self._mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(volume_lots),
            "type": order_type,
            "price": float(price),
            "sl": float(stop_loss),
            "tp": float(take_profit),
            "magic": magic,
            "comment": comment,
            "type_time": self._mt5.ORDER_TIME_GTC,
            "type_filling": self._mt5.ORDER_FILLING_IOC,
        }
        res = self._mt5.order_send(req)
        if res is None:
            return BrokerOrderResult(
                retcode=-1,
                order_ticket=None,
                deal_ticket=None,
                fill_price=None,
                comment="order_send returned None",
            )
        return BrokerOrderResult(
            retcode=int(res.retcode),
            order_ticket=str(res.order) if res.order else None,
            deal_ticket=str(res.deal) if res.deal else None,
            fill_price=Decimal(str(res.price)) if res.price else None,
            comment=str(getattr(res, "comment", "")),
        )
