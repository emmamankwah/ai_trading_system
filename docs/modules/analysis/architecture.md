# Analysis Module Architecture (`app/analysis/`)

## 1. Overview

`app/analysis/` is the deterministic technical analysis engine of the AI Forex Trading System. It transforms validated historical OHLC candle data into technical indicators, trend classifications, volatility classifications, and composite market-condition regimes.

**Safety Boundary**: `app/analysis/` performs pure analytical computations only. It has zero broker dependencies, zero LLM calls, and never executes or authorizes trades.

## 2. Module Layout & Implementation Status

```text
app/analysis/
├── __init__.py            # Public exports (indicators + analyzers)
├── validation.py          # OHLC & optional timestamp structural validator
├── indicators.py          # Pure pandas/numpy SMA, EMA, RSI, MACD, Bollinger Bands, ATR
├── trend_analysis.py      # 4-condition EMA20/50/200 + MACD trend classifier
├── volatility.py          # ATR, BBW, rolling log-return HV & baseline classifier
└── market_conditions.py   # Composite trend + volatility regime classifier
```

| Component | File | Status |
|---|---|---|
| OHLC Validation | `app/analysis/validation.py` | Implemented (hardened in Phase 0) |
| SMA, EMA, RSI, MACD, Bollinger Bands, ATR | `app/analysis/indicators.py` | Implemented (hardened in Phase 0) |
| Trend Analysis | `app/analysis/trend_analysis.py` | Implemented (flat-series fix in Phase 0) |
| Volatility Analysis | `app/analysis/volatility.py` | Implemented |
| Market Conditions | `app/analysis/market_conditions.py` | Implemented (`unavailable` handling in Phase 0) |
| Support & Resistance Zones | `app/analysis/support_resistance.py` | Planned (Phase 2) |
| Candlestick Patterns | `app/analysis/candlestick_patterns.py` | Planned (Phase 2) |
| Typed `TechnicalAnalyzer` Facade | `app/analysis/technical_analyzer.py` | Planned (Phase 2) |

## 3. Data Flow

```text
Completed Historical OHLC DataFrame
        │
        ▼
  validation.py (validate_ohlc)
        │
        ▼
  indicators.py (SMA, EMA, RSI, MACD, BB, ATR)
        │
   ┌────┴──────────────┐
   ▼                   ▼
TrendAnalyzer    VolatilityAnalyzer
   │                   │
   └─────────┬─────────┘
             ▼
  MarketConditionsAnalyzer
             │
             ▼
  Downstream Strategy / Decision Pipeline (Read-Only Advisory Input)
```

## 4. Canonical Numerical & Engineering Conventions

- **Completed-Candle Invariant**: Analyzers read `.iloc[-1]`. Callers MUST pass chronologically ordered, completed candles only (`is_complete=True`) to avoid repainting and look-ahead bias.
- **Warm-Up Requirements**:
  - `TrendAnalyzer`: minimum `200` candles (`EMA 200`).
  - `VolatilityAnalyzer`: minimum `hv_period + baseline_window + 1` candles (`121` default).
- **Smoothing & Standard Deviation Conventions**:
  - `ema` and `macd`: exponential moving average with `adjust=False`, `min_periods=period`.
  - `rsi` and `atr`: Wilder smoothing via `ewm(alpha=1 / period, adjust=False, min_periods=period)`.
  - `bollinger_bands`: defaults to population standard deviation (`ddof=0`, standard Bollinger convention; configurable via `ddof` parameter).
  - `VolatilityAnalyzer` historical volatility: sample standard deviation (`ddof=1`) of rolling logarithmic returns.
- **No `pandas-ta` Dependency**: All indicators are implemented directly in `pandas`/`numpy` for deterministic reproducibility and zero third-party indicator breakage.

## 5. Testing

Automated tests live in `tests/analysis/test_analysis.py`. Run locally with:

```powershell
pytest tests/analysis/test_analysis.py -v
```
