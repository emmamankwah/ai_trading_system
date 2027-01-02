# AI Forex Trading System

### A hybrid AI-assisted Forex analysis and **demo-only** trading platform (Python · MetaTrader 5 · FastAPI · PostgreSQL · React)

> [!IMPORTANT]
> **DEMO / PAPER ONLY.** The system supports exactly two execution modes: `paper_sim` (in-process simulator) and `demo_mt5` (a MetaTrader 5 **demo** account via an isolated gateway). There is **no live-trading path**, and live trading will not be enabled without explicit human approval.

**Status:** Active development. Analysis, ML, risk, paper execution, MT5 demo execution, API and dashboard are implemented and tested.
**Pairs:** EUR/USD, GBP/USD, USD/JPY (M15)
**Python:** 3.12+ (CI runs 3.13)

---

## 1. What the system does

The platform watches selected Forex pairs, analyses them with deterministic technical analysis plus a machine-learning classifier, fuses those views into a trade proposal, and then passes every proposal through an **independent, deterministic risk engine** and a **human approval step** before anything is executed on a paper or demo account.

```text
Market data (MT5 demo feed / replay)
   → Validation (reject stale / invalid ticks)
   → Technical, fundamental (calendar) & ML analysis
   → Hybrid decision engine → unsigned TradeProposal (no lot size)
   → Independent strategy evaluator
   → Human-in-the-loop approval + kill-switch check
   → Deterministic risk engine (gates, sizing) → signed single-use approval token
   → Order manager → Paper simulator  OR  MT5 demo gateway
   → Position monitor, reconciliation, hash-chained audit log
   → FastAPI REST + WebSocket → React dashboard
```

**Key design principle:** AI components can only *propose*. They never size positions, never sign approvals, and cannot import execution or broker code.

---

## 2. Architecture

| Layer | Location | Responsibility |
|---|---|---|
| Domain models | `app/domain/` | Pure Pydantic/Decimal types (market, risk, execution, events). No internal dependencies. |
| Core | `app/core/` | Config, logging, clock, crypto (Ed25519), in-process event bus |
| Market data | `app/market_data/` | MT5 feed client, historical replay feed, candle builder, tick validator, DST-safe sessions, economic calendar |
| Analysis | `app/analysis/` | Indicators (RSI, MACD, EMA/SMA, Bollinger, ATR), trend, volatility, support/resistance, market conditions |
| ML | `app/ml/` | Feature extraction, forward-return labeling, pure-NumPy softmax classifier, scaler, trainer, chronological validation, drift monitor, SHA-256-verified model registry |
| Agents | `app/agents/` | Technical, ML and fundamental agents; LLM gateway with budget and circuit breaker (**disabled by default**); template explainer |
| Strategies | `app/strategies/` | Hybrid decision engine, proposal generator, SL/TP geometry, independent evaluator |
| Risk | `app/risk/` | Deterministic risk engine, `ROUND_FLOOR` Decimal position sizing, versioned policy loader, 4-state kill switch |
| Execution | `app/execution/` | Order manager, HITL approvals, cost model, paper simulator, MT5 demo adapter, position monitor, trade reports |
| Portfolio | `app/portfolio/` | Balance, equity, exposure, drawdown anchors |
| Monitoring | `app/monitoring/` | Watchdogs, clock-drift watchdog, broker reconciliation, alerts |
| Persistence | `app/db/`, `alembic/` | SQLAlchemy async models, repositories, hash-chained audit log, migrations |
| API | `app/api/` | FastAPI app factory, auth (sessions, CSRF, OTP, RBAC), REST routes under `/api/v1`, dashboard WebSocket |
| Backtesting | `app/backtesting/` | Replay-based backtest runner |
| MT5 gateway | `services/mt5_gateway/` | **Separate Windows process** — the only code that imports `MetaTrader5`. Demo-account guard, replay ledger, reconciler. |
| Frontend | `frontend/` | React + TypeScript + Vite dashboard |

### Enforced boundaries (import-linter)

