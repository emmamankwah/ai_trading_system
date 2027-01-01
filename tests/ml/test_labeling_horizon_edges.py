"""Tests for directional forward-return labeling horizon truncation and edge cases."""

from __future__ import annotations

import numpy as np
import pytest

from app.ml.labeling import (
    LABEL_BEARISH,
    LABEL_BULLISH,
    LABEL_NEUTRAL,
    build_directional_labels,
)


def test_labeling_truncates_future_horizon_and_assigns_all_three_classes() -> None:
    closes = np.array([1.0000, 1.0020, 1.0000, 0.9980, 1.0000, 1.0001], dtype=np.float64)
    labels = build_directional_labels(closes, horizon=1, threshold_bps=8.0)
    assert labels.shape == (5,)
    assert labels[0] == LABEL_BULLISH
    assert labels[1] == LABEL_BEARISH
    assert labels[2] == LABEL_BEARISH
    assert labels[3] == LABEL_BULLISH
    assert labels[4] == LABEL_NEUTRAL


def test_labeling_rejects_short_or_non_positive_prices() -> None:
    assert build_directional_labels(np.array([1.1, 1.2]), horizon=4).size == 0
    with pytest.raises(ValueError, match="positive"):
        build_directional_labels(np.array([0.0, 1.1, 1.2]), horizon=1)
