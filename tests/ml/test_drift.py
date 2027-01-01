"""Unit tests for FeatureDriftMonitor normal vs drifted feature streams."""

from __future__ import annotations

import numpy as np
import pytest

from app.ml.drift import FeatureDriftMonitor


@pytest.mark.unit
def test_drift_monitor_flags_shifted_and_nonfinite_vectors() -> None:
    monitor = FeatureDriftMonitor(z_threshold=3.5, max_drifted_ratio=0.35)

    ok = monitor.check(np.array([0.1, -0.5, 1.2, 0.0, -0.8, 0.4], dtype=np.float64))
    assert ok.drifted is False
    assert ok.drifted_feature_count == 0

    shifted = monitor.check(np.array([4.0, 5.0, -4.5, 0.2, 0.1, 0.0], dtype=np.float64))
    assert shifted.drifted is True
    assert shifted.drifted_feature_count == 3

    extreme_single = monitor.check(np.array([0.0, 0.0, 0.0, 0.0, 0.0, 8.5], dtype=np.float64))
    assert extreme_single.drifted is True

    nan_vec = monitor.check(np.array([0.0, np.nan, 0.0], dtype=np.float64))
    assert nan_vec.drifted is True
