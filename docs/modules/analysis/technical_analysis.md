# Technical Indicators & Trend Analysis (`app/analysis/indicators.py`, `trend_analysis.py`)

## 1. Overview

The technical indicators and trend analysis components extract numerical features and directional trend classifications from validated Forex OHLC candle data. They operate purely on historical candles and never generate broker orders.

## 2. Technical Indicators (`app/analysis/indicators.py`)

All indicator functions validate that `period > 0` (raising `ValueError` otherwise) and handle empty inputs safely without raising `IndexError`.

| Indicator | Function Signature | Notes |
|---|---|---|
| SMA | `sma(series, period)` | Rolling arithmetic mean (`min_periods=period`) |
| EMA | `ema(series, period)` | Exponential moving average (`adjust=False`, `min_periods=period`) |
| RSI | `rsi(series, period=14)` | Wilder smoothing (`alpha=1/period`); flat series (`avg_gain == 0` and `avg_loss == 0`) returns `50.0`; zero loss with positive gain returns `100.0`; zero gain with positive loss returns `0.0` |
| MACD | `macd(series, fast=12, slow=26, signal=9)` | Requires `0 < fast < slow` and `signal > 0`; returns DataFrame(`macd`, `signal`, `histogram`) |
| Bollinger Bands | `bollinger_bands(series, period=20, std_dev=2.0, ddof=0)` | Requires `period > 0`, `std_dev > 0`, `ddof in {0, 1}`; defaults to `ddof=0` |
| ATR | `atr(high, low, close, period=14)` | Wilder smoothing (`alpha=1/period`) of True Range; returns empty float `Series` on empty input |

## 3. Input Validation (`app/analysis/validation.py`)

`validate_ohlc(data, required=("high", "low", "close"), *, max_rows=500_000, validate_timestamps=True)` enforces:
- Input is a non-empty `pandas.DataFrame` within `max_rows`.
- Required columns exist, contain no `NaN`/missing values, convert cleanly to finite positive floats (`> 0`).
- `high >= low` across all rows.
- `low <= close <= high` when `high`, `low`, `close` are present.
- `low <= open <= high` (and positive finite `open`) whenever an `open` column is present.
- When `validate_timestamps=True` and a `"timestamp"` column or `DatetimeIndex` is present, timestamps must contain no `NaT`/nulls and be strictly monotonically increasing with no duplicates. Integer-indexed DataFrames remain supported.

## 4. Trend Analysis (`app/analysis/trend_analysis.py`)

`TrendAnalyzer.analyze(data)` requires at least `MIN_CANDLES = 200` valid candles and evaluates four independent bullish (`>`) and four independent bearish (`<`) conditions on the latest completed candle:

| # | Bullish Condition (`>`) | Bearish Condition (`<`) |
|---|---|---|
| 1 | `EMA 20 > EMA 50` | `EMA 20 < EMA 50` |
| 2 | `EMA 50 > EMA 200` | `EMA 50 < EMA 200` |
| 3 | `Close > EMA 20` | `Close < EMA 20` |
| 4 | `MACD > Signal` | `MACD < Signal` |

Because bullish and bearish checks are evaluated symmetrically using strict inequalities, flat or tied prices yield `bullish=0, bearish=0`, which classifies cleanly as `("sideways", "weak")` rather than falsely scoring bearish.

### Classification Rules
- `bullish >= 3` and `bullish > bearish` -> `trend = "bullish"`, `strength = "strong"` (4) or `"moderate"` (3).
- `bearish >= 3` and `bearish > bullish` -> `trend = "bearish"`, `strength = "strong"` (4) or `"moderate"` (3).
- Otherwise -> `trend = "sideways"`, `strength = "weak"`.

## 5. Tests

Covered in `tests/analysis/test_analysis.py` (`pytest tests/analysis/test_analysis.py -v`).
