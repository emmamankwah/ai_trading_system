import numpy as np
import pandas as pd
import pytest

from app.analysis import (MarketConditionsAnalyzer, TrendAnalyzer, VolatilityAnalyzer,
                          atr, bollinger_bands, ema, macd, rsi, sma)


def make(prices, spread=0.001):
    p = np.asarray(prices, dtype=float)
    return pd.DataFrame({"close": p, "high": p + spread, "low": p - spread})


def noisy(n=300, seed=1):
    rng = np.random.default_rng(seed)
    return make(1.1 + np.cumsum(rng.normal(0, 0.0005, n)))


def test_sma_ema_basic():
    s = pd.Series([1.0, 2, 3, 4, 5])
    assert sma(s, 3).iloc[-1] == 4
    assert ema(s, 3).iloc[-1] == pytest.approx(4.0625)


def test_rsi_bounds_and_extremes():
    assert rsi(pd.Series(np.arange(1.0, 50))).iloc[-1] == 100
    r = rsi(noisy().close).dropna()
    assert ((r >= 0) & (r <= 100)).all()


def test_macd_bollinger_atr():
    d = noisy()
    assert set(macd(d.close).columns) == {"macd", "signal", "histogram"}
    bb = bollinger_bands(d.close).dropna()
    assert (bb.upper >= bb.middle).all() and (bb.middle >= bb.lower).all()
    assert atr(d.high, d.low, d.close).iloc[-1] > 0

