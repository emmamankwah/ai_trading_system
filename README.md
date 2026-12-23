# AI Forex Trading System
### An Advanced Hybrid AI-Powered Forex Market Analysis and Paper-Trading Platform

**Project Name:** AI Forex  
**Programming Language:** Python  
**Backend:** FastAPI  
**Frontend:** React  
**Database:** PostgreSQL  
**Artificial Intelligence:** Machine Learning + Technical Analysis  
**Architecture:** Modular, Event-Driven Architecture  
**Trading Market:** Foreign Exchange (Forex)  
**Execution Environment:** Paper Trading / Simulation

---

# 1. Project Description

## Overview

AI Forex is an advanced AI-powered foreign exchange market analysis and automated paper-trading platform designed to continuously monitor forex markets, analyse market conditions, identify potential trading opportunities, generate trading decisions and manage simulated trading positions.

The system combines traditional technical analysis with machine learning to develop a hybrid intelligence engine capable of evaluating market behaviour using historical and real-time market data.

Unlike conventional rule-based trading bots that depend entirely on predefined conditions, AI Forex integrates multiple analytical components to evaluate market conditions and produce structured, explainable trading decisions.

The platform is designed around an event-driven architecture, allowing its components to communicate and respond to incoming market events without requiring constant manual intervention.

It also provides a real-time dashboard where users can monitor market prices, AI-generated signals, simulated positions, account performance, trading history and risk exposure.

**The initial implementation will use paper trading and simulated execution. It will not place real-money trades.**

---

# 2. Project Objectives

The primary objective is to develop an intelligent forex market analysis system capable of operating continuously and independently within a controlled simulation environment.

The system aims to:

1. Continuously monitor forex markets through live market data streaming.
2. Analyse market conditions using technical indicators.
3. Apply machine learning to identify patterns in historical market data.
4. Combine technical analysis and machine learning predictions.
5. Generate intelligent BUY, SELL and HOLD signals.
6. Evaluate trading opportunities using predefined risk-management policies.
7. Automatically execute approved simulated trades.
8. Monitor open simulated positions.
9. Manage stop-loss and take-profit conditions within the simulator.
10. Maintain trading records and portfolio information.
11. Provide a real-time dashboard for monitoring system activities.
12. Evaluate strategy performance through historical backtesting.

---

# 3. Core System Capabilities

## 3.1 Live Forex Market Monitoring

The system continuously monitors selected forex currency pairs and receives incoming market price updates.

Initial currency pairs:

- EUR/USD
- GBP/USD
- USD/JPY

Additional currency pairs can be introduced later.

Market data may include:

- Bid prices.
- Ask prices.
- Spread.
- Open prices.
- High prices.
- Low prices.
- Close prices.
- Timestamps.
- Tick updates.
- Historical price records.

The market data service will communicate with external market data providers through dedicated provider adapters.

A streaming component will process incoming updates asynchronously.

**Primary technologies:**
- Python
- asyncio
- WebSockets
- Pandas
- NumPy

## 3.2 Real-Time Market Analysis

The analysis engine evaluates changing market conditions using technical indicators and price behaviour.

The initial technical indicators include:

| Indicator | Description |
|---|---|
| RSI | Measures price momentum and identifies potentially overbought or oversold conditions. |
| MACD | Evaluates momentum and trend changes. |
| EMA | Identifies trends using exponentially weighted prices. |
| SMA | Calculates average price movement. |
| Bollinger Bands | Evaluates price volatility and relative price position. |
| ATR | Measures market volatility. |

The analysis engine transforms raw market data into structured features that can be consumed by the machine learning and decision engines.

## 3.3 Hybrid AI Intelligence

The intelligence layer combines technical analysis and machine learning.

It consists of three major components.

### A. Technical Analysis Agent

Responsible for evaluating market conditions using technical indicators.

Its responsibilities include:

- Trend identification.
- Momentum analysis.
- Volatility evaluation.
- Indicator interpretation.
- Technical signal generation.

### B. Machine Learning Agent

Responsible for identifying statistical patterns in historical market data.

The initial machine learning approach will use supervised learning.

Models to investigate include:

- Random Forest.
- Gradient Boosting.
- XGBoost.
- Neural Networks.

The initial prediction task will classify market conditions into:

