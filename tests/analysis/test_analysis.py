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


def test_trend_strong_bullish_and_bearish():
    up = TrendAnalyzer().analyze(make(np.linspace(1.05, 1.10, 300)))
    assert (up["trend"], up["strength"]) == ("bullish", "strong")
    down = TrendAnalyzer().analyze(make(np.linspace(1.10, 1.05, 300)))
    assert (down["trend"], down["strength"]) == ("bearish", "strong")


def test_trend_insufficient_and_invalid():
    assert TrendAnalyzer().analyze(make(np.linspace(1, 1.1, 50)))["status"] == "insufficient_data"
    with pytest.raises(ValueError):
        TrendAnalyzer().analyze(pd.DataFrame({"high": [1]}))
    bad = make(np.linspace(1, 1.1, 300)); bad.loc[3, "close"] = np.nan
    with pytest.raises(ValueError):
        TrendAnalyzer().analyze(bad)


def test_volatility_normal_and_high():
    assert VolatilityAnalyzer().analyze(noisy())["classification"] == "normal"
    rng = np.random.default_rng(2)
    sigma = np.r_[np.full(250, 0.0002), np.full(50, 0.003)]
    d = make(1.1 + np.cumsum(rng.normal(0, 1, 300) * sigma))
    assert VolatilityAnalyzer().analyze(d)["classification"] == "high"


def test_volatility_errors():
    assert VolatilityAnalyzer().analyze(make(np.linspace(1, 1.1, 20)))["status"] == "insufficient_data"
    bad = make(np.linspace(1, 1.1, 300)); bad.loc[5, "high"] = 0.5
    with pytest.raises(ValueError):
        VolatilityAnalyzer().analyze(bad)
    flat = VolatilityAnalyzer().analyze(make(np.full(300, 1.1)))
    assert flat["classification"] == "unavailable"


def test_market_conditions():
    res = MarketConditionsAnalyzer().analyze(make(np.linspace(1.05, 1.10, 300)))
    assert res["status"] == "success" and res["market_direction"] == "bullish"
    assert res["market_condition"] in {"strong_bullish", "unstable"}
    short = MarketConditionsAnalyzer().analyze(make(np.linspace(1, 1.1, 50)))
    assert short["status"] == "insufficient_data" and short["failed_component"] == "trend"

