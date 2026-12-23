import numpy as np
import pandas as pd

from .indicators import atr, bollinger_bands
from .validation import validate_ohlc


class VolatilityAnalyzer:
    """ATR, Bollinger Band Width, historical volatility and classification."""

    def __init__(self, atr_period=14, bb_period=20, hv_period=20, baseline_window=100,
                 low_ratio=0.75, high_ratio=1.5):
        self.atr_period, self.bb_period = atr_period, bb_period
        self.hv_period, self.baseline_window = hv_period, baseline_window
        self.low_ratio, self.high_ratio = low_ratio, high_ratio

    def analyze(self, data: pd.DataFrame) -> dict:
        df = validate_ohlc(data)
        required = self.hv_period + self.baseline_window + 1
        if len(df) < required:
            return {"status": "insufficient_data", "required_candles": required,
                    "available_candles": len(df)}
        close = df["close"]
        atr_v = atr(df["high"], df["low"], close, self.atr_period).iloc[-1]
        bb = bollinger_bands(close, self.bb_period).iloc[-1]
        bbw = (bb["upper"] - bb["lower"]) / bb["middle"] * 100
        hv_series = np.log(close / close.shift(1)).rolling(self.hv_period).std(ddof=1) * 100
        hv_series = hv_series.dropna()
        hv = hv_series.iloc[-1]
        baseline = hv_series.iloc[-(self.baseline_window + 1):-1].median()

        if baseline <= 0 or np.isnan(baseline):
            classification = "unavailable"
        elif hv < self.low_ratio * baseline:
            classification = "low"
        elif hv > self.high_ratio * baseline:
            classification = "high"
        else:
            classification = "normal"
        return {"status": "success", "classification": classification,
                "measurements": {"atr": float(atr_v),
                                 "atr_percentage": float(atr_v / close.iloc[-1] * 100),
                                 "bollinger_band_width": float(bbw),
                                 "historical_volatility": float(hv),
                                 "baseline_volatility": float(baseline)}}

