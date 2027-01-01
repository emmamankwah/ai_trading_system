"""Tests for SupportResistanceAnalyzer returning bounded valid zones."""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.analysis.support_resistance import SupportResistanceAnalyzer
from app.domain.enums import Timeframe


def test_sr_analyzer_detects_repeated_range_boundaries() -> None:
    idx = np.arange(80)
    close = 1.1000 + 0.0020 * np.sin(idx * 0.45)
    high = close + 0.0003
    low = close - 0.0003
    df = pd.DataFrame({"open": close, "high": high, "low": low, "close": close})
    analyzer = SupportResistanceAnalyzer(pivot_window=3, zone_tolerance_pct=0.002, min_touches=2)
    zones = analyzer.analyze(df, Timeframe.M15)
    assert len(zones) >= 1
    for z in zones:
        assert z.zone_low <= z.zone_high
        assert 0.0 <= z.strength <= 1.0
        assert z.touches >= 2
