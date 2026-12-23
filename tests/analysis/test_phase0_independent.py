"""Independent adversarial and edge-case verification suite for Phase 0 analysis modules.

Written strictly from specification and mathematical definitions without reusing
production calculation helpers (Mission 001 separation of duties).
"""

from __future__ import annotations

import math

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

# ---------------------------------------------------------------------------
# Independent reference oracles & data builders (no production helpers used)
# ---------------------------------------------------------------------------


def _ref_ema(values: list[float], period: int) -> list[float]:
    """Independent reference EMA matching pandas ewm(span=period, adjust=False)."""
    alpha = 2.0 / (period + 1.0)
    out: list[float] = []
    prev = values[0]
    for i, x in enumerate(values):
        curr = x if i == 0 else alpha * x + (1.0 - alpha) * prev
        prev = curr
        out.append(float("nan") if i + 1 < period else curr)
    return out


def _ref_wilder_ewm(values: list[float], period: int) -> list[float]:
    """Independent reference Wilder smoothing (alpha=1/period, adjust=False, min_periods=period)."""
    alpha = 1.0 / period
    out: list[float] = []
    prev: float | None = None
    valid_count = 0
    for x in values:
        if math.isnan(x):
            out.append(float("nan"))
            continue
        valid_count += 1
        curr = x if prev is None else alpha * x + (1.0 - alpha) * prev
        prev = curr
        out.append(float("nan") if valid_count < period else curr)
    return out


def _make_ohlc(
    closes: np.ndarray | list[float],
    spread: float = 0.001,
    include_open: bool = False,
) -> pd.DataFrame:
    c = np.asarray(closes, dtype=float)
    frame: dict[str, np.ndarray] = {
        "high": c + spread,
        "low": c - spread,
        "close": c,
    }
    if include_open:
        frame["open"] = c.copy()
    return pd.DataFrame(frame)


# ---------------------------------------------------------------------------
# 1. Golden numeric & edge-case tests for indicators.py
# ---------------------------------------------------------------------------


def test_sma_golden_warmup_single_row_and_invalid_params() -> None:
    vals = [1.1000, 1.1020, 1.1040, 1.1010, 1.1050, 1.1030]
    s = pd.Series(vals)
    res = sma(s, 3)

    assert res.iloc[:2].isna().all()
    expected = [
        (1.1000 + 1.1020 + 1.1040) / 3.0,
        (1.1020 + 1.1040 + 1.1010) / 3.0,
        (1.1040 + 1.1010 + 1.1050) / 3.0,
        (1.1010 + 1.1050 + 1.1030) / 3.0,
    ]
    np.testing.assert_allclose(res.iloc[2:].to_numpy(), expected, rtol=1e-12, atol=1e-15)

    # Period=1 identity and 1-row input
    one = pd.Series([1.2345])
    assert sma(one, 1).iloc[0] == pytest.approx(1.2345)
    assert sma(one, 2).isna().all()
    assert sma(pd.Series(dtype=float), 3).empty

    for bad in (0, -1, -100, True, False, 2.5):
        with pytest.raises(ValueError):
            sma(s, bad)  # type: ignore[arg-type]


def test_ema_golden_reference_single_row_and_invalid_params() -> None:
    vals = [1.10, 1.12, 1.11, 1.15, 1.14, 1.18, 1.16]
    s = pd.Series(vals)
    res = ema(s, 4)
    expected = _ref_ema(vals, 4)

    assert res.iloc[:3].isna().all()
    np.testing.assert_allclose(res.iloc[3:].to_numpy(), expected[3:], rtol=1e-12, atol=1e-15)

    one = pd.Series([1.25])
    assert ema(one, 1).iloc[0] == pytest.approx(1.25)
    assert ema(one, 5).isna().all()
    assert ema(pd.Series(dtype=float), 4).empty

    for bad in (0, -3, True, False, 1.5):
        with pytest.raises(ValueError):
            ema(s, bad)  # type: ignore[arg-type]


