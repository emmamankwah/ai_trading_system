"""Technical indicator calculations. No trading decisions are made here.

Smoothing & standard-deviation conventions:
- ``ema`` and ``macd`` use exponential weighting ``adjust=False`` with
  ``min_periods=period``.
- ``rsi`` and ``atr`` use Wilder smoothing via
  ``ewm(alpha=1 / period, adjust=False, min_periods=period)``.
- ``bollinger_bands`` defaults to population standard deviation (``ddof=0``),
  the standard Bollinger Bands definition; callers may override ``ddof=1`` if
  sample standard deviation is desired.
"""

import numpy as np
import pandas as pd


def _validate_positive_period(period: int, name: str = "period") -> None:
    """Ensure indicator period is a strictly positive integer (not bool)."""
    if isinstance(period, bool) or not isinstance(period, int) or period <= 0:
        raise ValueError(f"{name} must be a positive integer")


def sma(series: pd.Series, period: int) -> pd.Series:
    """Simple Moving Average over ``period`` bars."""
    _validate_positive_period(period)
    if series.empty:
        return pd.Series(dtype=float, index=series.index)
    return series.rolling(window=period, min_periods=period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    """Exponential Moving Average (``adjust=False``) over ``period`` bars."""
    _validate_positive_period(period)
    if series.empty:
        return pd.Series(dtype=float, index=series.index)
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Wilder Relative Strength Index using ``ewm(alpha=1/period, adjust=False)``.

    Edge cases after warm-up:
    - Flat series (``avg_gain == 0`` and ``avg_loss == 0``): returns ``50.0``.
    - Zero loss with positive gain: returns ``100.0``.
    - Zero gain with positive loss: returns ``0.0``.
    """
    _validate_positive_period(period)
    if series.empty:
        return pd.Series(dtype=float, index=series.index)

    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()

    with np.errstate(divide="ignore", invalid="ignore"):
        rs = avg_gain / avg_loss
        out = 100.0 - 100.0 / (1.0 + rs)

    out[(avg_gain == 0) & (avg_loss == 0)] = 50.0
    out[(avg_loss == 0) & (avg_gain > 0)] = 100.0
    out[(avg_gain == 0) & (avg_loss > 0)] = 0.0
    return out


def macd(
    series: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    """Moving Average Convergence Divergence (EMA-based, ``adjust=False``)."""
    _validate_positive_period(fast, "fast")
    _validate_positive_period(slow, "slow")
    _validate_positive_period(signal, "signal")
    if fast >= slow:
        raise ValueError("fast period must be strictly less than slow period")
    if series.empty:
        return pd.DataFrame(
            {
                "macd": pd.Series(dtype=float, index=series.index),
                "signal": pd.Series(dtype=float, index=series.index),
                "histogram": pd.Series(dtype=float, index=series.index),
            }
        )

    line = ema(series, fast) - ema(series, slow)
    sig = line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    return pd.DataFrame({"macd": line, "signal": sig, "histogram": line - sig})


def bollinger_bands(
    series: pd.Series,
    period: int = 20,
    std_dev: float = 2.0,
    ddof: int = 0,
) -> pd.DataFrame:
    """Bollinger Bands using SMA middle band and rolling std (default ``ddof=0``)."""
    _validate_positive_period(period)
    if isinstance(std_dev, bool) or std_dev <= 0 or not np.isfinite(std_dev):
        raise ValueError("std_dev must be a finite positive number")
    if isinstance(ddof, bool) or ddof not in (0, 1):
        raise ValueError("ddof must be 0 or 1")
    if series.empty:
        return pd.DataFrame(
            {
                "middle": pd.Series(dtype=float, index=series.index),
                "upper": pd.Series(dtype=float, index=series.index),
                "lower": pd.Series(dtype=float, index=series.index),
            }
        )

    middle = sma(series, period)
    std = series.rolling(window=period, min_periods=period).std(ddof=ddof)
    return pd.DataFrame(
        {
            "middle": middle,
            "upper": middle + std_dev * std,
            "lower": middle - std_dev * std,
        }
    )


def atr(
    high: pd.Series,
    low: pd.Series,
    close: pd.Series,
    period: int = 14,
) -> pd.Series:
    """Wilder Average True Range using ``ewm(alpha=1/period, adjust=False)``."""
    _validate_positive_period(period)
    if not (len(high) == len(low) == len(close)):
        raise ValueError("high, low, and close series must have the same length")
    if close.empty:
        return pd.Series(dtype=float, index=close.index)

    prev = close.shift(1)
    tr = pd.concat(
        [high - low, (high - prev).abs(), (low - prev).abs()],
        axis=1,
    ).max(axis=1)
    tr.iloc[0] = high.iloc[0] - low.iloc[0]
    return tr.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