- Bullish.
- Bearish.
- Neutral.

The ML engine will also evaluate model confidence and prediction quality.

Models will be evaluated using chronological validation and out-of-sample testing to reduce data leakage.

### C. Hybrid Decision Engine

The decision engine combines the outputs of the technical analysis and machine learning components.

It evaluates:

- Technical signals.
- ML predictions.
- Prediction confidence.
- Market volatility.
- Trend confirmation.
- Risk constraints.

Possible outputs:

- BUY
- SELL
- HOLD

The engine will also generate explanations describing why a particular decision was produced.

Example:

```json
{
    "currency_pair": "EUR/USD",
    "technical_signal": "BULLISH",
    "ml_prediction": "BULLISH",
    "confidence": 0.78,
    "final_decision": "HOLD",
    "reason": "Additional market confirmation required"
}
```

This is an illustrative output, not a live trading recommendation.

---

# 4. Risk Management Engine

The risk management engine is responsible for evaluating proposed simulated positions before execution.

It operates independently of the AI prediction engine.

Its responsibilities include:

- Position-size calculations.
- Maximum simulated exposure.
- Maximum permitted account drawdown.
- Stop-loss validation.
- Take-profit validation.
- Trading frequency limits.
- Open-position limits.
- Portfolio exposure monitoring.

The risk engine can reject a proposed trade even when the AI produces a BUY or SELL signal.

This separation ensures that the prediction engine cannot bypass risk-management restrictions.

---

# 5. Automated Paper-Trading Engine

The paper-trading engine simulates the execution and management of trading positions.

It receives approved decisions from the risk-management component.

Its responsibilities include:

1. Validate simulated trade instructions.
2. Simulate market order execution.
3. Account for bid-ask spreads.
4. Model transaction costs and slippage.
5. Create simulated positions.
6. Update open positions.
7. Evaluate stop-loss conditions.
8. Evaluate take-profit conditions.
9. Calculate realised and unrealised profit/loss.
10. Record completed transactions.

The trading engine will not directly interact with a real-money brokerage account.

### Simulated trade lifecycle

```text
AI SIGNAL GENERATED
        |
        v
RISK VALIDATION
        |
        v
TRADE APPROVED?
        |
   +----+----+
   |         |
  YES        NO
   |         |
   v         v
SIMULATE   REJECT
EXECUTION
   |
   v
CREATE POSITION
   |
   v
MONITOR POSITION
   |
   v
STOP LOSS / TAKE PROFIT
   |
   v
CLOSE POSITION
   |
   v
UPDATE PORTFOLIO
   |
   v
SAVE TRADE HISTORY
```

---

# 6. Trade Management System

The trade management service monitors all simulated open positions.

It tracks:

- Currency pair.
- Position direction.
- Entry price.
- Current price.
- Position size.
- Stop-loss price.
- Take-profit price.
- Unrealised profit/loss.
- Position status.
- Opening timestamp.
- Closing timestamp.

The service continuously evaluates whether positions satisfy their closing conditions.

It also updates portfolio performance whenever positions are opened or closed.

---

# 7. Real-Time Dashboard

The frontend provides a central interface for monitoring the entire system.

It will be developed using React.

### Dashboard components

**A. Overview**

Displays:

- Simulated account balance.
- Equity.
- Available simulated funds.
- Total open positions.
- Realised profit/loss.
- Unrealised profit/loss.

**B. Market Watch**

Displays:

- Currency pairs.
- Bid prices.
- Ask prices.
- Spreads.
- Price changes.
- Market status.

**C. Market Charts**

Displays:

- Candlestick charts.
- Historical price movements.
- Technical indicators.
- Market trends.
- AI-generated signals.

**D. AI Intelligence Monitor**

Displays:

- Technical analysis results.
- ML predictions.
- Prediction confidence.
- Final decisions.
- Decision explanations.

**E. Open Positions**

Displays:

- Active simulated positions.
- Entry prices.
- Current prices.
- Stop-loss levels.
- Take-profit levels.
- Unrealised profit/loss.

**F. Trade History**

Displays:

- Previous trades.
- Entry and exit prices.
- Trade direction.
- Position size.
- Closing reason.
- Realised profit/loss.

**G. Risk Monitor**

Displays:

