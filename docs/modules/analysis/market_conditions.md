# Market Conditions Analysis Module (`app/analysis/market_conditions.py`)

## 1. Overview

`MarketConditionsAnalyzer` combines independent `TrendAnalyzer` and `VolatilityAnalyzer` outputs into a single structured market-regime summary for downstream advisory engines and dashboards. It never executes trades.

## 2. Classification Rules

1. Run `TrendAnalyzer.analyze(data)`. If `status != "success"`, return `{"status": t["status"], "failed_component": "trend", "details": t}`.
2. Run `VolatilityAnalyzer.analyze(data)`. If `status != "success"`, return `{"status": v["status"], "failed_component": "volatility", "details": v}`.
3. If `volatility == "unavailable"` (e.g., flat zero-variance baseline), fail safely and return `status = "unavailable"` with `market_condition = "unavailable"` so downstream strategy evaluators never treat unmeasurable volatility as a valid directional regime.
4. If `volatility == "high"`, set `market_condition = "unstable"` (while still reporting underlying `market_direction`).
5. If `market_direction == "sideways"`, set `market_condition = "sideways"`.
6. Otherwise, set `market_condition = f"{'strong' if trend_strength == 'strong' else 'weak'}_{market_direction}"`.

## 3. Possible `market_condition` Values

| `market_condition` | `status` | Meaning |
|---|---|---|
| `strong_bullish` | `success` | All 4 bullish conditions agree under non-high volatility |
| `weak_bullish` | `success` | Bullish direction (`moderate` / `weak` agreement) under non-high volatility |
| `strong_bearish` | `success` | All 4 bearish conditions agree under non-high volatility |
| `weak_bearish` | `success` | Bearish direction (`moderate` / `weak` agreement) under non-high volatility |
| `sideways` | `success` | No clear directional trend under non-high volatility |
| `unstable` | `success` | High volatility regime (underlying `market_direction` preserved) |
| `unavailable` | `unavailable` | Volatility baseline unavailable (fail-closed for downstream evaluators) |

## 4. Usage & Tests

- Quickstart example: `python -m examples.demo`
- Automated tests: `pytest tests/analysis/test_analysis.py -v`
