"""Unit tests for causal FeatureExtractor output shape, finiteness, and completeness filter."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import numpy as np
import pytest

from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.ml.features import FEATURE_NAMES, FeatureExtractor


def make_synthetic_candles(
    count: int = 260,
    *,
    base: float = 1.08000,
    trend_per_bar: float = 0.00012,
    amp: float = 0.00045,
) -> list[CandleEvent]:
    start = datetime(2026, 6, 1, 0, 0, tzinfo=UTC)
    bars: list[CandleEvent] = []
    for i in range(count):
        mid = base + i * trend_per_bar + float(np.sin(i * 0.25)) * amp
        o = Decimal(f"{mid - 0.00015:.5f}")
        c = Decimal(f"{mid + 0.00015:.5f}")
        h = max(o, c) + Decimal("0.00025")
        lo = min(o, c) - Decimal("0.00025")
        bars.append(
            CandleEvent(
                symbol="EURUSD",
                timeframe=Timeframe.M15,
                open_time_utc=start + timedelta(minutes=15 * i),
                open=o,
                high=h,
                low=lo,
                close=c,
                tick_volume=100 + (i % 50) * 5,
                is_complete=True,
            )
        )
    return bars


@pytest.mark.unit
def test_feature_extractor_shape_and_finiteness_after_warmup() -> None:
    bars = make_synthetic_candles(250)
    # Append an incomplete forming bar which must be ignored
    incomplete = bars[-1].model_copy(
        update={
            "open_time_utc": bars[-1].open_time_utc + timedelta(minutes=15),
            "is_complete": False,
        }
    )
    fm = FeatureExtractor().extract([*bars, incomplete])

    assert fm.feature_names == FEATURE_NAMES
    assert fm.matrix.shape == (250, len(FEATURE_NAMES))
    assert len(fm.timestamps) == 250
    assert np.all(np.isfinite(fm.matrix[205:]))


@pytest.mark.unit
def test_feature_extractor_empty_input() -> None:
    fm = FeatureExtractor().extract([])
    assert fm.matrix.shape == (0, len(FEATURE_NAMES))
    assert fm.timestamps == ()


@pytest.mark.backtest
def test_feature_extractor_is_invariant_to_future_perturbation() -> None:
    bars = make_synthetic_candles(240)
    cutoff = 215
    perturbed = list(bars)
    for i in range(cutoff + 1, len(perturbed)):
        b = perturbed[i]
        perturbed[i] = b.model_copy(
            update={
                "open": b.open + Decimal("0.25000"),
                "high": b.high + Decimal("0.30000"),
                "low": b.low + Decimal("0.20000"),
                "close": b.close + Decimal("0.28000"),
                "tick_volume": b.tick_volume * 99,
            }
        )

    fm_orig = FeatureExtractor().extract(bars)
    fm_pert = FeatureExtractor().extract(perturbed)
    assert np.array_equal(
        fm_orig.matrix[: cutoff + 1], fm_pert.matrix[: cutoff + 1], equal_nan=True
    )