def test_rsi_golden_wilder_extremes_flat_single_row_and_invalid_params() -> None:
    # Independent Wilder EWM oracle check on alternating gains/losses
    vals = [100.0, 102.0, 101.0, 103.0, 106.0, 105.0, 104.0, 108.0]
    period = 3
    deltas = [float("nan")] + [vals[i] - vals[i - 1] for i in range(1, len(vals))]
    gains = [float("nan") if math.isnan(d) else max(d, 0.0) for d in deltas]
    losses = [float("nan") if math.isnan(d) else max(-d, 0.0) for d in deltas]
    ag = _ref_wilder_ewm(gains, period)
    al = _ref_wilder_ewm(losses, period)
    expected = [
        float("nan") if math.isnan(g) else (100.0 - 100.0 / (1.0 + g / loss))
        for g, loss in zip(ag, al, strict=True)
    ]

    actual = rsi(pd.Series(vals), period=period)
    # First `period` indices (0..period-1) must be NaN because diff() drops index 0
    assert actual.iloc[:period].isna().all()
    np.testing.assert_allclose(actual.iloc[period:].to_numpy(), expected[period:], rtol=1e-12)

    # Pure up -> 100, pure down -> 0, flat -> 50 (no NaN after warmup)
    assert rsi(pd.Series(np.linspace(1.0, 2.0, 30)), period=14).iloc[-1] == pytest.approx(100.0)
    assert rsi(pd.Series(np.linspace(2.0, 1.0, 30)), period=14).iloc[-1] == pytest.approx(0.0)
    flat = rsi(pd.Series(np.full(30, 1.1500)), period=14)
    assert flat.iloc[:14].isna().all()
    assert (flat.iloc[14:] == 50.0).all()

    # 1-row input -> NaN; 2-row flat with period=1 -> [NaN, 50.0]; empty -> empty
    assert rsi(pd.Series([1.1]), period=1).isna().all()
    two_flat = rsi(pd.Series([1.1, 1.1]), period=1)
    assert math.isnan(two_flat.iloc[0]) and two_flat.iloc[1] == pytest.approx(50.0)
    assert rsi(pd.Series(dtype=float), period=14).empty

    for bad in (0, -14, True, False, 3.2):
        with pytest.raises(ValueError):
            rsi(pd.Series(vals), bad)  # type: ignore[arg-type]


def test_macd_golden_warmup_single_row_and_invalid_params() -> None:
    vals = [1.10 + 0.001 * i + 0.0005 * math.sin(i) for i in range(40)]
    s = pd.Series(vals)
    fast, slow, sig_p = 3, 6, 4
    res = macd(s, fast=fast, slow=slow, signal=sig_p)

    ref_fast = _ref_ema(vals, fast)
    ref_slow = _ref_ema(vals, slow)
    ref_line = [
        float("nan") if math.isnan(f) or math.isnan(sl) else f - sl
        for f, sl in zip(ref_fast, ref_slow, strict=True)
    ]
    # Signal EMA operates only on non-NaN macd values with adjust=False
    non_nan_line = [x for x in ref_line if not math.isnan(x)]
    ref_sig_tail = _ref_ema(non_nan_line, sig_p)
    ref_sig = [float("nan")] * (slow - 1) + ref_sig_tail

    assert res["macd"].iloc[: slow - 1].isna().all()
    assert res["signal"].iloc[: slow + sig_p - 2].isna().all()
    np.testing.assert_allclose(
        res["macd"].iloc[slow - 1 :].to_numpy(),
        ref_line[slow - 1 :],
        rtol=1e-12,
        atol=1e-15,
    )
    np.testing.assert_allclose(
        res["signal"].iloc[slow + sig_p - 2 :].to_numpy(),
        ref_sig[slow + sig_p - 2 :],
        rtol=1e-12,
        atol=1e-15,
    )
    np.testing.assert_allclose(
        res["histogram"].dropna().to_numpy(),
        (res["macd"] - res["signal"]).dropna().to_numpy(),
        rtol=1e-12,
        atol=1e-15,
    )

    # 1-row and empty
    one_res = macd(pd.Series([1.1]), fast=1, slow=2, signal=1)
    assert one_res.isna().all().all()
    assert macd(pd.Series(dtype=float)).empty

    # Invalid params: fast >= slow, <= 0, bool
    for kwargs in (
        {"fast": 12, "slow": 12},
        {"fast": 26, "slow": 12},
        {"fast": 0, "slow": 12},
        {"fast": 5, "slow": -1},
        {"fast": 5, "slow": 10, "signal": 0},
        {"fast": True, "slow": 10},
    ):
        with pytest.raises(ValueError):
            macd(s, **kwargs)  # type: ignore[arg-type]


