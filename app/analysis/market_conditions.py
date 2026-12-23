import pandas as pd

from .trend_analysis import TrendAnalyzer
from .volatility import VolatilityAnalyzer


class MarketConditionsAnalyzer:
    """Combines trend and volatility results into one market-condition label."""

    def __init__(self, trend_analyzer=None, volatility_analyzer=None):
        self.trend = trend_analyzer or TrendAnalyzer()
        self.volatility = volatility_analyzer or VolatilityAnalyzer()

    def analyze(self, data: pd.DataFrame) -> dict:
        t = self.trend.analyze(data)
        if t["status"] != "success":
            return {"status": t["status"], "failed_component": "trend", "details": t}
        v = self.volatility.analyze(data)
        if v["status"] != "success":
            return {"status": v["status"], "failed_component": "volatility", "details": v}

        direction, strength = t["trend"], t["strength"]
        if v["classification"] == "high":
            condition = "unstable"
        elif direction == "sideways":
            condition = "sideways"
        else:
            condition = f"{'strong' if strength == 'strong' else 'weak'}_{direction}"
        return {"status": "success", "market_condition": condition,
                "market_direction": direction, "trend_strength": strength,
                "volatility": v["classification"], "trend_scores": t["scores"],
                "volatility_measurements": v["measurements"]}

