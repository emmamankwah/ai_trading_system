# Market Conditions Engine Architecture

The engine combines the results of `TrendAnalyzer` and `VolatilityAnalyzer`.

```text
OHLC data -> TrendAnalyzer ----+
          -> VolatilityAnalyzer +-> MarketConditionsAnalyzer -> result dict
```

## Rules
1. If either component returns `insufficient_data`, that status is returned with `failed_component`.
2. Volatility `high` -> `unstable` (direction is still reported).
3. Sideways trend -> `sideways`.
4. Otherwise `strong_<direction>` (4 agreeing conditions) or `weak_<direction>`.

The engine never executes trades.
