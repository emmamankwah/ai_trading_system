"""Composite market-condition classification combining trend and volatility."""

from typing import Any

import pandas as pd

from .trend_analysis import TrendAnalyzer
from .volatility import VolatilityAnalyzer


class MarketConditionsAnalyzer:
    """Combines trend and volatility results into one market-condition label.

    Fail-closed behavior:
    - If either component returns a non-``success`` status (e.g., ``insufficient_data``),
      that status is propagated with ``failed_component``.
    - If ``volatility == "unavailable"``, returns ``status = "unavailable"`` and
      ``market_condition = "unavailable"`` so downstream strategy evaluators do not
      treat unmeasurable volatility as a confident directional regime.
    """

    def __init__(
        self,
        trend_analyzer: TrendAnalyzer | None = None,
        volatility_analyzer: VolatilityAnalyzer | None = None,
    ) -> None:
        self.trend = trend_analyzer or TrendAnalyzer()
        self.volatility = volatility_analyzer or VolatilityAnalyzer()

    def analyze(self, data: pd.DataFrame) -> dict[str, Any]:
        """Evaluate overall market condition from OHLC candle data."""
        t = self.trend.analyze(data)
        if t["status"] != "success":
            return {"status": t["status"], "failed_component": "trend", "details": t}

        v = self.volatility.analyze(data)
        if v["status"] != "success":
            return {"status": v["status"], "failed_component": "volatility", "details": v}

        direction, strength = t["trend"], t["strength"]
        vol_class = v["classification"]

        if vol_class == "unavailable":
            return {
                "status": "unavailable",
                "market_condition": "unavailable",
                "market_direction": direction,
                "trend_strength": strength,
                "volatility": vol_class,
                "trend_scores": t["scores"],
                "volatility_measurements": v["measurements"],
            }

        if vol_class == "high":
            condition = "unstable"
        elif direction == "sideways":
            condition = "sideways"
        else:
            condition = f"{'strong' if strength == 'strong' else 'weak'}_{direction}"

        return {
            "status": "success",
            "market_condition": condition,
            "market_direction": direction,
            "trend_strength": strength,
            "volatility": vol_class,
            "trend_scores": t["scores"],
            "volatility_measurements": v["measurements"],
        }
