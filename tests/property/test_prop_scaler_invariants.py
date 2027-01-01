"""Property invariants for StandardFeatureScaler zero-mean/unit-var and round-trip."""

from __future__ import annotations

import numpy as np
import pytest

from app.ml.scaler import StandardFeatureScaler


@pytest.mark.parametrize("seed", [5, 21, 101])
def test_scaler_standardizes_non_constant_features_and_handles_constant(seed: int) -> None:
    rng = np.random.default_rng(seed)
    x = rng.normal(loc=5.0, scale=3.0, size=(100, 4))
    x[:, 2] = 42.0  # constant feature must not produce NaN/Inf

    scaler = StandardFeatureScaler()
    z = scaler.fit_transform(x)
    assert np.all(np.isfinite(z))
    np.testing.assert_allclose(np.mean(z, axis=0), np.zeros(4), atol=1e-10)
    np.testing.assert_allclose(np.std(z[:, [0, 1, 3]], axis=0), np.ones(3), atol=1e-10)
    np.testing.assert_allclose(z[:, 2], np.zeros(100), atol=1e-12)

    restored = StandardFeatureScaler.from_dict(scaler.to_dict())
    np.testing.assert_allclose(restored.transform(x), z, atol=1e-12)
