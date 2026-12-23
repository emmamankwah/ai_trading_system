# Technical Analysis Engine Architecture

## 1. Architectural Overview

The Technical Analysis Engine follows a modular architecture.

It separates indicator calculations from market interpretation.

The engine receives historical Forex candle data, calculates technical indicators, and uses selected indicator results to identify the current market trend.

## 2. Architecture Diagram

```text
              MARKET DATA
                   |
                   |
                   v
        +----------------------+
        | Historical Candle    |
        | Data (OHLCV)         |
        +----------------------+
                   |
                   |
                   v
        +----------------------+
        | Technical Indicators |
        |                      |
        | - SMA                |
        | - EMA                |
        | - RSI                |
        | - MACD               |
        | - Bollinger Bands    |
        | - ATR                |
        +----------------------+
                   |
                   |
          +--------+---------+
          |                  |
          v                  v
 +----------------+  +----------------+
 | Trend Analysis |  | Volatility     |
 |                |  | Analysis       |
 | - EMA alignment|  | - ATR          |
 | - MACD         |  | - Bollinger    |
 | - Price trend  |  |   Band Width   |
 +----------------+  +----------------+
          |                  |
          +--------+---------+
                   |
                   v
        +----------------------+
        | Market Conditions    |
        |                      |
        | - Trend              |
        | - Volatility         |
        | - Market State       |
        +----------------------+
                   |
                   v
        +----------------------+
        | Technical Analysis   |
        | Results              |
        +----------------------+
                   |
                   v
        HYBRID AI DECISION ENGINE
```

Note: Volatility Analysis and Market Conditions are planned components. They are included to show the intended architecture, not the current implementation.

## 3. Component Responsibilities

### 3.1 Technical Indicators

File: `indicators.py`

Responsible for calculating mathematical indicators from historical market data.

It does not make trading decisions.

Its responsibility is to transform raw market prices into useful numerical information.

### 3.2 Trend Analysis

File: `trend_analysis.py`

Responsible for interpreting selected technical indicators to determine market direction.

It evaluates:

- Moving average relationships
- Price position relative to EMA 20
- MACD and signal-line relationships

It produces a structured trend analysis result.

### 3.3 Volatility Analysis

File: `volatility.py`

Planned responsibility:

- Calculate ATR.
- Calculate Bollinger Band width.
- Estimate historical volatility.
- Classify volatility conditions.

### 3.4 Market Conditions

File: `market_conditions.py`

Planned responsibility:

Combine trend and volatility information to identify broader market conditions.

For example:

- Strong upward trend with high volatility.
- Weak downward trend with low volatility.
- Sideways market with normal volatility.

## 4. Data Flow

The analysis process follows these steps:

1. The market data component supplies historical candle data.
2. The indicator module calculates technical indicators.
3. The trend analyzer interprets selected indicators.
4. The volatility analyzer evaluates price fluctuations.
5. The market conditions module combines the analysis results.
6. The resulting information is passed to the hybrid AI decision engine.

## 5. Integration with the Hybrid AI Engine

The Technical Analysis Engine will operate independently from the Machine Learning Engine.

The two components will eventually provide separate analysis results.

```text
        TECHNICAL ANALYSIS
                 |
                 v
       Technical Results
                 |
                 |
                 v
        +----------------+
        | Hybrid Decision|
        | Engine         |
        +----------------+
                 ^
                 |
                 |
          ML Predictions
                 ^
                 |
        MACHINE LEARNING
```

The Hybrid Decision Engine will evaluate both outputs and produce an overall simulated market decision.

The Technical Analysis Engine will not directly execute trades.

## 6. Important Engineering Considerations

### Historical Data Requirements

The current trend analyzer requires at least 200 candles because it uses EMA 200.

Insufficient historical data produces an `insufficient_data` response.

### Candle Completion

Analysis should use completed candles when producing decisions.

The current implementation reads the last row of the supplied DataFrame. Therefore, the calling component must ensure that the final row represents a completed candle.

### Data Quality

Market data should be checked for:

- Missing values
- Invalid prices
- Duplicate timestamps
- Incorrect chronological ordering

### Indicator Reliability

Technical indicators are derived from historical prices. They do not guarantee future market movements.

Their outputs should be treated as analytical features rather than certain predictions.

## 7. Future Architecture Enhancements

- Multi-timeframe trend analysis.
- ADX-based trend-strength measurement.
- Support and resistance analysis.
- Candlestick pattern recognition.
- Technical signal scoring.
- Indicator configuration management.
- Historical analysis caching.
- Analysis performance monitoring.