"""Purged and embargoed chronological walk-forward cross-validator (anti-leakage)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from app.ml.classifier import DeterministicSoftmaxClassifier
from app.ml.scaler import StandardFeatureScaler


@dataclass(frozen=True)
class WalkForwardFold:
    """Single purged chronological split with out-of-sample evaluation metrics."""

    fold_index: int
    train_start: int
    train_end: int
    val_start: int
    val_end: int
    accuracy: float
    macro_f1: float
    log_loss: float


@dataclass(frozen=True)
class WalkForwardReport:
    """Aggregate out-of-sample metrics across all walk-forward folds."""

    folds: tuple[WalkForwardFold, ...]
    mean_accuracy: float
    mean_macro_f1: float
    mean_log_loss: float


def _macro_f1(
    y_true: np.ndarray[Any, np.dtype[np.int64]],
    y_pred: np.ndarray[Any, np.dtype[np.int64]],
    *,
    n_classes: int = 3,
) -> float:
    scores: list[float] = []
    for cls in range(n_classes):
        tp = float(np.sum((y_true == cls) & (y_pred == cls)))
        fp = float(np.sum((y_true != cls) & (y_pred == cls)))
        fn = float(np.sum((y_true == cls) & (y_pred != cls)))
        denom = 2.0 * tp + fp + fn
        if denom == 0.0:
            scores.append(0.0)
        else:
            scores.append((2.0 * tp) / denom)
    return float(np.mean(scores))


def _multiclass_log_loss(
    y_true: np.ndarray[Any, np.dtype[np.int64]],
    probs: np.ndarray[Any, np.dtype[np.float64]],
) -> float:
    clipped = np.clip(probs, 1e-12, 1.0)
    chosen = clipped[np.arange(y_true.shape[0]), y_true]
    return float(-np.mean(np.log(chosen)))


class WalkForwardValidator:
    """Expanding-window walk-forward CV enforcing purge + embargo gaps between splits."""

    def __init__(
        self,
        *,
        n_splits: int = 3,
        purge_bars: int = 4,
        embargo_bars: int = 1,
        min_train_size: int = 60,
    ) -> None:
        if n_splits < 1 or purge_bars < 0 or embargo_bars < 0 or min_train_size < 10:
            raise ValueError("Invalid WalkForwardValidator parameters")
        self._n_splits = n_splits
        self._purge = purge_bars
        self._embargo = embargo_bars
        self._min_train_size = min_train_size

    def generate_splits(self, n_samples: int) -> list[tuple[int, int, int, int]]:
        """Return `(train_start, train_end, val_start, val_end)` index tuples."""
        gap = self._purge + self._embargo
        remaining = n_samples - self._min_train_size - gap
        if remaining < self._n_splits:
            raise ValueError(
                f"Insufficient samples ({n_samples}) for {self._n_splits} purged walk-forward folds"
            )
        val_size = max(1, remaining // self._n_splits)
        splits: list[tuple[int, int, int, int]] = []
        for idx in range(self._n_splits):
            val_start = self._min_train_size + gap + idx * val_size
            val_end = (
                n_samples if idx == self._n_splits - 1 else min(n_samples, val_start + val_size)
            )
            train_end = val_start - gap
            if train_end < self._min_train_size or val_end <= val_start:
                continue
            if train_end + self._purge > val_start:
                raise ValueError("Purge gap invariant violated in walk-forward split")
            splits.append((0, train_end, val_start, val_end))
        if not splits:
            raise ValueError("No valid walk-forward splits could be constructed")
        return splits

    def evaluate(
        self,
        x: np.ndarray[Any, np.dtype[np.float64]],
        y: np.ndarray[Any, np.dtype[np.int64]],
        *,
        l2_reg: float = 0.01,
        max_iter: int = 300,
    ) -> WalkForwardReport:
        """Fit scaler and classifier strictly inside each training fold and score OOS."""
        arr_x = np.asarray(x, dtype=np.float64)
        arr_y = np.asarray(y, dtype=np.int64)
        if arr_x.shape[0] != arr_y.shape[0]:
            raise ValueError("Feature matrix and label vector lengths must match")

        splits = self.generate_splits(arr_x.shape[0])
        folds: list[WalkForwardFold] = []
        for idx, (ts, te, vs, ve) in enumerate(splits):
            scaler = StandardFeatureScaler()
            x_tr = scaler.fit_transform(arr_x[ts:te])
            x_va = scaler.transform(arr_x[vs:ve])
            clf = DeterministicSoftmaxClassifier(l2_reg=l2_reg, max_iter=max_iter)
            clf.fit(x_tr, arr_y[ts:te])
            probs = clf.predict_proba(x_va)
            preds = np.argmax(probs, axis=1).astype(np.int64)
            acc = float(np.mean(preds == arr_y[vs:ve]))
            f1 = _macro_f1(arr_y[vs:ve], preds)
            loss = _multiclass_log_loss(arr_y[vs:ve], probs)
            folds.append(
                WalkForwardFold(
                    fold_index=idx,
                    train_start=ts,
                    train_end=te,
                    val_start=vs,
                    val_end=ve,
                    accuracy=acc,
                    macro_f1=f1,
                    log_loss=loss,
                )
            )

        return WalkForwardReport(
            folds=tuple(folds),
            mean_accuracy=float(np.mean([f.accuracy for f in folds])),
            mean_macro_f1=float(np.mean([f.macro_f1 for f in folds])),
            mean_log_loss=float(np.mean([f.log_loss for f in folds])),
        )
