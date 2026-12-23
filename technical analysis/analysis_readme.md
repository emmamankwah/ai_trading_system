# Technical Analysis Engine

## 1. Overview

The Technical Analysis Engine is a core component of the AI Forex platform. Its responsibility is to analyse historical Forex market data, calculate technical indicators, and identify the general direction of the market.

The engine forms part of the hybrid AI architecture, where technical analysis will eventually work alongside machine learning to evaluate market conditions and generate simulated trading signals.

The initial implementation focuses on two major components:

1. Technical Indicators
2. Trend Analysis

## 2. Technologies

| Technology | Purpose |
|---|---|
| Python | Core implementation |
| Pandas | Market data processing |
| NumPy | Numerical calculations |
| Pytest | Unit and integration testing |

## 3. Current Features

### Technical Indicators

Implemented in `indicators.py`.

The module currently supports:

- Simple Moving Average (SMA)
- Exponential Moving Average (EMA)
- Relative Strength Index (RSI)
- Moving Average Convergence Divergence (MACD)
- Bollinger Bands
- Average True Range (ATR)

### Trend Analysis

Implemented in `trend_analysis.py`.

The module evaluates market direction using:

- EMA 20
- EMA 50
- EMA 200
- MACD
- MACD Signal Line
- Current closing price

It classifies market direction into:

- Bullish
- Bearish
- Sideways

It also provides a basic strength classification:

- Strong
- Moderate
- Weak

The strength classification currently measures agreement between the four trend conditions.

## 4. Input Data

The analysis engine works with historical Forex candle data.

The expected market data format is a Pandas DataFrame.

| Column | Description |
|---|---|
| timestamp | Candle timestamp |
| open | Opening price |
| high | Highest price |
| low | Lowest price |
| close | Closing price |
| volume | Available volume information |

The trend analyzer currently requires the `close` column.

The ATR calculation requires `high`, `low`, and `close`.

Other indicators primarily use closing prices.

## 5. Trend Classification

The trend analyzer evaluates four conditions:

1. EMA 20 is above EMA 50.
2. EMA 50 is above EMA 200.
3. Current closing price is above EMA 20.
4. MACD is above its signal line.

Each bullish condition contributes one bullish point. Each condition that is not bullish contributes one bearish point.

Classification:

| Bullish Score | Bearish Score | Result |
|---:|---:|---|
| 3–4 | 0–1 | Bullish |
| 0–1 | 3–4 | Bearish |
| 2 | 2 | Sideways |

The strength classification is based on indicator agreement:

- 4 agreeing conditions: Strong
- 3 agreeing conditions: Moderate
- Otherwise: Weak

This is a preliminary rule-based classification, not a guarantee of future market direction.

## 6. Output

The trend analyzer returns a structured dictionary containing:

- Analysis status
- Market trend
- Trend strength
- Bullish and bearish scores
- Latest indicator values
- Individual condition results

Example:

```json
{
    "status": "success",
    "trend": "bullish",
    "strength": "moderate",
    "scores": {
        "bullish": 3,
        "bearish": 1
    }
}
```

The values above are illustrative.

## 7. Design Principles

The analysis engine follows these principles:

- Modularity: Each analysis component has a separate responsibility.
- Reusability: Indicators can be used by multiple analysis components.
- Testability: Calculations can be tested independently.
- Extensibility: New indicators and analysis methods can be added without redesigning the entire system.
- Separation of concerns: Technical analysis does not directly execute trades.

## 8. Future Improvements

Planned additions include:

- Volatility analysis
- ADX trend-strength analysis
- Market condition classification
- Multi-timeframe analysis
- Support and resistance detection
- Candlestick pattern recognition
- Technical signal generation
- Confidence scoring
- Historical indicator validation

## 9. Current Status

| Component | Status |
|---|---|
| SMA | Implemented |
| EMA | Implemented |
| RSI | Implemented |
| MACD | Implemented |
| Bollinger Bands | Implemented |
| ATR | Implemented |
| Trend Analysis | Implemented |
| Volatility Analysis | Planned |
| Market Conditions | Planned |
| Technical Signal Generation | Planned |