"""PaperPositionMonitor updating unrealized PnL and closing SL/TP exits on valid ticks."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.core.event_bus import EventBus
from app.domain.enums import Side
from app.domain.events import EventEnvelope
from app.domain.market import TickEvent
from app.execution.order_manager import OrderManager
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager


class PaperPositionMonitor:
    """Evaluates open paper positions against incoming ticks (BUY->Bid, SELL->Ask)."""

    def __init__(
        self,
        *,
        market_store: MarketDataStore,
        portfolio_manager: PortfolioManager,
        order_manager: OrderManager,
        event_bus: EventBus,
        on_sl_hit: Callable[[str, datetime], None] | None = None,
    ) -> None:
        self._store = market_store
        self._pm = portfolio_manager
        self._om = order_manager
        self._bus = event_bus
        self._on_sl_hit = on_sl_hit

    def register(self) -> None:
        self._bus.subscribe("market.tick.valid", self.handle_tick)

    async def handle_tick(self, event: EventEnvelope[Any]) -> None:
        tick = event.payload
        if not isinstance(tick, TickEvent):
            return
        inst = self._store.get_instrument(tick.symbol)
        contract_size = inst.contract_size if inst is not None else Decimal("100000")
        mark_px = tick.bid
        rate = (
            (Decimal("1") / mark_px)
            if tick.symbol.startswith("USD") and not tick.symbol.endswith("USD") and mark_px > 0
            else Decimal("1")
        )
        self._pm.roll_anchors_if_needed(tick.ts_utc)
        self._pm.mark_to_market(
            symbol=tick.symbol,
            bid=tick.bid,
            ask=tick.ask,
            contract_size=contract_size,
            quote_to_account_rate=rate,
        )

        for pos in list(self._pm.list_open_positions()):
            if pos.symbol != tick.symbol:
                continue
            exit_reason: str | None = None
            exit_price: Decimal | None = None
            if pos.side == Side.BUY:
                if tick.bid <= pos.current_sl:
                    exit_reason, exit_price = "stop_loss", tick.bid
                elif tick.bid >= pos.current_tp:
                    exit_reason, exit_price = "take_profit", tick.bid
            else:
                if tick.ask >= pos.current_sl:
                    exit_reason, exit_price = "stop_loss", tick.ask
                elif tick.ask <= pos.current_tp:
                    exit_reason, exit_price = "take_profit", tick.ask

            if exit_reason is not None and exit_price is not None:
                close_rate = (
                    (Decimal("1") / exit_price)
                    if tick.symbol.startswith("USD")
                    and not tick.symbol.endswith("USD")
                    and exit_price > 0
                    else Decimal("1")
                )
                self._om.close_position_by_id(
                    position_id=pos.position_id,
                    exit_price=exit_price,
                    contract_size=contract_size,
                    reason=exit_reason,
                    actor_id="paper_position_monitor",
                    quote_to_account_rate=close_rate,
                    now_utc=tick.ts_utc,
                )
                if exit_reason == "stop_loss" and self._on_sl_hit is not None:
                    self._on_sl_hit(pos.symbol, tick.ts_utc)