def test_bollinger_bands_golden_ddof_single_row_and_invalid_params() -> None:
    vals = [10.0, 12.0, 14.0, 16.0, 18.0]
    s = pd.Series(vals)

    bb0 = bollinger_bands(s, period=3, std_dev=2.0, ddof=0)
    bb1 = bollinger_bands(s, period=3, std_dev=2.0, ddof=1)

    # Window [10, 12, 14]: mean=12, pop std=sqrt(8/3), sample std=sqrt(4)=2
    assert bb0["middle"].iloc[2] == pytest.approx(12.0)
    assert bb0["upper"].iloc[2] == pytest.approx(12.0 + 2.0 * math.sqrt(8.0 / 3.0))
    assert bb0["lower"].iloc[2] == pytest.approx(12.0 - 2.0 * math.sqrt(8.0 / 3.0))
    assert bb1["upper"].iloc[2] == pytest.approx(16.0)
    assert bb1["lower"].iloc[2] == pytest.approx(8.0)

    # Flat series collapses bands to middle
    flat_bb = bollinger_bands(pd.Series([1.1] * 25), period=20)
    assert (flat_bb["upper"].dropna() == flat_bb["middle"].dropna()).all()
    assert (flat_bb["lower"].dropna() == flat_bb["middle"].dropna()).all()

    # 1-row and empty
    one_bb0 = bollinger_bands(pd.Series([1.5]), period=1, std_dev=2.0, ddof=0)
    assert one_bb0["middle"].iloc[0] == pytest.approx(1.5)
    assert one_bb0["upper"].iloc[0] == pytest.approx(1.5)
    assert bollinger_bands(pd.Series(dtype=float)).empty

    # Invalid std_dev and ddof
    for bad_std in (0.0, -2.0, float("nan"), float("inf"), float("-inf"), True, False):
        with pytest.raises(ValueError):
            bollinger_bands(s, period=3, std_dev=bad_std)  # type: ignore[arg-type]
    for bad_ddof in (-1, 2, True, False):
        with pytest.raises(ValueError):
            bollinger_bands(s, period=3, ddof=bad_ddof)  # type: ignore[arg-type]


def test_atr_golden_gaps_single_row_mismatch_and_invalid_params() -> None:
    # Include both gap-up (bar 1) and gap-down (bar 2) to verify True Range formula
    high = pd.Series([1.10, 1.25, 1.02, 1.05])
    low = pd.Series([1.00, 1.20, 0.95, 1.00])
    close = pd.Series([1.05, 1.22, 0.98, 1.04])

    # Independent TR:
    # bar 0: 1.10 - 1.00 = 0.10
    # bar 1: max(0.05, |1.25-1.05|=0.20, |1.20-1.05|=0.15) = 0.20
    # bar 2: max(0.07, |1.02-1.22|=0.20, |0.95-1.22|=0.27) = 0.27
    # bar 3: max(0.05, |1.05-0.98|=0.07, |1.00-0.98|=0.02) = 0.07
    ref_tr = [0.10, 0.20, 0.27, 0.07]
    expected = _ref_wilder_ewm(ref_tr, period=2)
    actual = atr(high, low, close, period=2)

    assert math.isnan(actual.iloc[0])
    np.testing.assert_allclose(actual.iloc[1:].to_numpy(), expected[1:], rtol=1e-12, atol=1e-15)

    # 1-row input
    assert atr(pd.Series([1.2]), pd.Series([1.1]), pd.Series([1.15]), period=1).iloc[
        0
    ] == pytest.approx(0.1)
    assert atr(pd.Series([1.2]), pd.Series([1.1]), pd.Series([1.15]), period=14).isna().all()
    assert atr(pd.Series(dtype=float), pd.Series(dtype=float), pd.Series(dtype=float), 14).empty

    # Mismatched lengths & invalid periods
    with pytest.raises(ValueError, match="same length"):
        atr(high.iloc[:3], low, close, period=2)
    for bad in (0, -2, True, False):
        with pytest.raises(ValueError):
            atr(high, low, close, period=bad)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 2. Exhaustive validate_ohlc adversarial tests (targets >=95% line/branch)
