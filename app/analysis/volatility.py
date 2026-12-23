"""Volatility measurement and regime classification. No trading decisions are made here."""

from typing import Any

import numpy as np
import pandas as pd

from .indicators import atr, bollinger_bands
from .validation import validate_ohlc


class VolatilityAnalyzer:
    """Computes ATR, Bollinger Band Width, historical volatility, and classification.

    Historical volatility uses sample standard deviation (``ddof=1``) of rolling
    logarithmic returns, compared against the rolling median baseline.
    Bollinger Band Width uses ``bollinger_bands`` (default ``ddof=0``).
    """

    def __init__(
        self,
        atr_period: int = 14,
        bb_period: int = 20,
        hv_period: int = 20,
        baseline_window: int = 100,
        low_ratio: float = 0.75,
        high_ratio: float = 1.5,
    ) -> None:
        for name, value in (
            ("atr_period", atr_period),
            ("bb_period", bb_period),
            ("baseline_window", baseline_window),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if isinstance(hv_period, bool) or not isinstance(hv_period, int) or hv_period < 2:
            raise ValueError("hv_period must be an integer >= 2")
        for name, ratio in (("low_ratio", low_ratio), ("high_ratio", high_ratio)):
            if (
                isinstance(ratio, bool)
                or not isinstance(ratio, (int, float))
                or not np.isfinite(ratio)
            ):
                raise ValueError(f"{name} must be a finite number")
        if low_ratio <= 0 or high_ratio <= low_ratio:
            raise ValueError("Expected 0 < low_ratio < high_ratio")

        self.atr_period = atr_period
        self.bb_period = bb_period
        self.hv_period = hv_period
        self.baseline_window = baseline_window
        self.low_ratio = low_ratio
        self.high_ratio = high_ratio

    def analyze(self, data: pd.DataFrame) -> dict[str, Any]:
        """Measure latest volatility indicators and classify the volatility regime."""
        df = validate_ohlc(data)
        required = max(
            self.hv_period + self.baseline_window + 1,
            self.atr_period,
            self.bb_period,
        )
        if len(df) < required:
            return {
                "status": "insufficient_data",
                "required_candles": required,
                "available_candles": len(df),
            }

        close = df["close"]
        atr_v = float(atr(df["high"], df["low"], close, self.atr_period).iloc[-1])
        bb = bollinger_bands(close, self.bb_period).iloc[-1]
        bbw = float((bb["upper"] - bb["lower"]) / bb["middle"] * 100.0)
        hv_series = np.log(close / close.shift(1)).rolling(self.hv_period).std(ddof=1) * 100.0
        hv_series = hv_series.dropna()
        hv = float(hv_series.iloc[-1])
        baseline = float(hv_series.iloc[-(self.baseline_window + 1) : -1].median())

        if (
            baseline <= 0
            or not np.isfinite(baseline)
            or not np.isfinite(hv)
            or not np.isfinite(atr_v)
            or not np.isfinite(bbw)
        ):
            classification = "unavailable"
        elif hv < self.low_ratio * baseline:
            classification = "low"
        elif hv > self.high_ratio * baseline:
            classification = "high"
        else:
            classification = "normal"

        return {
            "status": "success",
            "classification": classification,
            "measurements": {
                "atr": atr_v,
                "atr_percentage": float(atr_v / float(close.iloc[-1]) * 100.0),
                "bollinger_band_width": bbw,
                "historical_volatility": hv,
                "baseline_volatility": baseline,
            },
        }
