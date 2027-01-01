"""Tests for FeatureExtractor matrix shape, feature names, and causal warmup."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import numpy as np

from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.ml.features import FEATURE_NAMES, FeatureExtractor


def test_feature_extractor_produces_expected_shape_and_finite_tail() -> None:
    t0 = datetime(2026, 10, 1, 0, 0, tzinfo=UTC)
    bars = [
        CandleEvent(
            symbol="EURUSD",
            timeframe=Timeframe.M15,
            open_time_utc=t0 + timedelta(minutes=15 * i),
            open=Decimal(f"{1.10000 + i * 0.00005:.5f}"),
            high=Decimal(f"{1.10040 + i * 0.00005:.5f}"),
            low=Decimal(f"{1.09970 + i * 0.00005:.5f}"),
            close=Decimal(f"{1.10010 + i * 0.00005:.5f}"),
            tick_volume=100 + i,
            is_complete=True,
        )
        for i in range(240)
    ]
    fm = FeatureExtractor().extract(bars)
    assert fm.feature_names == FEATURE_NAMES
    assert fm.matrix.shape == (240, len(FEATURE_NAMES))
    assert np.all(np.isfinite(fm.matrix[220:]))
