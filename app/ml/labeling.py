"""Forward-return directional target labeler for 3-class Forex classification."""

from __future__ import annotations

from typing import Any, Literal

import numpy as np

LABEL_BEARISH: int = 0
LABEL_NEUTRAL: int = 1
LABEL_BULLISH: int = 2

LabelName = Literal["BEARISH", "NEUTRAL", "BULLISH"]

LABEL_TO_NAME: dict[int, LabelName] = {
    LABEL_BEARISH: "BEARISH",
    LABEL_NEUTRAL: "NEUTRAL",
    LABEL_BULLISH: "BULLISH",
}


def build_directional_labels(
    closes: np.ndarray[Any, np.dtype[np.float64]],
    *,
    horizon: int = 4,
    threshold_bps: float = 8.0,
) -> np.ndarray[Any, np.dtype[np.int64]]:
    """Compute 3-class forward-return labels strictly for bars `0 .. N - horizon - 1`.

    Truncates the final `horizon` bars so no incomplete future outcome leaks into training.
    """
    if horizon <= 0:
        raise ValueError("horizon must be a positive integer")
    if threshold_bps < 0 or not np.isfinite(threshold_bps):
        raise ValueError("threshold_bps must be finite and non-negative")

    arr = np.asarray(closes, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError("closes must be a 1D array")
    if arr.shape[0] <= horizon:
        return np.empty((0,), dtype=np.int64)

    current = arr[:-horizon]
    future = arr[horizon:]
    if (
        np.any(current <= 0.0)
        or not np.all(np.isfinite(current))
        or not np.all(np.isfinite(future))
    ):
        raise ValueError("closes must contain strictly positive finite prices")

    fwd_ret_bps = ((future - current) / current) * 10_000.0
    labels = np.full(fwd_ret_bps.shape[0], LABEL_NEUTRAL, dtype=np.int64)
    labels[fwd_ret_bps > threshold_bps] = LABEL_BULLISH
    labels[fwd_ret_bps < -threshold_bps] = LABEL_BEARISH
    return labels