- Current exposure.
- Account drawdown.
- Position limits.
- Risk-policy status.

**H. Performance Analytics**

Displays:

- Win rate.
- Total simulated returns.
- Average profit per trade.
- Average loss per trade.
- Maximum drawdown.
- Profit factor.
- Number of completed trades.

### Real-time communication

FastAPI WebSockets will provide communication between the backend and React frontend.

This allows the dashboard to receive updates without repeatedly refreshing the page.

---

# 8. System Architecture

AI Forex follows a modular, event-driven architecture.

Each major subsystem performs a specific responsibility and communicates with other components through defined interfaces.

### High-level architecture

```text
                  AI FOREX PLATFORM
                          |
          +---------------+---------------+
          |                               |
       FRONTEND                        BACKEND
        React                           FastAPI
          |                               |
          |                         API CONTROLLERS
          |                               |
          |                         CORE SERVICES
          |                               |
          |             +-----------------+----------------+
          |             |                 |                |
          |         MARKET DATA       INTELLIGENCE      DATABASE
          |             |                 |                |
          |         Collector         Technical        PostgreSQL
          |             |             Analysis             |
          |         Streaming              |               |
          |             |              ML Engine           |
          |         Processor              |               |
          |             |             Decision Engine      |
          |             |                  |               |
          |             +------------------+               |
          |                                |                |
          |                         RISK MANAGEMENT         |
          |                                |                |
          |                         PAPER EXECUTOR          |
          |                                |                |
          |                         TRADE MANAGER           |
          |                                |                |
          +------------ WEBSOCKETS -------+----------------+
```

### Architectural principles

1. Separation of concerns.
2. Independent and reusable modules.
3. Asynchronous processing.
4. Event-driven communication.
5. Centralised configuration.
6. Persistent database storage.
7. Independent risk validation.
8. Testable AI components.
9. Explainable trading decisions.
10. Fault tolerance and error handling.

---

# 9. Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Programming | Python | Main application language |
| Backend | FastAPI | Backend API |
| Frontend | React | User interface |
| Database | PostgreSQL | Persistent storage |
| ORM | SQLAlchemy | Database interaction |
| Data processing | Pandas | Market data processing |
| Numerical computing | NumPy | Mathematical calculations |
| Machine learning | Scikit-learn | Predictive models |
| Advanced ML | PyTorch | Deep learning experiments |
| Technical analysis | pandas-ta | Indicator calculations |
| Real-time communication | WebSockets | Live updates |
| Asynchronous processing | asyncio | Concurrent operations |
| Background tasks | Celery | Background processing |
| Message broker/cache | Redis | Event distribution and caching |
| Visualisation | Plotly | Financial charts |
| Testing | Pytest | Automated testing |
| Environment management | python-dotenv | Environment configuration |
| Version control | Git | Source code management |

---

# 10. Project Folder Structure

The project will use a modular folder structure.

```text
AI_FOREX/
│
├── app/
│   │
│   ├── main.py
│   │
│   ├── api/
│   │   ├── routes/
│   │   │   ├── market.py
│   │   │   ├── signals.py
│   │   │   ├── trades.py
│   │   │   ├── portfolio.py
│   │   │   └── analytics.py
│   │   │
│   │   ├── websocket.py
│   │   └── dependencies.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── events.py
│   │
│   ├── market_data/
│   │   ├── collector.py
│   │   ├── streaming.py
│   │   ├── processor.py
│   │   ├── historical.py
│   │   └── providers/
│   │
│   ├── analysis/
│   │   ├── indicators.py
│   │   ├── trend_analysis.py
│   │   ├── volatility.py
│   │   └── market_conditions.py
│   │
│   ├── ml/
│   │   ├── features.py
│   │   ├── training.py
│   │   ├── prediction.py
│   │   ├── evaluation.py
│   │   └── model_manager.py
│   │
│   ├── intelligence/
│   │   ├── technical_agent.py
│   │   ├── ml_agent.py
│   │   └── decision_engine.py
│   │
│   ├── risk/
│   │   ├── risk_manager.py
│   │   ├── position_sizing.py
│   │   └── exposure.py
│   │
│   ├── trading/
│   │   ├── simulator.py
│   │   ├── trade_manager.py
│   │   ├── portfolio.py
│   │   └── execution_models.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── repositories/
│   │
│   └── services/
│       ├── market_service.py
│       ├── trading_service.py
│       └── analytics_service.py
│
├── frontend/
│
├── models/
│   └── trained_models/
│
├── notebooks/
│
├── tests/
│   ├── test_market_data.py
│   ├── test_indicators.py
│   ├── test_ml.py
│   ├── test_risk.py
│   └── test_trading.py
│
├── scripts/
│
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── LICENSE
```

