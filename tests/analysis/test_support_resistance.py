"""Unit tests for SupportResistanceAnalyzer shaded price zones."""

from __future__ import annotations

import pandas as pd
import pytest

from app.analysis import SupportResistanceAnalyzer
from app.domain.enums import Timeframe


def _build_oscillating_ohlc() -> pd.DataFrame:
    # Two clear peaks near 1.1050 and two clear troughs near 1.0950
    closes = [
        1.1000, 1.1010, 1.1030, 1.1050, 1.1030, 1.1010, 1.0980,
        1.0950, 1.0970, 1.0990, 1.1020, 1.1051, 1.1025, 1.0990,
        1.0965, 1.0949, 1.0975, 1.1000, 1.1015, 1.1005, 1.0995,
    ]
    ts = pd.date_range("2026-07-01", periods=len(closes), freq="h", tz="UTC")
    return pd.DataFrame(
        {
            "open": [c - 0.0002 for c in closes],
            "high": [c + 0.0005 for c in closes],
            "low": [c - 0.0005 for c in closes],
            "close": closes,
        },
        index=ts,
    )


@pytest.mark.unit
def test_support_resistance_clusters_shaded_zones() -> None:
    df = _build_oscillating_ohlc()
    analyzer = SupportResistanceAnalyzer(pivot_window=2, zone_tolerance_pct=0.002, min_touches=2)
    zones = analyzer.analyze(df, Timeframe.H1)
    assert len(zones) >= 2
    types = {z.zone_type for z in zones}
    assert types == {"support", "resistance"}
    for z in zones:
        assert z.zone_low < z.zone_high
        assert z.touches >= 2
        assert 0.0 <= z.strength <= 1.0
        assert z.timeframe == Timeframe.H1


@pytest.mark.unit
def test_support_resistance_insufficient_data_returns_empty() -> None:
    ts = pd.date_range("2026-07-01", periods=3, freq="h", tz="UTC")
    df = pd.DataFrame(
        {
            "open": [1.1, 1.1, 1.1],
            "high": [1.11, 1.11, 1.11],
            "low": [1.09, 1.09, 1.09],
            "close": [1.1, 1.1, 1.1],
        },
        index=ts,
    )
    assert SupportResistanceAnalyzer(pivot_window=3).analyze(df, Timeframe.M15) == []
