"""Unit tests for DeterministicSoftmaxClassifier convergence and determinism."""

from __future__ import annotations

import numpy as np
import pytest

from app.ml.classifier import DeterministicSoftmaxClassifier


@pytest.mark.unit
def test_softmax_classifier_converges_deterministically() -> None:
    rng = np.random.default_rng(42)
    x0 = rng.normal(loc=-2.5, scale=0.4, size=(40, 3))
    x1 = rng.normal(loc=0.0, scale=0.4, size=(40, 3))
    x2 = rng.normal(loc=2.5, scale=0.4, size=(40, 3))
    x = np.vstack([x0, x1, x2]).astype(np.float64)
    y = np.array([0] * 40 + [1] * 40 + [2] * 40, dtype=np.int64)

    clf_a = DeterministicSoftmaxClassifier(learning_rate=0.2, l2_reg=0.01, max_iter=300)
    clf_b = DeterministicSoftmaxClassifier(learning_rate=0.2, l2_reg=0.01, max_iter=300)
    clf_a.fit(x, y)
    clf_b.fit(x, y)

    probs_a = clf_a.predict_proba(x)
    probs_b = clf_b.predict_proba(x)
    assert np.array_equal(probs_a, probs_b)
    assert np.allclose(np.sum(probs_a, axis=1), 1.0)
    assert float(np.mean(clf_a.predict(x) == y)) >= 0.95

    restored = DeterministicSoftmaxClassifier.from_dict(clf_a.to_dict())
    assert np.allclose(restored.predict_proba(x), probs_a)
