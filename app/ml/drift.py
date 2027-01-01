"""Z-score feature distribution drift monitor (Trust Zone 2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class DriftReport:
    """Result of comparing an incoming standardized feature vector against baseline."""

    drifted: bool
    max_abs_zscore: float
    drifted_feature_count: int
    total_features: int
    drifted_ratio: float


class FeatureDriftMonitor:
    """Detects covariate shift on standardized (mean=0, std=1) ML feature rows."""

    def __init__(
        self,
        *,
        z_threshold: float = 3.5,
        max_drifted_ratio: float = 0.35,
    ) -> None:
        if z_threshold <= 0.0 or not np.isfinite(z_threshold):
            raise ValueError("z_threshold must be finite and positive")
        if not (0.0 < max_drifted_ratio <= 1.0):
            raise ValueError("max_drifted_ratio must be in (0, 1]")
        self._z_threshold = z_threshold
        self._max_drifted_ratio = max_drifted_ratio

    def check(self, standardized_row: np.ndarray[Any, np.dtype[np.float64]]) -> DriftReport:
        arr = np.asarray(standardized_row, dtype=np.float64).ravel()
        if arr.size == 0:
            return DriftReport(
                drifted=True,
                max_abs_zscore=0.0,
                drifted_feature_count=0,
                total_features=0,
                drifted_ratio=1.0,
            )
        if not np.all(np.isfinite(arr)):
            return DriftReport(
                drifted=True,
                max_abs_zscore=float("inf"),
                drifted_feature_count=int(np.sum(~np.isfinite(arr))),
                total_features=int(arr.size),
                drifted_ratio=1.0,
            )
        abs_z = np.abs(arr)
        max_z = float(np.max(abs_z))
        drifted_count = int(np.sum(abs_z > self._z_threshold))
        ratio = float(drifted_count) / float(arr.size)
        is_drifted = max_z > (self._z_threshold * 2.0) or ratio > self._max_drifted_ratio
        return DriftReport(
            drifted=is_drifted,
            max_abs_zscore=max_z,
            drifted_feature_count=drifted_count,
            total_features=int(arr.size),
            drifted_ratio=ratio,
        )
