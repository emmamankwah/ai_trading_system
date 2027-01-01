"""Chronological z-score feature scaler fit strictly on training windows."""

from __future__ import annotations

from typing import Any

import numpy as np


class StandardFeatureScaler:
    """Zero-mean unit-variance scaler safe against zero-variance feature columns."""

    def __init__(self, *, min_std: float = 1e-8) -> None:
        self._min_std = min_std
        self._mean: np.ndarray[Any, np.dtype[np.float64]] | None = None
        self._std: np.ndarray[Any, np.dtype[np.float64]] | None = None

    @property
    def is_fitted(self) -> bool:
        return self._mean is not None and self._std is not None

    def fit(self, x: np.ndarray[Any, np.dtype[np.float64]]) -> StandardFeatureScaler:
        arr = np.asarray(x, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[0] == 0:
            raise ValueError("Scaler fit() requires a non-empty 2D array")
        mean = np.mean(arr, axis=0)
        std = np.std(arr, axis=0)
        std = np.where(std < self._min_std, 1.0, std)
        self._mean = mean.astype(np.float64)
        self._std = std.astype(np.float64)
        return self

    def transform(
        self, x: np.ndarray[Any, np.dtype[np.float64]]
    ) -> np.ndarray[Any, np.dtype[np.float64]]:
        if self._mean is None or self._std is None:
            raise RuntimeError("StandardFeatureScaler must be fitted before transform()")
        arr = np.asarray(x, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[1] != self._mean.shape[0]:
            raise ValueError(
                f"Expected 2D array with {self._mean.shape[0]} features, got shape {arr.shape}"
            )
        result: np.ndarray[Any, np.dtype[np.float64]] = (arr - self._mean) / self._std
        return result.astype(np.float64)

    def fit_transform(
        self, x: np.ndarray[Any, np.dtype[np.float64]]
    ) -> np.ndarray[Any, np.dtype[np.float64]]:
        return self.fit(x).transform(x)

    def to_dict(self) -> dict[str, Any]:
        if self._mean is None or self._std is None:
            raise RuntimeError("Cannot serialize unfitted StandardFeatureScaler")
        return {
            "min_std": float(self._min_std),
            "mean": [float(v) for v in self._mean.tolist()],
            "std": [float(v) for v in self._std.tolist()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StandardFeatureScaler:
        scaler = cls(min_std=float(data.get("min_std", 1e-8)))
        mean = np.asarray(data["mean"], dtype=np.float64)
        std = np.asarray(data["std"], dtype=np.float64)
        if mean.ndim != 1 or std.ndim != 1 or mean.shape != std.shape:
            raise ValueError("Invalid serialized scaler arrays")
        if np.any(std <= 0.0) or not np.all(np.isfinite(mean)) or not np.all(np.isfinite(std)):
            raise ValueError("Serialized scaler contains invalid mean/std values")
        scaler._mean = mean
        scaler._std = std
        return scaler
