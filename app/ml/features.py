"""Strict causal OHLCV feature specification for chronological ML (Trust Zone 2)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from app.analysis.indicators import atr, bollinger_bands, ema, macd, rsi
from app.domain.market import CandleEvent

FEATURE_NAMES: tuple[str, ...] = (
    "ret_1",
    "ret_3",
    "ret_6",
    "ret_12",
    "ema_20_50_diff",
    "close_ema_200_diff",
    "rsi_14_norm",
    "macd_hist_norm",
    "atr_14_norm",
    "bb_zscore",
    "body_ratio",
    "vol_ratio",
)


@dataclass(frozen=True)
class FeatureMatrix:
    """Chronologically ordered causal feature matrix aligned with completed bar timestamps."""

    timestamps: tuple[datetime, ...]
    matrix: np.ndarray[Any, np.dtype[np.float64]]
    feature_names: tuple[str, ...] = FEATURE_NAMES


class FeatureExtractor:
    """Extracts 12 strictly causal backward-looking features from completed Bid OHLCV bars."""

    min_bars_required: int = 200

    def extract(self, bars: list[CandleEvent]) -> FeatureMatrix:
        """Build a causal feature matrix using completed bars only (`is_complete=True`)."""
        completed = [b for b in bars if b.is_complete]
        if not completed:
            return FeatureMatrix(
                timestamps=(),
                matrix=np.empty((0, len(FEATURE_NAMES)), dtype=np.float64),
            )

        timestamps = tuple(b.open_time_utc for b in completed)
        open_s = pd.Series([float(b.open) for b in completed], dtype=np.float64)
        high_s = pd.Series([float(b.high) for b in completed], dtype=np.float64)
        low_s = pd.Series([float(b.low) for b in completed], dtype=np.float64)
        close_s = pd.Series([float(b.close) for b in completed], dtype=np.float64)
        vol_s = pd.Series([float(b.tick_volume) for b in completed], dtype=np.float64)

        safe_close = close_s.replace(0.0, np.nan)
        ret_1 = close_s.pct_change(1)
        ret_3 = close_s.pct_change(3)
        ret_6 = close_s.pct_change(6)
        ret_12 = close_s.pct_change(12)

        ema20 = ema(close_s, 20)
        ema50 = ema(close_s, 50)
        ema200 = ema(close_s, 200)
        ema_20_50_diff = (ema20 - ema50) / safe_close
        close_ema_200_diff = (close_s - ema200) / safe_close

        rsi_14_norm = (rsi(close_s, 14) - 50.0) / 50.0
        macd_hist_norm = macd(close_s)["histogram"] / safe_close
        atr_14_norm = atr(high_s, low_s, close_s, 14) / safe_close

        bb = bollinger_bands(close_s, period=20, std_dev=2.0, ddof=0)
        half_band = (bb["upper"] - bb["middle"]).replace(0.0, np.nan)
        bb_zscore = (close_s - bb["middle"]) / half_band

        candle_range = (high_s - low_s).replace(0.0, np.nan)
        body_ratio = ((close_s - open_s) / candle_range).fillna(0.0)

        vol_ma = vol_s.rolling(window=20, min_periods=1).mean().replace(0.0, np.nan)
        vol_ratio = (vol_s / vol_ma).fillna(1.0) - 1.0

        frame = pd.DataFrame(
            {
                "ret_1": ret_1,
                "ret_3": ret_3,
                "ret_6": ret_6,
                "ret_12": ret_12,
                "ema_20_50_diff": ema_20_50_diff,
                "close_ema_200_diff": close_ema_200_diff,
                "rsi_14_norm": rsi_14_norm,
                "macd_hist_norm": macd_hist_norm,
                "atr_14_norm": atr_14_norm,
                "bb_zscore": bb_zscore,
                "body_ratio": body_ratio,
                "vol_ratio": vol_ratio,
            },
            columns=list(FEATURE_NAMES),
        )
        raw = frame.to_numpy(dtype=np.float64, copy=True)
        # Bound extreme finite outliers while preserving NaN warm-up rows
        finite_mask = np.isfinite(raw)
        raw[finite_mask] = np.clip(raw[finite_mask], -10.0, 10.0)
        return FeatureMatrix(timestamps=timestamps, matrix=raw)