---

# 11. Database Design

PostgreSQL will be the primary database.

The database will maintain historical information and system state.

Initial database entities:

| Table | Purpose |
|---|---|
| market_prices | Stores market price records |
| currency_pairs | Stores supported forex pairs |
| market_indicators | Stores calculated technical indicators |
| ml_predictions | Stores ML predictions |
| trading_signals | Stores generated trading signals |
| simulated_trades | Stores executed simulated trades |
| open_positions | Stores currently active positions |
| trade_history | Stores completed trades |
| portfolios | Stores simulated account information |
| risk_events | Stores risk-management decisions |
| model_versions | Tracks trained ML models |

Database operations will be handled through SQLAlchemy repositories.

Database migrations will be managed using Alembic.

---

# 12. API Design

FastAPI will expose endpoints for the frontend and internal services.

The following are planned API endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/market/prices | Retrieve current prices |
| GET | /api/market/history | Retrieve historical prices |
| GET | /api/market/pairs | Retrieve supported pairs |
| GET | /api/signals | Retrieve AI signals |
| GET | /api/trades | Retrieve trade history |
| GET | /api/trades/open | Retrieve open positions |
| GET | /api/portfolio | Retrieve portfolio information |
| GET | /api/analytics/performance | Retrieve performance statistics |
| GET | /api/risk/status | Retrieve risk status |
| WS | /ws/market | Receive market updates |
| WS | /ws/dashboard | Receive dashboard updates |

These endpoints describe the intended API design. They will be implemented progressively.

---

# 13. Development Roadmap

The project will be developed in phases.

## Phase 1: Project Foundation

- Create project structure.
- Set up Python environment.
- Configure FastAPI.
- Configure PostgreSQL.
- Establish application configuration.
- Implement logging and error handling.

## Phase 2: Forex Market Data Engine

- Integrate a market data provider.
- Collect historical forex prices.
- Implement live price streaming.
- Process incoming market updates.
- Handle connection interruptions.
- Store market data.

## Phase 3: Technical Analysis Engine

- Implement RSI.
- Implement MACD.
- Implement EMA and SMA.
- Implement Bollinger Bands.
- Implement ATR.
- Develop trend analysis.
- Develop volatility analysis.

## Phase 4: Machine Learning Engine

- Prepare historical datasets.
- Perform feature engineering.
- Develop training pipelines.
- Train classification models.
- Evaluate model performance.
- Implement prediction services.
- Track model versions.

## Phase 5: Hybrid Intelligence Engine

- Implement the technical analysis agent.
- Implement the ML agent.
- Develop the decision engine.
- Combine analytical outputs.
- Generate confidence estimates.
- Produce explainable decisions.

## Phase 6: Risk Management

- Implement position sizing.
- Establish simulated exposure limits.
- Implement stop-loss validation.
- Implement take-profit validation.
- Develop drawdown monitoring.
- Implement trade rejection rules.

## Phase 7: Backtesting Engine

- Develop historical simulation.
- Simulate transaction costs.
- Model spreads and slippage.
- Evaluate trading strategies.
- Calculate performance metrics.
- Prevent look-ahead bias.

## Phase 8: Paper-Trading Engine

- Implement simulated order execution.
- Create simulated positions.
- Monitor active positions.
- Implement position closing.
- Calculate realised and unrealised P/L.
- Maintain trade history.

## Phase 9: Backend Integration

- Integrate application services.
- Implement REST APIs.
- Implement WebSockets.
- Connect database repositories.
- Implement background processing.
- Add automated tests.

## Phase 10: Frontend Development

- Develop dashboard layout.
- Implement market watch.
- Integrate candlestick charts.
- Display AI predictions.
- Display open positions.
- Display trading history.
- Display portfolio performance.
- Integrate WebSocket updates.

## Phase 11: Testing and Optimisation

