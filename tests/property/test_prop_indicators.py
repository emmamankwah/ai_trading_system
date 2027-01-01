"""Property invariants for technical indicators across seeded random price paths."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.analysis.indicators import atr, bollinger_bands, ema, macd, rsi, sma


@pytest.mark.parametrize("seed", [7, 42, 99, 123, 2026])
def test_indicator_bounds_and_ordering(seed: int) -> None:
    rng = np.random.default_rng(seed)
    returns = rng.normal(0.0, 0.0015, size=240)
    close = pd.Series(1.1000 * np.exp(np.cumsum(returns)))
    spread = np.abs(rng.normal(0.0004, 0.0001, size=240))
    high = close + spread
    low = close - spread

    rsi_vals = rsi(close, 14).dropna()
    assert ((rsi_vals >= 0.0) & (rsi_vals <= 100.0)).all()

    atr_vals = atr(high, low, close, 14).dropna()
    assert (atr_vals >= 0.0).all()

    bb = bollinger_bands(close, period=20, std_dev=2.0).dropna()
    assert (bb["upper"] >= bb["middle"]).all()
    assert (bb["middle"] >= bb["lower"]).all()

    macd_df = macd(close).dropna()
    np.testing.assert_allclose(
        macd_df["histogram"].to_numpy(),
        (macd_df["macd"] - macd_df["signal"]).to_numpy(),
        atol=1e-12,
    )

    assert sma(close, 10).dropna().min() >= close.min() - 1e-12
    assert ema(close, 10).dropna().max() <= close.max() + 1e-12


def test_constant_series_produces_neutral_rsi_and_zero_atr() -> None:
    const = pd.Series([1.1050] * 60)
    assert (rsi(const, 14).dropna() == 50.0).all()
    assert (atr(const, const, const, 14).dropna() == 0.0).all()
    bb = bollinger_bands(const, 20).dropna()
    np.testing.assert_allclose(bb["upper"], bb["lower"], atol=1e-12)