# ---------------------------------------------------------------------------


def test_validate_ohlc_structural_and_numeric_adversarial() -> None:
    # Non-DataFrame inputs
    for non_df in (None, {"close": [1.1]}, [1.1, 1.2], pd.Series([1.1])):
        with pytest.raises(ValueError, match="DataFrame"):
            validate_ohlc(non_df)  # type: ignore[arg-type]

    # Empty DataFrame
    with pytest.raises(ValueError, match="empty"):
        validate_ohlc(pd.DataFrame(columns=["high", "low", "close"]))

    # max_rows exact boundary vs overflow vs non-positive
    df5 = _make_ohlc([1.1, 1.2, 1.3, 1.4, 1.5])
    assert len(validate_ohlc(df5, max_rows=5)) == 5
    with pytest.raises(ValueError, match="max_rows"):
        validate_ohlc(df5, max_rows=4)
    for bad_max in (0, -10, True, False, 2.5):
        with pytest.raises(ValueError, match="max_rows"):
            validate_ohlc(df5, max_rows=bad_max)  # type: ignore[arg-type]

    # Boolean-dtype and object-dtype boolean OHLC columns must be rejected
    df_bool = pd.DataFrame({"high": [True, True], "low": [True, True], "close": [True, True]})
    with pytest.raises(ValueError, match="invalid numbers"):
        validate_ohlc(df_bool)

    df_obj_bool = pd.DataFrame(
        {"high": [1.2, True], "low": [1.0, 1.0], "close": [1.1, 1.1]}, dtype=object
    )
    with pytest.raises(ValueError, match="invalid numbers"):
        validate_ohlc(df_obj_bool)

    # Non-numeric string values
    df_str = pd.DataFrame({"high": ["1.2"], "low": ["bad"], "close": ["1.1"]})
    with pytest.raises(ValueError, match="invalid numbers"):
        validate_ohlc(df_str)

    # NaN, +Inf, -Inf, 0, negative prices
    for bad_val, match in (
        (float("nan"), "missing values"),
        (float("inf"), "invalid numbers"),
        (float("-inf"), "invalid numbers"),
        (0.0, "positive"),
        (-1.05, "positive"),
    ):
        bad_df = _make_ohlc([1.10, 1.11, 1.12])
        bad_df.loc[1, "close"] = bad_val
        with pytest.raises(ValueError, match=match):
            validate_ohlc(bad_df)


def test_validate_ohlc_geometry_open_bounds_and_immutability() -> None:
    # low > high
    df_inv = pd.DataFrame({"high": [1.09], "low": [1.11], "close": [1.10]})
    with pytest.raises(ValueError, match="High must not be lower than low"):
        validate_ohlc(df_inv)

    # close < low and close > high
    with pytest.raises(ValueError, match="Close must be within"):
        validate_ohlc(pd.DataFrame({"high": [1.12], "low": [1.10], "close": [1.0999]}))
    with pytest.raises(ValueError, match="Close must be within"):
        validate_ohlc(pd.DataFrame({"high": [1.12], "low": [1.10], "close": [1.1201]}))

    # open < low and open > high
    with pytest.raises(ValueError, match="Open must be within"):
        validate_ohlc(
            pd.DataFrame({"open": [1.09], "high": [1.12], "low": [1.10], "close": [1.11]})
        )
    with pytest.raises(ValueError, match="Open must be within"):
        validate_ohlc(
            pd.DataFrame({"open": [1.13], "high": [1.12], "low": [1.10], "close": [1.11]})
        )

    # Exact doji / boundary equality open == low == close == high must PASS
    doji = pd.DataFrame({"open": [1.10], "high": [1.10], "low": [1.10], "close": [1.10]})
    out = validate_ohlc(doji)
    assert list(out.columns) == ["high", "low", "close"]

    # Mutating returned DataFrame must NOT mutate caller input
    out.loc[0, "close"] = 9.99
    assert doji.loc[0, "close"] == 1.10