- Unit testing.
- Integration testing.
- ML model evaluation.
- Backtesting validation.
- Streaming performance testing.
- Failure recovery testing.
- Dashboard optimisation.

---

# 14. Performance Evaluation

The system will be evaluated using quantitative performance metrics.

Important metrics include:

| Metric | Purpose |
|---|---|
| Win Rate | Percentage of profitable completed trades |
| Profit Factor | Gross profit divided by gross loss |
| Maximum Drawdown | Largest peak-to-trough decline |
| Sharpe Ratio | Risk-adjusted performance measure |
| Average Profit | Average profit per winning trade |
| Average Loss | Average loss per losing trade |
| Total Return | Overall simulated account return |
| Prediction Accuracy | Classification accuracy of the ML model |

Prediction accuracy and trading profitability will be evaluated separately.

A model that predicts market direction accurately does not necessarily produce a profitable trading strategy after transaction costs.

---

# 15. Reliability and Security

The platform will incorporate several engineering safeguards.

- Secure environment-variable management.
- No hardcoded credentials.
- Input validation.
- Database transaction management.
- Structured logging.
- WebSocket reconnection handling.
- Duplicate-event protection.
- Model version tracking.
- Risk-policy enforcement.
- Emergency simulation shutdown.
- Automated testing.

The paper-trading environment will remain isolated from real brokerage execution.

---

# 16. Installation and Setup

### Requirements

- Python 3.11 or later.
- Node.js.
- PostgreSQL.
- Git.
- Visual Studio Code or another IDE.

### Step 1: Clone the project

```bash
git clone <repository-url>

cd AI_FOREX
```

### Step 2: Create a virtual environment

```bash
python -m venv venv
```

Activate on Windows:

```bash
venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file.

```env
APP_NAME=AI_FOREX
APP_ENV=development
DEBUG=True

DATABASE_URL=postgresql://username:password@localhost:5432/ai_forex

TRADING_MODE=paper

DEFAULT_CURRENCY_PAIR=EURUSD

LOG_LEVEL=INFO
```

Replace the database credentials with your local PostgreSQL configuration.

### Step 5: Start the backend

```bash
uvicorn app.main:app --reload
```

The backend will be accessible locally at:

```text
http://127.0.0.1:8000
```

FastAPI documentation:

```text
http://127.0.0.1:8000/docs
```

### Step 6: Start the frontend

Once the React application has been created:

```bash
cd frontend

npm install

npm run dev
```

---

# 17. Future Improvements

Potential future development areas include:

- Advanced time-series forecasting.
- Deep learning architectures.
- Reinforcement learning research in simulation.
- Multiple timeframe analysis.
- Advanced market-regime detection.
- Economic calendar integration.
- Financial news sentiment analysis.
- Improved model explainability.
- Distributed market data processing.
- Advanced portfolio analytics.

These improvements will be introduced only after the foundational system has been tested.

---

# 18. Project Scope and Limitations

AI Forex is an educational and software engineering project focused on automated market analysis, machine learning, quantitative research and simulated trading.

The project does not guarantee profitable predictions or trading results.

Forex markets are volatile, and historical performance does not guarantee future results.

The system will initially operate using historical and live market data with simulated execution. It will not place real-money orders.

---

# 19. Project Vision

The long-term vision is to develop a sophisticated, modular AI-powered forex research and trading simulation platform capable of continuously analysing financial markets, learning from historical market behaviour, evaluating trading opportunities and managing simulated portfolios.

The system will bring together:

- Artificial intelligence.
- Machine learning.
- Quantitative analysis.
- Financial data engineering.
- Backend engineering.
- Real-time communication.
- Database management.
- Frontend development.

The result will be a complete end-to-end software engineering project demonstrating how intelligent financial analysis systems can be designed, implemented, tested and evaluated.

---

**Project Name:** AI Forex  
**Category:** Artificial Intelligence / FinTech / Algorithmic Trading Research  
**Primary Language:** Python  
**Architecture:** Modular Event-Driven Architecture  
**Status:** Initial Development  
**Execution Environment:** Paper Trading

*Building intelligent financial software through data, machine learning and engineering.*
---

## Quick Start (analysis modules)

```powershell
./build.ps1   # install deps, run tests, run demo
```

