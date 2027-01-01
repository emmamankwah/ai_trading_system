"""Strict causal OHLCV feature specification for chronological ML (Trust Zone 2)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import numpy as np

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
