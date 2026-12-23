# Volatility Analysis Engine

## 1. Overview

The Volatility Analysis Engine is a component of the AI Forex Technical Analysis system.

Its primary responsibility is to measure market price fluctuations and determine how volatile the Forex market currently is.

While trend analysis identifies the direction of market movement, volatility analysis measures the magnitude of those movements.

The engine works alongside the Technical Indicators and Trend Analysis modules to provide a broader understanding of market conditions.

## 2. Objectives

The Volatility Analysis Engine aims to:

- Measure average market price movement.
- Identify changes in market volatility.
- Detect periods of unusually high or low volatility.
- Provide volatility measurements for the hybrid AI decision engine.
- Supply analytical information for simulated trade-risk evaluation.

## 3. Technologies

| Technology | Purpose |
|---|---|
| Python | Core implementation |
| Pandas | Historical market data processing |
| NumPy | Mathematical calculations |
| Pytest | Unit and integration testing |

## 4. Implemented Indicators

### 4.1 Average True Range (ATR)

ATR measures the average magnitude of market price movement over a specified period.

It considers:

- Current candle high and low.
- Previous candle closing price.
- Price gaps between consecutive candles.

Formula:

TR = max(
    High - Low,
    abs(High - Previous Close),
    abs(Low - Previous Close)
)

ATR is calculated using a smoothed average of True Range.

Purpose:
- Measure average price movement.
- Understand market volatility.
- Provide information that can later support simulated risk calculations.

ATR does not identify market direction.

### 4.2 Bollinger Band Width (BBW)

Bollinger Band Width measures the distance between the upper and lower Bollinger Bands relative to the middle band.

Formula:

BBW = ((Upper Band - Lower Band) / Middle Band) × 100

Purpose:
- Measure price dispersion.
- Identify periods of expanding volatility.
- Identify periods of contracting volatility.

A wider band generally indicates greater price dispersion, while a narrower band indicates lower price dispersion.

### 4.3 Historical Volatility (HV)

Historical Volatility measures the variability of historical price returns.

Logarithmic returns:

r(t) = ln(Price(t) / Price(t-1))

Historical volatility:

HV = Standard Deviation of Rolling Log Returns × 100

The current implementation expresses volatility as a percentage per candle.

It does not yet calculate annualised volatility.

## 5. Volatility Classification

The engine classifies historical volatility into three categories.

It compares the latest historical volatility with the median volatility of a historical baseline window.

| Condition | Classification |
|---|---|
| Latest HV < 75% of baseline median | Low |
| Latest HV between 75% and 150% of baseline median | Normal |
| Latest HV > 150% of baseline median | High |

If the baseline median is zero, the classification is unavailable.

These thresholds are initial configurable rules and will require historical validation.

## 6. Input Data

The engine expects historical Forex candle data in a Pandas DataFrame.

Required columns:

| Column | Description |
|---|---|
| high | Highest price during the candle |
| low | Lowest price during the candle |
| close | Closing price of the candle |

Example:

| high | low | close |
|---:|---:|---:|
| 1.1050 | 1.1000 | 1.1030 |
| 1.1060 | 1.1010 | 1.1040 |
| 1.1070 | 1.1020 | 1.1050 |

The engine validates:
- Required columns.
- Missing values.
- Invalid numerical values.
- Positive prices.
- High and low relationships.
- Closing prices within the high-low range.

It also checks whether sufficient historical candles are available.

## 7. Output Structure

The analyzer returns a structured dictionary containing:

- Analysis status.
- Volatility classification.
- ATR.
- ATR percentage.
- Bollinger Band Width.
- Historical Volatility.
- Baseline Volatility.

Example:

```json
{
    "status": "success",
    "classification": "high",
    "measurements": {
        "atr": 0.0015,
        "atr_percentage": 0.1364,
        "bollinger_band_width": 0.42,
        "historical_volatility": 0.15,
        "baseline_volatility": 0.08
    }
}
```

The values are illustrative.

## 8. Architecture Principles

The module follows these principles:

- Modularity: Volatility calculations are separated from trend analysis.
- Reusability: Volatility measurements can be consumed by other system components.
- Testability: Each calculation can be independently tested.
- Extensibility: Additional volatility models can be introduced.
- Separation of concerns: The module analyses market conditions but does not execute simulated trades.

## 9. Future Improvements

Planned improvements include:

- Volatility regime detection.
- ATR trend analysis.
- Historical volatility comparisons across timeframes.
- Volatility percentile ranking.
- Volatility clustering analysis.
- GARCH-based volatility modelling.
- Multi-timeframe volatility analysis.
- Adaptive volatility thresholds.
- Volatility visualisation.

## 10. Current Status

| Feature | Status |
|---|---|
| ATR | Implemented |
| ATR Percentage | Implemented |
| Bollinger Band Width | Implemented |
| Historical Volatility | Implemented |
| Volatility Classification | Implemented |
| Volatility Regime Detection | Planned |
| Multi-timeframe Analysis | Planned |
| GARCH Modelling | Planned |
| Volatility Visualisation | Planned |