import numpy as np
import pandas as pd
import pytest

from app.analysis import (
    MarketConditionsAnalyzer,
    TrendAnalyzer,
    VolatilityAnalyzer,
    atr,
    bollinger_bands,
    ema,
    macd,
    rsi,
    sma,
)
from app.analysis.validation import validate_ohlc


def make(prices: np.ndarray | list[float], spread: float = 0.001) -> pd.DataFrame:
    p = np.asarray(prices, dtype=float)
    return pd.DataFrame({"close": p, "high": p + spread, "low": p - spread})


def noisy(n: int = 300, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return make(1.1 + np.cumsum(rng.normal(0, 0.0005, n)))


# ---------------------------------------------------------------------------
# Validation tests
# ---------------------------------------------------------------------------


def test_validate_ohlc_rejects_empty_and_oversized() -> None:
    empty = pd.DataFrame(columns=["high", "low", "close"])
    with pytest.raises(ValueError, match="empty"):
        validate_ohlc(empty)

    with pytest.raises(ValueError, match="max_rows"):
        validate_ohlc(make(np.linspace(1.05, 1.10, 10)), max_rows=5)

    with pytest.raises(ValueError, match="max_rows"):
        validate_ohlc(make(np.linspace(1.05, 1.10, 10)), max_rows=0)

    with pytest.raises(ValueError, match="max_rows"):
        validate_ohlc(make(np.linspace(1.05, 1.10, 10)), max_rows=True)

    bool_df = pd.DataFrame({"high": [True, True], "low": [True, True], "close": [True, True]})
    with pytest.raises(ValueError, match="invalid numbers"):
        validate_ohlc(bool_df)

    obj_bool_df = pd.DataFrame(
        {"high": [1.1, True], "low": [1.0, 1.0], "close": [1.05, 1.05]}, dtype=object
    )
    with pytest.raises(ValueError, match="invalid numbers"):
        validate_ohlc(obj_bool_df)


def test_validate_ohlc_enforces_close_and_open_bounds() -> None:
    df_bad_close_high = make([1.10, 1.11, 1.12])
    df_bad_close_high.loc[1, "close"] = df_bad_close_high.loc[1, "high"] + 0.01
    with pytest.raises(ValueError, match="Close must be within"):
        validate_ohlc(df_bad_close_high)

    df_bad_close_low = make([1.10, 1.11, 1.12])
    df_bad_close_low.loc[1, "close"] = df_bad_close_low.loc[1, "low"] - 0.01
    with pytest.raises(ValueError, match="Close must be within"):
        validate_ohlc(df_bad_close_low)

    df_with_valid_open = make([1.10, 1.11, 1.12])
    df_with_valid_open["open"] = [1.10, 1.11, 1.12]
    validated = validate_ohlc(df_with_valid_open)
    assert list(validated.columns) == ["high", "low", "close"]

    df_bad_open = df_with_valid_open.copy()
    df_bad_open.loc[0, "open"] = df_bad_open.loc[0, "high"] + 0.05
    with pytest.raises(ValueError, match="Open must be within"):
        validate_ohlc(df_bad_open)


def test_validate_ohlc_optional_timestamps() -> None:
    ts = pd.date_range("2026-01-01", periods=5, freq="h", tz="UTC")
    df_col = make([1.10, 1.11, 1.12, 1.13, 1.14])
    df_col["timestamp"] = ts
    assert len(validate_ohlc(df_col)) == 5

    df_dup = df_col.copy()
    df_dup.loc[2, "timestamp"] = df_dup.loc[1, "timestamp"]
    with pytest.raises(ValueError, match="duplicate"):
        validate_ohlc(df_dup)

    df_unsorted = df_col.iloc[[0, 2, 1, 3, 4]].reset_index(drop=True)
    with pytest.raises(ValueError, match="monotonically increasing"):
        validate_ohlc(df_unsorted)

    df_idx = make([1.10, 1.11, 1.12, 1.13, 1.14])
    df_idx.index = ts
    assert len(validate_ohlc(df_idx)) == 5

    df_bad_idx = df_idx.iloc[[0, 1, 1, 3, 4]]
    with pytest.raises(ValueError, match="duplicate"):
        validate_ohlc(df_bad_idx)


# ---------------------------------------------------------------------------
# Indicator tests
# ---------------------------------------------------------------------------


def test_sma_ema_basic() -> None:
    s = pd.Series([1.0, 2, 3, 4, 5])
    assert sma(s, 3).iloc[-1] == 4
    assert ema(s, 3).iloc[-1] == pytest.approx(4.0625)


def test_rsi_bounds_extremes_and_flat_series() -> None:
    assert rsi(pd.Series(np.arange(1.0, 50))).iloc[-1] == 100.0
    assert rsi(pd.Series(np.arange(50.0, 1.0, -1.0))).iloc[-1] == 0.0
    flat_rsi = rsi(pd.Series(np.full(50, 1.1000)), period=14)
    assert flat_rsi.iloc[-1] == 50.0
    assert not np.isnan(flat_rsi.iloc[-1])

    r = rsi(noisy().close).dropna()
    assert ((r >= 0) & (r <= 100)).all()


def test_macd_bollinger_atr() -> None:
    d = noisy()
    assert set(macd(d.close).columns) == {"macd", "signal", "histogram"}
    bb = bollinger_bands(d.close).dropna()
    assert (bb.upper >= bb.middle).all() and (bb.middle >= bb.lower).all()
    bb_sample = bollinger_bands(d.close, ddof=1).dropna()
    assert (bb_sample.upper >= bb.upper).all()
    assert atr(d.high, d.low, d.close).iloc[-1] > 0


def test_indicators_period_validation_and_empty_inputs() -> None:
    empty = pd.Series(dtype=float)
    assert sma(empty, 5).empty
    assert ema(empty, 5).empty
    assert rsi(empty, 14).empty
    assert macd(empty).empty and list(macd(empty).columns) == ["macd", "signal", "histogram"]
    assert bollinger_bands(empty).empty and list(bollinger_bands(empty).columns) == [
        "middle",
        "upper",
        "lower",
    ]
    assert atr(empty, empty, empty, 14).empty

    s = pd.Series([1.0, 2.0, 3.0])
    for bad_period in (0, -5, True):
        with pytest.raises(ValueError):
            sma(s, bad_period)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            ema(s, bad_period)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            rsi(s, bad_period)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            bollinger_bands(s, bad_period)  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            atr(s, s, s, bad_period)  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        macd(s, fast=26, slow=12)
    with pytest.raises(ValueError):
        macd(s, fast=0, slow=26)
    with pytest.raises(ValueError):
        bollinger_bands(s, period=2, std_dev=0)


# ---------------------------------------------------------------------------
# Trend, Volatility, and Market Conditions tests
# ---------------------------------------------------------------------------


def test_trend_strong_bullish_and_bearish() -> None:
    up = TrendAnalyzer().analyze(make(np.linspace(1.05, 1.10, 300)))
    assert (up["trend"], up["strength"]) == ("bullish", "strong")
    down = TrendAnalyzer().analyze(make(np.linspace(1.10, 1.05, 300)))
    assert (down["trend"], down["strength"]) == ("bearish", "strong")


def test_trend_flat_series_is_sideways_weak() -> None:
    flat = TrendAnalyzer().analyze(make(np.full(300, 1.1000)))
    assert flat["status"] == "success"
    assert (flat["trend"], flat["strength"]) == ("sideways", "weak")
    assert flat["scores"] == {"bullish": 0, "bearish": 0}


def test_trend_insufficient_and_invalid() -> None:
    assert TrendAnalyzer().analyze(make(np.linspace(1, 1.1, 50)))["status"] == "insufficient_data"
    with pytest.raises(ValueError):
        TrendAnalyzer().analyze(pd.DataFrame({"high": [1]}))
    bad = make(np.linspace(1, 1.1, 300))
    bad.loc[3, "close"] = np.nan
    with pytest.raises(ValueError):
        TrendAnalyzer().analyze(bad)


def test_volatility_normal_and_high() -> None:
    assert VolatilityAnalyzer().analyze(noisy())["classification"] == "normal"
    rng = np.random.default_rng(2)
    sigma = np.r_[np.full(250, 0.0002), np.full(50, 0.003)]
    d = make(1.1 + np.cumsum(rng.normal(0, 1, 300) * sigma))
    assert VolatilityAnalyzer().analyze(d)["classification"] == "high"


def test_volatility_errors() -> None:
    short = VolatilityAnalyzer().analyze(make(np.linspace(1, 1.1, 20)))
    assert short["status"] == "insufficient_data"
    bad = make(np.linspace(1, 1.1, 300))
    bad.loc[5, "high"] = 0.5
    with pytest.raises(ValueError):
        VolatilityAnalyzer().analyze(bad)
    flat = VolatilityAnalyzer().analyze(make(np.full(300, 1.1)))
    assert flat["classification"] == "unavailable"


def test_market_conditions() -> None:
    res = MarketConditionsAnalyzer().analyze(make(np.linspace(1.05, 1.10, 300)))
    assert res["status"] == "success" and res["market_direction"] == "bullish"
    assert res["market_condition"] in {"strong_bullish", "unstable"}
    short = MarketConditionsAnalyzer().analyze(make(np.linspace(1, 1.1, 50)))
    assert short["status"] == "insufficient_data" and short["failed_component"] == "trend"


def test_market_conditions_handles_unavailable_volatility() -> None:
    flat_res = MarketConditionsAnalyzer().analyze(make(np.full(300, 1.1000)))
    assert flat_res["status"] == "unavailable"
    assert flat_res["market_condition"] == "unavailable"
    assert flat_res["volatility"] == "unavailable"

    class _StubTrend(TrendAnalyzer):
        def analyze(self, data: pd.DataFrame) -> dict[str, object]:
            return {
                "status": "success",
                "trend": "bullish",
                "strength": "strong",
                "scores": {"bullish": 4, "bearish": 0},
            }

    class _StubUnavailableVol(VolatilityAnalyzer):
        def analyze(self, data: pd.DataFrame) -> dict[str, object]:
            return {
                "status": "success",
                "classification": "unavailable",
                "measurements": {},
            }

    res = MarketConditionsAnalyzer(
        trend_analyzer=_StubTrend(),
        volatility_analyzer=_StubUnavailableVol(),
    ).analyze(make(np.linspace(1.05, 1.10, 300)))
    assert res["status"] == "unavailable"
    assert res["market_condition"] == "unavailable"
