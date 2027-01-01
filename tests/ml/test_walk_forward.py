"""Unit tests for purged and embargoed WalkForwardValidator zero-overlap invariant."""

from __future__ import annotations

import numpy as np
import pytest

from app.ml.validation import WalkForwardValidator


@pytest.mark.unit
def test_walk_forward_splits_enforce_purge_and_embargo_gaps() -> None:
    validator = WalkForwardValidator(
        n_splits=3, purge_bars=4, embargo_bars=2, min_train_size=60
    )
    splits = validator.generate_splits(180)
    assert len(splits) == 3
    for ts, te, vs, ve in splits:
        assert ts == 0
        assert te >= 60
        assert vs - te >= 6  # purge (4) + embargo (2)
        assert ve > vs


@pytest.mark.unit
def test_walk_forward_evaluate_scores_oos_folds() -> None:
    rng = np.random.default_rng(7)
    x = rng.normal(size=(150, 4)).astype(np.float64)
    y = np.where(x[:, 0] > 0.5, 2, np.where(x[:, 0] < -0.5, 0, 1)).astype(np.int64)

    report = WalkForwardValidator(
        n_splits=3, purge_bars=4, embargo_bars=1, min_train_size=60
    ).evaluate(x, y, max_iter=150)

    assert len(report.folds) == 3
    assert 0.0 <= report.mean_accuracy <= 1.0
    assert 0.0 <= report.mean_macro_f1 <= 1.0
    assert report.mean_log_loss > 0.0
