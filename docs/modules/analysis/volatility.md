# Volatility Analysis Module (`app/analysis/volatility.py`)

## 1. Overview

`VolatilityAnalyzer` measures the magnitude and relative regime of Forex price fluctuations independently from `TrendAnalyzer`. It supplies volatility measurements and regime labels to `MarketConditionsAnalyzer` and downstream risk/strategy layers without making trading decisions.

## 2. Volatility Measurements

| Metric | Definition | Convention |
|---|---|---|
| **ATR** | Wilder-smoothed Average True Range (`atr_period=14`) | `ewm(alpha=1/period, adjust=False)` |
| **ATR %** | `(ATR / latest_close) * 100` | Relative price movement percentage |
| **Bollinger Band Width (BBW)** | `((upper - lower) / middle) * 100` (`bb_period=20`, `std_dev=2.0`) | Uses `bollinger_bands(..., ddof=0)` |
| **Historical Volatility (HV)** | `std(ln(close_t / close_{t-1}), window=hv_period, ddof=1) * 100` | Sample std (`ddof=1`) per candle (not annualized) |
| **Baseline Volatility** | Median of the preceding `baseline_window` (default `100`) HV values | Excludes latest bar to prevent self-bias |

## 3. Input Validation & Data Requirements

- Validates input via `app/analysis/validation.py` (`validate_ohlc`), enforcing non-empty OHLC DataFrame, positive finite prices, `high >= low`, `low <= close <= high`, `low <= open <= high` (if `open` exists), `max_rows` cap, and optional timestamp monotonicity/uniqueness.
- Minimum required candles: `max(hv_period + baseline_window + 1, atr_period, bb_period)` (`121` with defaults; requires `hv_period >= 2` since sample `ddof=1` requires at least 2 returns). Returns `{"status": "insufficient_data", ...}` if fewer bars are supplied.

## 4. Volatility Classification

| Condition | Classification |
|---|---|
| `baseline <= 0` or `NaN` (e.g., flat constant series) | `"unavailable"` |
| `hv < low_ratio * baseline` (default `< 0.75 * baseline`) | `"low"` |
| `hv > high_ratio * baseline` (default `> 1.50 * baseline`) | `"high"` |
| Otherwise | `"normal"` |

## 5. Tests

Covered in `tests/analysis/test_analysis.py` (`pytest tests/analysis/test_analysis.py -v`).