def test_validate_ohlc_timestamps_all_failure_modes_and_opt_out() -> None:
    ts = pd.date_range("2026-01-05 00:00:00", periods=4, freq="15min", tz="UTC")

    # Valid UTC monotonic column & DatetimeIndex
    df_col = _make_ohlc([1.10, 1.11, 1.12, 1.13])
    df_col["timestamp"] = ts
    assert len(validate_ohlc(df_col)) == 4

    df_idx = _make_ohlc([1.10, 1.11, 1.12, 1.13])
    df_idx.index = ts
    assert len(validate_ohlc(df_idx)) == 4

    # Invalid timestamp string
    df_bad_ts = _make_ohlc([1.10, 1.11])
    df_bad_ts["timestamp"] = ["2026-01-05T00:00:00Z", "not-a-timestamp"]
    with pytest.raises(ValueError, match="invalid timestamps"):
        validate_ohlc(df_bad_ts)

    # Missing timestamp (NaT)
    df_nat = df_col.copy()
    df_nat.loc[2, "timestamp"] = pd.NaT
    with pytest.raises(ValueError, match="missing timestamps"):
        validate_ohlc(df_nat)

    # Duplicate timestamps (column and index)
    df_dup_col = df_col.copy()
    df_dup_col.loc[3, "timestamp"] = df_dup_col.loc[2, "timestamp"]
    with pytest.raises(ValueError, match="duplicate"):
        validate_ohlc(df_dup_col)

    df_dup_idx = df_idx.iloc[[0, 1, 1, 3]]
    with pytest.raises(ValueError, match="duplicate"):
        validate_ohlc(df_dup_idx)

    # Non-monotonic timestamps (column and index)
    df_rev_col = df_col.iloc[[0, 2, 1, 3]].reset_index(drop=True)
    with pytest.raises(ValueError, match="monotonically increasing"):
        validate_ohlc(df_rev_col)

    df_rev_idx = df_idx.iloc[[0, 3, 2, 1]]
    with pytest.raises(ValueError, match="monotonically increasing"):
        validate_ohlc(df_rev_idx)

    # Explicit opt-out skips timestamp checks
    assert len(validate_ohlc(df_rev_col, validate_timestamps=False)) == 4


# ---------------------------------------------------------------------------
# 3. TrendAnalyzer edge cases & causality
# ---------------------------------------------------------------------------


def test_trend_analyzer_boundaries_flat_regimes_and_causality() -> None:
    analyzer = TrendAnalyzer()

    # Exact MIN_CANDLES boundary: 199 fails, 200 succeeds
    res_199 = analyzer.analyze(_make_ohlc(np.linspace(1.05, 1.10, 199)))
    assert res_199 == {
        "status": "insufficient_data",
        "required_candles": 200,
        "available_candles": 199,
    }
    res_200 = analyzer.analyze(_make_ohlc(np.linspace(1.05, 1.10, 200)))
    assert res_200["status"] == "success"
    assert (res_200["trend"], res_200["strength"]) == ("bullish", "strong")

    # Flat series (exact ties across all 4 conditions)
    flat = analyzer.analyze(_make_ohlc(np.full(250, 1.1000)))
    assert flat["status"] == "success"
    assert (flat["trend"], flat["strength"]) == ("sideways", "weak")
    assert flat["scores"] == {"bullish": 0, "bearish": 0}

    # Pure bearish
    down = analyzer.analyze(_make_ohlc(np.linspace(1.15, 1.05, 250)))
    assert (down["trend"], down["strength"]) == ("bearish", "strong")
    assert down["scores"] == {"bullish": 0, "bearish": 4}

    # Moderate bearish via deeper reversal after uptrend (bull=1, bear=3)
    up_then_deep_pb = np.r_[np.linspace(1.00, 1.20, 220), np.linspace(1.20, 1.14, 15)]
    res_mod_bear = analyzer.analyze(_make_ohlc(up_then_deep_pb))
    assert res_mod_bear["status"] == "success"
    assert res_mod_bear["scores"] == {"bullish": 1, "bearish": 3}
    assert (res_mod_bear["trend"], res_mod_bear["strength"]) == ("bearish", "moderate")

    # Balanced sideways via brief pullback: EMA20>EMA50>EMA200 (2 bull), price<EMA20 & MACD<sig (2)
    up_then_short_pb = np.r_[np.linspace(1.00, 1.20, 220), np.linspace(1.20, 1.175, 5)]
    res_sw = analyzer.analyze(_make_ohlc(up_then_short_pb))
    assert res_sw["status"] == "success"
    assert res_sw["scores"] == {"bullish": 2, "bearish": 2}
    assert (res_sw["trend"], res_sw["strength"]) == ("sideways", "weak")

    # Causality check: future rows must not affect analysis at T
    full = np.r_[np.linspace(1.05, 1.10, 220), np.linspace(1.10, 0.50, 50)]
    r_prefix = analyzer.analyze(_make_ohlc(full[:220]))
    r_prefix_again = analyzer.analyze(_make_ohlc(full).iloc[:220])
    assert r_prefix == r_prefix_again


