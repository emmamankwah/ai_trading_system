"""Unit tests for Bid/Ask mark-to-market on EURUSD and USDJPY."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain.enums import ExecutionMode, Side
from app.domain.portfolio import PositionDTO
from app.portfolio.manager import PortfolioManager


@pytest.mark.unit
def test_mark_to_market_uses_bid_for_buy_and_ask_for_sell() -> None:
    pm = PortfolioManager(execution_mode=ExecutionMode.PAPER_SIM)
    buy_pos = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.BUY,
        open_lot=Decimal("0.10"),
        remaining_lot=Decimal("0.10"),
        entry_price=Decimal("1.08500"),
        current_sl=Decimal("1.08300"),
        current_tp=Decimal("1.08900"),
    )
    sell_pos = PositionDTO(
        correlation_id=uuid4(),
        execution_mode=ExecutionMode.PAPER_SIM,
        symbol="EURUSD",
        side=Side.SELL,
        open_lot=Decimal("0.10"),
        remaining_lot=Decimal("0.10"),
        entry_price=Decimal("1.08500"),
        current_sl=Decimal("1.08700"),
        current_tp=Decimal("1.08100"),
    )
    pm.open_position(buy_pos)
    pm.open_position(sell_pos)
    pm.mark_to_market(
        symbol="EURUSD",
        bid=Decimal("1.08600"),
        ask=Decimal("1.08620"),
        contract_size=Decimal("100000"),
    )
    positions = {p.side: p for p in pm.list_open_positions()}
    assert positions[Side.BUY].unrealized_pnl == Decimal("10.00")
    assert positions[Side.SELL].unrealized_pnl == Decimal("-12.00")
