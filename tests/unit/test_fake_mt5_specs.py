"""Unit tests for FakeMT5Client symbol specs and account financials."""

from __future__ import annotations

import pytest

from services.mt5_gateway.fake_client import FakeMT5Client


@pytest.mark.unit
def test_fake_mt5_client_symbol_specs_and_financials() -> None:
    client = FakeMT5Client()
    eu = client.get_symbol_spec("EURUSD")
    uj = client.get_symbol_spec("USDJPY")
    assert eu is not None and eu.digits == 5
    assert uj is not None and uj.digits == 3
    assert client.get_symbol_spec("UNKNOWN") is None
    fin = client.get_account_financials()
    assert fin.balance == fin.equity
    assert fin.leverage == 30
