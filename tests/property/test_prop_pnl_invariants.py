"""Property invariants for PortfolioManager gross PnL symmetry and conservation."""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.domain.enums import Side
from app.portfolio.manager import PortfolioManager


@pytest.mark.parametrize(
    "entry,exit_price,lots",
    [
        ("1.10000", "1.10300", "0.10"),
        ("1.10809", "1.11107", "0.30"),
        ("1.26500", "1.26250", "0.50"),
        ("1.08000", "1.08000", "1.00"),
    ],
)
def test_buy_and_sell_gross_pnl_are_exact_negations(
    entry: str, exit_price: str, lots: str
) -> None:
    e = Decimal(entry)
    x = Decimal(exit_price)
    vol = Decimal(lots)
    contract = Decimal("100000")

    buy_pnl = PortfolioManager.compute_gross_pnl(
        side=Side.BUY, entry_price=e, exit_price=x, lots=vol, contract_size=contract
    )
    sell_pnl = PortfolioManager.compute_gross_pnl(
        side=Side.SELL, entry_price=e, exit_price=x, lots=vol, contract_size=contract
    )
    assert buy_pnl + sell_pnl == Decimal("0")


def test_pnl_scales_linearly_with_lot_size() -> None:
    unit = PortfolioManager.compute_gross_pnl(
        side=Side.BUY,
        entry_price=Decimal("1.10000"),
        exit_price=Decimal("1.10250"),
        lots=Decimal("0.10"),
        contract_size=Decimal("100000"),
    )
    triple = PortfolioManager.compute_gross_pnl(
        side=Side.BUY,
        entry_price=Decimal("1.10000"),
        exit_price=Decimal("1.10250"),
        lots=Decimal("0.30"),
        contract_size=Decimal("100000"),
    )
    assert triple == unit * Decimal("3")