1. Domain has no internal app dependencies.
2. Risk engine never imports API, strategies, agents, execution or MetaTrader5.
3. API never imports MetaTrader5.
4. Analysis and market data never import MetaTrader5 or API.
5. ML, strategies and agents never import execution, API, gateway or MetaTrader5.
6. Execution never imports MetaTrader5 directly (it talks to the gateway over loopback IPC).

Further design detail: [docs/architecture/mission_001_architecture.md](docs/architecture/mission_001_architecture.md) and [docs/adr/](docs/adr/).

---

## 3. Safety model

| Control | Implementation |
|---|---|
| Execution modes | `paper_sim` and `demo_mt5` only; `live_trading_enabled = false` |
| Demo-account enforcement | Gateway rejects any account whose trade mode is not DEMO (hardcoded, not configurable) and checks allow-listed servers/logins |
| Risk approval | Risk engine signs a **single-use, 5-second Ed25519 token**; the gateway verifies it and records it in a replay ledger |
| Human in the loop | Operator approval required; AI agents cannot authorise their own trades |
| Kill switch | 4-state controller plus fail-closed OS sentinel file (`KILL_SWITCH_SENTINEL_PATH`); `scripts/kill_switch.py` CLI; dashboard emergency flatten |
| Data quality | Stale, corrupted or out-of-order ticks are rejected; trading blocked during calendar blackout windows |
| Failure handling | Execution timeouts map to `UNKNOWN_RECONCILING` with **no blind retries**; reconciliation mismatch locks trading out |
| Credentials | Never hardcoded; MT5 credentials live only in `.env.mt5` read by the gateway process, never by FastAPI or agents |
| API surface | No order-placement or risk-policy-edit endpoints on FastAPI; loopback binding by default |
| Audit | SHA-256 hash-chained audit log; verify with `scripts/verify_audit_chain.py` |
| Model integrity | Models stored as JSON with SHA-256 verification; no `pickle`/`joblib` anywhere |

### Risk policy (`config/risk_policy.yaml`)

| Limit | Default |
|---|---|
| Risk per trade | 0.5% of equity |
| Max total open risk | 2.5% |
| Max pair / currency / correlated-cluster exposure | 1.0% / 1.5% / 1.5% |
| Max effective leverage | 5× |
| Daily / weekly / max drawdown breakers | 2% / 4% / 8% |
| Max open positions | 3 |
| Minimum net reward:risk | 1.5 |
| Stop-loss distance | 10–150 pips |
| Order rate limits | 2/min, 6/hour, 12/day; 30-min cooldown after a stop-out |

> [!WARNING]
> The policy is currently marked `approved_by_human: "PENDING_HUMAN_RATIFICATION"`. It must be reviewed and ratified by the operator.

---

## 4. Technology stack

| Area | Technology |
|---|---|
| Language | Python 3.12+ |
| Numerics / data | NumPy, pandas, `Decimal` for all money math |
| ML | Pure-NumPy softmax classifier (no scikit-learn/PyTorch dependency) |
| Backend | FastAPI, Uvicorn, Pydantic v2, pydantic-settings |
| Database | PostgreSQL 16, SQLAlchemy 2 (async, asyncpg), Alembic |
| Crypto | `cryptography` (Ed25519 signing, hashing) |
| Broker | MetaTrader 5 Python package (gateway only, Windows) |
| Frontend | React, TypeScript, Vite, Vitest |
| Quality | pytest, ruff, mypy, import-linter, bandit, pip-audit, gitleaks (CI) |

---

## 5. Getting started (Windows)

### Prerequisites
- Python 3.12+ and Node.js
- PostgreSQL 16 (optional — the API falls back to an in-memory auth store)
- MetaTrader 5 terminal logged into a **demo** account (only for `demo_mt5`)

