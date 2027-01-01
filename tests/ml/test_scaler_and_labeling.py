"""Unit tests for StandardFeatureScaler fit/transform and zero-variance safety."""

from __future__ import annotations

import numpy as np
import pytest

from app.ml.labeling import LABEL_BEARISH, LABEL_BULLISH, LABEL_NEUTRAL, build_directional_labels
from app.ml.scaler import StandardFeatureScaler


@pytest.mark.unit
def test_scaler_standardizes_and_handles_constant_columns() -> None:
    x = np.array([[1.0, 5.0], [3.0, 5.0], [5.0, 5.0]], dtype=np.float64)
    scaler = StandardFeatureScaler()
    scaled = scaler.fit_transform(x)

    assert np.allclose(np.mean(scaled, axis=0), [0.0, 0.0])
    assert np.allclose(np.std(scaled[:, 0]), 1.0)
    assert np.allclose(scaled[:, 1], 0.0)

    restored = StandardFeatureScaler.from_dict(scaler.to_dict())
    assert np.allclose(restored.transform(x), scaled)


@pytest.mark.unit
def test_scaler_rejects_unfitted_and_invalid_input() -> None:
    scaler = StandardFeatureScaler()
    with pytest.raises(RuntimeError):
        scaler.transform(np.ones((2, 2), dtype=np.float64))
    with pytest.raises(ValueError):
        scaler.fit(np.empty((0, 2), dtype=np.float64))


@pytest.mark.unit
def test_directional_labeler_truncates_horizon_and_assigns_classes() -> None:
    closes = np.array([1.0000, 1.0020, 1.0001, 0.9980, 1.0000, 1.0000], dtype=np.float64)
    labels = build_directional_labels(closes, horizon=1, threshold_bps=8.0)

    assert labels.shape == (5,)
    assert int(labels[0]) == LABEL_BULLISH
    assert int(labels[1]) == LABEL_BEARISH
    assert int(labels[2]) == LABEL_BEARISH
    assert int(labels[3]) == LABEL_BULLISH
    assert int(labels[4]) == LABEL_NEUTRAL

    short = build_directional_labels(np.array([1.0, 1.1], dtype=np.float64), horizon=2)
    assert short.shape == (0,)
