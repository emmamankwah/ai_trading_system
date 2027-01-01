"""Unit tests for StandardFeatureScaler fit/transform and zero-variance safety."""

from __future__ import annotations

import numpy as np
import pytest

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