### 5.1 Install

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend; npm install; cd ..
Copy-Item .env.example .env   # then edit local values
```

Optional database setup:

```powershell
.\.venv\Scripts\alembic upgrade head
```

### 5.2 Run the dashboard (paper mode)

```powershell
.\scripts\start_local_dashboard.ps1
```

You will be prompted for a temporary local operator password (not saved to disk). Then open:

- Landing page: http://127.0.0.1:5173/
- Dashboard: http://127.0.0.1:5173/overview
- API docs: http://127.0.0.1:8000/docs

### 5.3 Run with the MT5 demo gateway

```powershell
# one-time: demo gateway deps and config
.\.venv\Scripts\python.exe -m pip install -r requirements-mt5.txt
Copy-Item .env.mt5.example .env.mt5          # fill in DEMO server + login
.\.venv\Scripts\python.exe -m scripts.provision_mt5_ipc_keys   # creates .env.risk.local

# shell 1: gateway (127.0.0.1:8787)
.\.venv\Scripts\python.exe -m scripts.run_mt5_gateway

# shell 2: dashboard
.\scripts\start_local_dashboard.ps1 -EnableMt5Feed            # demo market data only
.\scripts\start_local_dashboard.ps1 -EnableMt5DemoExecution   # demo data + demo order execution
```

Other switch: `-EnableCalendarFeed` enables only the live economic-calendar feed.

> [!CAUTION]
> Never commit `.env`, `.env.mt5` or `.env.risk.local`, and never point the gateway at a real-money account (it will refuse).

### 5.4 Useful scripts

| Script | Purpose |
|---|---|
| `scripts/run_demo_trade_50.py` | End-to-end \$50-risk paper trade through every stage |
| `scripts/run_mt5_demo_trade_50.py` | Same flow against the MT5 demo gateway |
| `scripts/train_demo_model.py` / `train_mt5_demo_model.py` | Train classifier on synthetic / MT5 demo history |
| `scripts/kill_switch.py` | Out-of-band kill switch: `--trip` writes the OS sentinel lockfile, `--status` checks it (re-arming requires the operator's explicit `"RE-ARM DEMO TRADING"` confirmation) |
| `scripts/verify_audit_chain.py` | Verify audit log hash chain integrity |
| `examples/demo.py` | Analysis module demo |

---

## 6. Testing and quality gates

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check app services tests scripts
.\.venv\Scripts\python.exe -m mypy app services
.\.venv\Scripts\lint-imports
.\.venv\Scripts\python.exe -m bandit -r app services -ll -q
cd frontend; npm test -- --run; npm run build
```

Test suites: `tests/unit`, `integration`, `contract`, `property`, `chaos`, `security`, `analysis`, `ml`, `api`, `backtest`, plus Vitest suites in `frontend/src/__tests__`. CI (`.github/workflows/ci.yml`) also runs gitleaks, pip-audit and an 85% branch-coverage gate.

The last recorded full verification is in [docs/testing/full_app_verification.md](docs/testing/full_app_verification.md). Re-run the gates after changes rather than relying on recorded results.

---

## 7. Documentation

- Architecture: [docs/architecture/](docs/architecture/), [docs/adr/](docs/adr/)
- Modules: [docs/modules/](docs/modules/) (analysis, AI engine, demo execution)
- Frontend: [docs/frontend/](docs/frontend/)
- First trade report: [first trade report.md](first%20trade%20report.md) (paper trade, synthetic data)
- Agent rules: [AGENTS.md](AGENTS.md), agent roles in `.agents/agents/`

---

## 8. Known gaps and open risks

- Risk policy not yet ratified by a human operator.
- ML models (v2.0.0 for EURUSD, GBPUSD, USDJPY) need cost-inclusive, out-of-sample backtest evidence before their signals are trusted.
- Runtime LLM agents are disabled (`RUNTIME_LLM_ENABLED=false`); their governance must be reviewed before enabling.
- No criteria yet defined for moving beyond demo trading.
- Event bus is in-process (`EVENT_BUS_BACKEND=memory`); no distributed deployment yet.

---

## 9. Disclaimer

This is an engineering and research project. It does not guarantee profitable results. Forex trading is high risk, and past or simulated performance does not predict future results.
