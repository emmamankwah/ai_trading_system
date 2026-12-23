# Analysis Module Structure

## 1. Current Structure

```text
app/
│
└── analysis/
    │
    ├── __init__.py
    │
    ├── indicators.py
    │
    ├── trend_analysis.py
    │
    ├── README.md
    │
    ├── ARCHITECTURE.md
    │
    └── STRUCTURE.md
```

## 2. Planned Structure

As the technical analysis engine grows, we will organise it as follows:

```text
app/
│
└── analysis/
    │
    ├── __init__.py
    │
    ├── indicators.py
    │
    ├── trend_analysis.py
    │
    ├── volatility.py
    │
    ├── market_conditions.py
    │
    ├── support_resistance.py
    │
    ├── candlestick_patterns.py
    │
    ├── signal_generator.py
    │
    ├── README.md
    │
    ├── ARCHITECTURE.md
    │
    └── STRUCTURE.md
```

## 3. File Responsibilities

| File | Responsibility |
|---|---|
| `__init__.py` | Marks the directory as a Python package |
| `indicators.py` | Calculates technical indicators |
| `trend_analysis.py` | Identifies bullish, bearish and sideways trends |
| `volatility.py` | Analyses market volatility |
| `market_conditions.py` | Combines trend and volatility information |
| `support_resistance.py` | Identifies potential support and resistance levels |
| `candlestick_patterns.py` | Identifies recognised candlestick patterns |
| `signal_generator.py` | Converts analysis results into structured technical signals |
| `README.md` | Documents the module |
| `ARCHITECTURE.md` | Explains the module architecture |
| `STRUCTURE.md` | Documents the directory organisation |

## 4. Module Dependencies

The intended dependency flow is:

```text
indicators.py
     |
     +----------------------+
     |                      |
     v                      v
trend_analysis.py    volatility.py
     |                      |
     +----------+-----------+
                |
                v
       market_conditions.py
                |
       +--------+---------+
       |                  |
       v                  v
support_resistance.py  candlestick_patterns.py
       |                  |
       +--------+---------+
                |
                v
       signal_generator.py
```

The modules should remain independently testable.

## 5. Testing Structure

The analysis tests will be organised separately from the implementation.

```text
tests/
│
└── analysis/
    │
    ├── __init__.py
    │
    ├── test_indicators.py
    │
    ├── test_trend_analysis.py
    │
    ├── test_volatility.py
    │
    ├── test_market_conditions.py
    │
    └── test_signal_generator.py
```

Each test file will verify the behaviour of its corresponding analysis component.