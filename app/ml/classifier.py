"""Pure-NumPy L2-regularized multinomial softmax classifier (deterministic, zero pickle)."""

from __future__ import annotations

from typing import Any

import numpy as np


def _stable_softmax(
    logits: np.ndarray[Any, np.dtype[np.float64]],
) -> np.ndarray[Any, np.dtype[np.float64]]:
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(shifted)
    denom = np.sum(exp, axis=1, keepdims=True)
    return (exp / denom).astype(np.float64)


class DeterministicSoftmaxClassifier:
    """3-class L2-regularized softmax regression trained with deterministic batch GD."""

    def __init__(
        self,
        *,
        n_classes: int = 3,
        learning_rate: float = 0.15,
        l2_reg: float = 0.01,
        max_iter: int = 400,
    ) -> None:
        if n_classes < 2:
            raise ValueError("n_classes must be >= 2")
        if learning_rate <= 0.0 or l2_reg < 0.0 or max_iter <= 0:
            raise ValueError("Invalid optimizer hyperparameters")
        self._n_classes = n_classes
        self._lr = learning_rate
        self._l2 = l2_reg
        self._max_iter = max_iter
        self._weights: np.ndarray[Any, np.dtype[np.float64]] | None = None
        self._bias: np.ndarray[Any, np.dtype[np.float64]] | None = None

    @property
    def is_fitted(self) -> bool:
        return self._weights is not None and self._bias is not None

    def fit(
        self,
        x: np.ndarray[Any, np.dtype[np.float64]],
        y: np.ndarray[Any, np.dtype[np.int64]],
    ) -> DeterministicSoftmaxClassifier:
        arr_x = np.asarray(x, dtype=np.float64)
        arr_y = np.asarray(y, dtype=np.int64)
        if arr_x.ndim != 2 or arr_x.shape[0] == 0:
            raise ValueError("fit() requires a non-empty 2D feature array")
        if arr_y.ndim != 1 or arr_y.shape[0] != arr_x.shape[0]:
            raise ValueError("y length must match number of rows in x")
        if not np.all(np.isfinite(arr_x)):
            raise ValueError("fit() received non-finite values in x")
        if np.any(arr_y < 0) or np.any(arr_y >= self._n_classes):
            raise ValueError(f"Labels must be in [0, {self._n_classes - 1}]")

        n_samples, n_features = arr_x.shape
        weights = np.zeros((n_features, self._n_classes), dtype=np.float64)
        bias = np.zeros((self._n_classes,), dtype=np.float64)
        one_hot = np.zeros((n_samples, self._n_classes), dtype=np.float64)
        one_hot[np.arange(n_samples), arr_y] = 1.0

        inv_n = 1.0 / float(n_samples)
        for _ in range(self._max_iter):
            probs = _stable_softmax(arr_x @ weights + bias)
            diff = probs - one_hot
            grad_w = (arr_x.T @ diff) * inv_n + self._l2 * weights
            grad_b = np.sum(diff, axis=0) * inv_n
            weights -= self._lr * grad_w
            bias -= self._lr * grad_b

        self._weights = weights
        self._bias = bias
        return self

    def predict_proba(
        self, x: np.ndarray[Any, np.dtype[np.float64]]
    ) -> np.ndarray[Any, np.dtype[np.float64]]:
        if self._weights is None or self._bias is None:
            raise RuntimeError("DeterministicSoftmaxClassifier must be fitted before prediction")
        arr_x = np.asarray(x, dtype=np.float64)
        if arr_x.ndim != 2 or arr_x.shape[1] != self._weights.shape[0]:
            raise ValueError(
                f"Expected 2D array with {self._weights.shape[0]} features, got shape {arr_x.shape}"
            )
        if not np.all(np.isfinite(arr_x)):
            raise ValueError("predict_proba() received non-finite features")
        return _stable_softmax(arr_x @ self._weights + self._bias)

    def predict(
        self, x: np.ndarray[Any, np.dtype[np.float64]]
    ) -> np.ndarray[Any, np.dtype[np.int64]]:
        return np.argmax(self.predict_proba(x), axis=1).astype(np.int64)

    def to_dict(self) -> dict[str, Any]:
        if self._weights is None or self._bias is None:
            raise RuntimeError("Cannot serialize unfitted DeterministicSoftmaxClassifier")
        return {
            "n_classes": self._n_classes,
            "learning_rate": float(self._lr),
            "l2_reg": float(self._l2),
            "max_iter": self._max_iter,
            "weights": [[float(v) for v in row] for row in self._weights.tolist()],
            "bias": [float(v) for v in self._bias.tolist()],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DeterministicSoftmaxClassifier:
        clf = cls(
            n_classes=int(data["n_classes"]),
            learning_rate=float(data.get("learning_rate", 0.15)),
            l2_reg=float(data.get("l2_reg", 0.01)),
            max_iter=int(data.get("max_iter", 400)),
        )
        weights = np.asarray(data["weights"], dtype=np.float64)
        bias = np.asarray(data["bias"], dtype=np.float64)
        if weights.ndim != 2 or bias.ndim != 1 or weights.shape[1] != bias.shape[0]:
            raise ValueError("Invalid serialized classifier weights/bias shapes")
        if bias.shape[0] != clf._n_classes:
            raise ValueError("Serialized classifier class dimension mismatch")
        if not np.all(np.isfinite(weights)) or not np.all(np.isfinite(bias)):
            raise ValueError("Serialized classifier contains non-finite parameters")
        clf._weights = weights
        clf._bias = bias
        return clf
