"""Run: python -m examples.demo"""
import numpy as np
import pandas as pd

from app.analysis import MarketConditionsAnalyzer

prices = np.linspace(1.0500, 1.1000, 300)
data = pd.DataFrame({"close": prices, "high": prices + 0.001, "low": prices - 0.001})
print(MarketConditionsAnalyzer().analyze(data))
