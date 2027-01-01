"""Tests for MarketConditionsAnalyzer classifying strong uptrend regimes."""

from __future__ import annotations

import pandas as pd

from app.analysis.market_conditions import MarketConditionsAnalyzer


def test_monotonic_uptrend_classifies_bullish_condition() -> None:
    close = pd.Series([1.0900 + 0.0002 * i for i in range(260)])
    high = close + 0.0004
    low = close - 0.0004
    df = pd.DataFrame({"open": close - 0.0001, "high": high, "low": low, "close": close})
    result = MarketConditionsAnalyzer().analyze(df)
    assert result["status"] in {"success", "unavailable"}
    assert result["market_direction"] == "bullish"