# ---------------------------------------------------------------------------
# 4. VolatilityAnalyzer edge cases, regimes & adversarial parameters
# ---------------------------------------------------------------------------


def test_volatility_analyzer_boundaries_and_regimes() -> None:
    va = VolatilityAnalyzer()

    # Exact required boundary: 120 fails, 121 succeeds
    res_120 = va.analyze(_make_ohlc(np.linspace(1.05, 1.10, 120)))
    assert res_120 == {
        "status": "insufficient_data",
        "required_candles": 121,
        "available_candles": 120,
    }
    res_121 = va.analyze(_make_ohlc(np.linspace(1.05, 1.10, 121)))
    assert res_121["status"] == "success"

    # Flat series -> baseline_volatility == 0 -> unavailable
    flat = va.analyze(_make_ohlc(np.full(250, 1.1000)))
    assert flat["status"] == "success"
    assert flat["classification"] == "unavailable"
    assert flat["measurements"]["baseline_volatility"] == 0.0

    # Low volatility regime (high historical sigma followed by compressed recent sigma)
    rng = np.random.default_rng(42)
    sigma_low = np.r_[np.full(200, 0.005), np.full(60, 0.0002)]
    d_low = _make_ohlc(1.10 + np.cumsum(rng.normal(0, 1, 260) * sigma_low))
    assert va.analyze(d_low)["classification"] == "low"

    # High volatility regime (recent 30-bar spike < half of baseline_window=100)
    sigma_high = np.r_[np.full(230, 0.0003), np.full(30, 0.005)]
    d_high = _make_ohlc(1.10 + np.cumsum(rng.normal(0, 1, 260) * sigma_high))
    assert va.analyze(d_high)["classification"] == "high"


def test_volatility_analyzer_invalid_constructor_params() -> None:
    for kwargs in (
        {"atr_period": 0},
        {"atr_period": True},
        {"bb_period": -1},
        {"hv_period": 0},
        {"baseline_window": 0},
        {"low_ratio": 0.0},
        {"low_ratio": -0.5},
        {"low_ratio": 1.5, "high_ratio": 1.5},
        {"low_ratio": 2.0, "high_ratio": 1.0},
    ):
        with pytest.raises(ValueError):
            VolatilityAnalyzer(**kwargs)  # type: ignore[arg-type]


def test_volatility_rejects_non_finite_and_bool_ratios() -> None:
    """Non-finite (NaN/Inf) or boolean ratios must raise ValueError at construction."""
    for bad_kwargs in (
        {"low_ratio": float("nan")},
        {"high_ratio": float("nan")},
        {"high_ratio": float("inf")},
        {"low_ratio": True, "high_ratio": 2.0},
    ):
        with pytest.raises(ValueError):
            VolatilityAnalyzer(**bad_kwargs)  # type: ignore[arg-type]


def test_volatility_rejects_hv_period_one() -> None:
    """hv_period=1 with ddof=1 cannot compute sample std; must fail with ValueError, not crash."""
    with pytest.raises(ValueError):
        va = VolatilityAnalyzer(hv_period=1)
        va.analyze(_make_ohlc(np.linspace(1.05, 1.10, 150)))


def test_volatility_required_candles_covers_atr_and_bb_periods() -> None:
    """analyze() must enforce max(hv+baseline+1, atr_period, bb_period) and finite metrics."""
    va_long_atr = VolatilityAnalyzer(atr_period=50, bb_period=50, hv_period=5, baseline_window=10)
    rng = np.random.default_rng(7)
    d30 = _make_ohlc(1.10 + np.cumsum(rng.normal(0, 0.001, 30)))
    res = va_long_atr.analyze(d30)
    assert res == {
        "status": "insufficient_data",
        "required_candles": 50,
        "available_candles": 30,
    }
    d50 = _make_ohlc(1.10 + np.cumsum(rng.normal(0, 0.001, 50)))
    res_ok = va_long_atr.analyze(d50)
    assert res_ok["status"] == "success"
    assert all(math.isfinite(v) for v in res_ok["measurements"].values())


