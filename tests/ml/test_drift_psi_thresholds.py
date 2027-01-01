"""Tests for FeatureDriftMonitor z-score thresholds and non-finite inputs."""

from __future__ import annotations

import numpy as np

from app.ml.drift import FeatureDriftMonitor


def test_drift_monitor_flags_extreme_outlier_and_nan_inputs() -> None:
    mon = FeatureDriftMonitor(z_threshold=3.5, max_drifted_ratio=0.35)
    normal = np.zeros(12, dtype=np.float64)
    assert mon.check(normal).drifted is False

    outlier = np.zeros(12, dtype=np.float64)
    outlier[0] = 9.0
    assert mon.check(outlier).drifted is True

    bad = np.zeros(12, dtype=np.float64)
    bad[3] = np.nan
    assert mon.check(bad).drifted is True
    assert mon.check(bad).drifted_ratio == 1.0
