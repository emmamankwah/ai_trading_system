"""Unit tests for dynamic MT5 filling-mode resolution, login, and position tickets."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest

from services.mt5_gateway.config import MT5GatewaySettings
from services.mt5_gateway.real_client import RealMT5Client


class _StubMT5:
    ORDER_FILLING_FOK = 0
    ORDER_FILLING_IOC = 1
    ORDER_FILLING_RETURN = 2
    ORDER_TYPE_BUY = 0
    ORDER_TYPE_SELL = 1
    TRADE_ACTION_DEAL = 1
    ORDER_TIME_GTC = 0

    def __init__(self, filling_mask: int) -> None:
        self._mask = filling_mask
        self.last_req: dict[str, object] | None = None

    def symbol_select(self, symbol: str, enable: bool) -> bool:
        del symbol, enable
        return True

    def symbol_info(self, symbol: str) -> object:
        del symbol
        return SimpleNamespace(filling_mode=self._mask)

    def account_info(self) -> object:
        return SimpleNamespace(
            login=99887766,
            balance=10000.0,
            equity=10000.0,
            margin=0.0,
            margin_free=10000.0,
            margin_level=0.0,
            currency="USD",
            leverage=100,
        )

    def order_check(self, req: dict[str, object]) -> object:
        self.last_req = req
        return SimpleNamespace(retcode=0, comment="Done")

    def order_send(self, req: dict[str, object]) -> object:
        self.last_req = req
        return SimpleNamespace(
            retcode=10009,
            order=445566,
            deal=778899,
            price=1.10809,
            comment="Request executed",
        )


@pytest.mark.parametrize(
    "mask,expected_filling",
    [(1, 0), (3, 0), (2, 1), (0, 2)],
)
def test_resolve_filling_mode_bitmask(mask: int, expected_filling: int) -> None:
    client = RealMT5Client(MT5GatewaySettings(_env_file=None))  # type: ignore[call-arg]
    stub = _StubMT5(mask)
    client._mt5 = stub
    assert client.order_check(
        symbol="EURUSD",
        side="BUY",
        volume_lots=Decimal("0.10"),
        price=Decimal("1.10809"),
        stop_loss=Decimal("1.10659"),
        take_profit=Decimal("1.11109"),
    )
    assert stub.last_req is not None
    assert stub.last_req["type_filling"] == expected_filling


def test_account_financials_and_order_send_expose_login_and_position_ticket() -> None:
    client = RealMT5Client(MT5GatewaySettings(_env_file=None))  # type: ignore[call-arg]
    client._mt5 = _StubMT5(2)
    fin = client.get_account_financials()
    assert fin.account_login == 99887766
    res = client.order_send(
        symbol="EURUSD",
        side="BUY",
        volume_lots=Decimal("0.10"),
        price=Decimal("1.10809"),
        stop_loss=Decimal("1.10659"),
        take_profit=Decimal("1.11109"),
        magic=20261229,
        comment="AIFX:test",
    )
    assert res.order_ticket == "445566"
    assert res.position_ticket == "445566"
