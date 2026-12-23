# Market Conditions Analysis Module

## 1. Overview

The Market Conditions Analysis module evaluates the overall state of the Forex market by combining two independent analysis components:

1. **Trend Analysis** – identifies whether the market is bullish, bearish, or sideways.
2. **Volatility Analysis** – measures how much the market price is fluctuating.

The module combines these results to produce a single market-condition classification.

It helps the AI Forex system understand the current market environment before making simulated trading decisions.

## 2. Objectives

The module is designed to:

- Identify the current market direction.
- Determine the strength of the current trend.
- Measure market volatility.
- Classify the overall market condition.
- Provide structured analysis for the hybrid decision engine.
- Help other components understand whether market conditions are suitable for further analysis.

## 3. Market Conditions

The analyzer can return the following classifications:

| Classification | Meaning |
|---|---|
| `strong_bullish` | Strong upward trend |
| `weak_bullish` | Bullish direction without strong confirmation |
| `strong_bearish` | Strong downward trend |
| `weak_bearish` | Bearish direction without strong confirmation |
| `sideways` | No sufficiently clear directional trend |
| `unstable` | Market volatility is unusually high |

The module also returns market direction separately from the overall classification.

For example, a market can be classified as `unstable` while its underlying direction remains bullish.

## 4. Dependencies

The module depends on:

- Python
- Pandas
- NumPy
- TrendAnalyzer
- VolatilityAnalyzer

## 5. Module Location

```text
app/
└── analysis/
    ├── indicators.py
    ├── trend_analysis.py
    ├── volatility.py
    └── market_conditions.py
```

## 6. How It Works

The analysis follows this sequence:

1. Receive historical market candle data.
2. Pass the data to TrendAnalyzer.
3. Pass the data to VolatilityAnalyzer.
4. Check whether both analyses completed successfully.
5. Extract trend direction and strength.
6. Extract volatility classification.
7. Combine the results.
8. Return the overall market condition.

## 7. Input Data

The analyzer expects a Pandas DataFrame containing:

| Column | Description |
|---|---|
| `high` | Highest price of each candle |
| `low` | Lowest price of each candle |
| `close` | Closing price of each candle |

The data should be chronologically ordered and contain sufficient historical candles.

## 8. Example Usage

```python
import pandas as pd
import numpy as np

from app.analysis.market_conditions import MarketConditionsAnalyzer

prices = np.linspace(1.0500, 1.1000, 300)

data = pd.DataFrame({
    "close": prices,
    "high": prices + 0.0010,
    "low": prices - 0.0010
})

analyzer = MarketConditionsAnalyzer()

result = analyzer.analyze(data)

print(result)
```

## 9. Example Output

```python
{
    "status": "success",
    "market_condition": "strong_bullish",
    "market_direction": "bullish",
    "trend_strength": "strong",
    "volatility": "normal",
    "trend_scores": {
        "bullish": 4,
        "bearish": 0
    },
    "volatility_measurements": {
        "atr": 0.001,
        "atr_percentage": 0.09,
        "bollinger_band_width": 0.5,
        "historical_volatility": 0.02,
        "baseline_volatility": 0.03
    }
}
```

*The values above are illustrative. Actual results depend on the supplied market data.*

## 10. Error Handling

The analyzer checks whether the underlying analysis components complete successfully.

Possible outcomes include:

- `success` – market conditions successfully evaluated.
- `insufficient_data` – the input does not contain enough valid data for analysis.

Errors from individual components are returned with information identifying which analysis failed.

## 11. Testing

Tests are located in:

```text
tests/
└── analysis/
    └── test_market_conditions.py
```

Run the test using:

```bash
pytest tests/analysis/test_market_conditions.py -v
```

## 12. Future Improvements

Potential improvements include:

- More advanced volatility classifications.
- Better sideways-market detection.
- Trend confirmation across multiple timeframes.
- Market regime detection using machine learning.
- Historical validation of classification thresholds.
- Confidence scores for market-condition classifications.
- Detection of sudden market regime changes.

## 13. Integration

The Market Conditions Analysis module will eventually provide information to:

- Technical Analysis Signal Generator
- Hybrid Decision Engine
- Risk Management Engine
- Market Monitoring Dashboard

It does not execute trades or make independent trading decisions.