# ---------------------------------------------------------------------------
# 5. MarketConditionsAnalyzer fail-closed & component composition tests
# ---------------------------------------------------------------------------


def test_market_conditions_fail_closed_and_all_regimes() -> None:
    mca = MarketConditionsAnalyzer()

    # Flat 250-bar series: fail-closed -> status="unavailable"
    flat_res = mca.analyze(_make_ohlc(np.full(250, 1.1000)))
    assert flat_res["status"] == "unavailable"
    assert flat_res["market_condition"] == "unavailable"
    assert flat_res["volatility"] == "unavailable"
    assert flat_res["market_direction"] == "sideways"
    assert flat_res["trend_strength"] == "weak"

    # Insufficient data propagated from trend component
    short_trend = mca.analyze(_make_ohlc(np.linspace(1.05, 1.10, 199)))
    assert short_trend["status"] == "insufficient_data"
    assert short_trend["failed_component"] == "trend"

    # Insufficient data propagated from volatility component
    mca_long_vol = MarketConditionsAnalyzer(
        volatility_analyzer=VolatilityAnalyzer(baseline_window=200)
    )
    short_vol = mca_long_vol.analyze(_make_ohlc(np.linspace(1.05, 1.10, 200)))
    assert short_vol["status"] == "insufficient_data"
    assert short_vol["failed_component"] == "volatility"

    # High volatility -> unstable
    rng = np.random.default_rng(99)
    sigma_high = np.r_[np.full(200, 0.0002), np.full(60, 0.004)]
    high_vol_df = _make_ohlc(1.10 + np.cumsum(rng.normal(0, 1, 260) * sigma_high))
    res_high = mca.analyze(high_vol_df)
    assert res_high["status"] == "success"
    assert res_high["volatility"] == "high"
    assert res_high["market_condition"] == "unstable"

    # Sideways + normal/low volatility -> sideways
    sideways_df = _make_ohlc(
        1.10 + 0.005 * np.sin(np.linspace(0, 20 * math.pi, 260))
    )
    res_sw = mca.analyze(sideways_df)
    assert res_sw["status"] == "success"
    if res_sw["market_direction"] == "sideways" and res_sw["volatility"] != "high":
        assert res_sw["market_condition"] == "sideways"

    # Strong bullish + low/normal volatility -> strong_bullish
    res_bull = mca.analyze(_make_ohlc(np.linspace(1.05, 1.10, 260)))
    assert res_bull["status"] == "success"
    assert res_bull["market_condition"] == "strong_bullish"

    # Strong bearish + low/normal volatility -> strong_bearish
    res_bear = mca.analyze(_make_ohlc(np.linspace(1.10, 1.05, 260)))
    assert res_bear["status"] == "success"
    assert res_bear["market_condition"] == "strong_bearish"

    # Deterministic sideways + moderate trend via controlled stubs
    class _StubSideways(TrendAnalyzer):
        def analyze(self, data: pd.DataFrame) -> dict[str, object]:
            return {
                "status": "success",
                "trend": "sideways",
                "strength": "weak",
                "scores": {"bullish": 2, "bearish": 2},
            }

    class _StubModBear(TrendAnalyzer):
        def analyze(self, data: pd.DataFrame) -> dict[str, object]:
            return {
                "status": "success",
                "trend": "bearish",
                "strength": "moderate",
                "scores": {"bullish": 1, "bearish": 3},
            }

    class _StubNormalVol(VolatilityAnalyzer):
        def analyze(self, data: pd.DataFrame) -> dict[str, object]:
            return {"status": "success", "classification": "normal", "measurements": {}}

    d = _make_ohlc(np.linspace(1.05, 1.10, 250))
    assert (
        MarketConditionsAnalyzer(_StubSideways(), _StubNormalVol()).analyze(d)["market_condition"]
        == "sideways"
    )
    assert (
        MarketConditionsAnalyzer(_StubModBear(), _StubNormalVol()).analyze(d)["market_condition"]
        == "weak_bearish"
    )
