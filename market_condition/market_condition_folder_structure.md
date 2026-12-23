# Market Conditions Analysis Folder Structure

## 1. Current Project Structure

```text
AI_FOREX/
│
├── app/
│   │
│   ├── analysis/
│   │   │
│   │   ├── __init__.py
│   │   │
│   │   ├── indicators.py
│   │   │
│   │   ├── trend_analysis.py
│   │   │
│   │   ├── volatility.py
│   │   │
│   │   ├── market_conditions.py
│   │   │
│   │   ├── support_resistance.py
│   │   │
│   │   ├── candlestick_patterns.py
│   │   │
│   │   ├── signal_generator.py
│   │   │
│   │   ├── README.md
│   │   │
│   │   ├── ARCHITECTURE.md
│   │   │
│   │   └── STRUCTURE.md
│   │
│   └── ...
│
├── tests/
│   │
│   └── analysis/
│       │
│       ├── __init__.py
│       │
│       ├── test_indicators.py
│       │
│       ├── test_trend_analysis.py
│       │
│       ├── test_volatility.py
│       │
│       └── test_market_conditions.py
│
├── models/
│
├── notebooks/
│
├── scripts/
│
├── frontend/
│
├── requirements.txt
│
├── .env.example
│
├── .gitignore
│
└── README.md
```

## 2. File Responsibilities

| File | Responsibility |
|---|---|
| `indicators.py` | Calculates reusable technical indicators |
| `trend_analysis.py` | Identifies market direction and trend strength |
| `volatility.py` | Measures market price volatility |
| `market_conditions.py` | Combines trend and volatility analysis |
| `support_resistance.py` | Identifies potential support and resistance levels |
| `candlestick_patterns.py` | Detects candlestick patterns |
| `signal_generator.py` | Combines technical-analysis outputs into preliminary signals |

## 3. Testing Structure

```text
tests/
└── analysis/
    ├── test_indicators.py
    ├── test_trend_analysis.py
    ├── test_volatility.py
    └── test_market_conditions.py
```

Each analysis module should have a corresponding test file.

Tests should cover:

- Normal input.
- Insufficient historical data.
- Missing values.
- Invalid prices.
- Expected classifications.
- Unexpected or boundary conditions.

## 4. Dependencies Between Modules

```text
indicators.py
     |
     +----------------------+
     |                      |
     v                      v
trend_analysis.py      volatility.py
     |                      |
     +----------+-----------+
                |
                v
      market_conditions.py
                |
                v
       signal_generator.py
```

`market_conditions.py` depends on the trend and volatility analyzers.

The signal generator will eventually consume the results from multiple analysis modules.

## 5. Development Order

The technical analysis components are developed in this order:

| Stage | Module | Status |
|---|---|---|
| 1 | `indicators.py` | Implemented |
| 2 | `trend_analysis.py` | Implemented |
| 3 | `volatility.py` | Implemented |
| 4 | `market_conditions.py` | Implemented |
| 5 | `support_resistance.py` | Planned |
| 6 | `candlestick_patterns.py` | Planned |
| 7 | `signal_generator.py` | Planned |

## 6. Running Tests

Run all analysis tests:

```bash
pytest tests/analysis/ -v
```

Run an individual test:

```bash
pytest tests/analysis/test_market_conditions.py -v
```

## 7. Structure Design Goal

The analysis directory should contain independent, reusable components.

Each module should perform one primary analytical responsibility and return structured results that other modules can consume.

This allows the technical-analysis system to grow without placing all calculations and decision logic inside one large Python file.