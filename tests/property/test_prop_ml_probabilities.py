"""Property invariants verifying softmax probabilities form a valid simplex."""

from __future__ import annotations

import numpy as np
import pytest

from app.ml.classifier import DeterministicSoftmaxClassifier


@pytest.mark.parametrize("seed", [1, 13, 42, 77])
def test_classifier_probabilities_sum_to_one_and_stay_bounded(seed: int) -> None:
    rng = np.random.default_rng(seed)
    x_train = rng.normal(0.0, 1.0, size=(90, 6))
    y_train = rng.integers(0, 3, size=90, dtype=np.int64)
    clf = DeterministicSoftmaxClassifier(n_classes=3, learning_rate=0.15, max_iter=120)
    clf.fit(x_train, y_train)

    x_test = rng.normal(0.0, 10.0, size=(40, 6))
    probs = clf.predict_proba(x_test)
    assert probs.shape == (40, 3)
    assert np.all(np.isfinite(probs))
    assert np.all(probs >= 0.0)
    assert np.all(probs <= 1.0)
    np.testing.assert_allclose(np.sum(probs, axis=1), np.ones(40), atol=1e-12)
    np.testing.assert_array_equal(clf.predict(x_test), np.argmax(probs, axis=1))
