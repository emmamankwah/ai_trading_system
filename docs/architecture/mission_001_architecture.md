# Mission 001: AI Forex Trading System — Master Engineering Architecture

**Status**: Architecture Complete & Harmonized — **Awaiting Explicit Human Approval Before Phase 0/1 Implementation**  
**Scope**: Complete engineering architecture only (**zero code implemented; zero repository files modified**).  
**Safety Posture**: **DEMO TRADING ONLY** (`paper_sim` / `demo_mt5`). No live broker orders, no real-money execution, no hardcoded credentials, zero risk-engine bypass, zero self-approval.

---

## Executive Summary & Independent Audit Harmonization

All 7 specialist agents (`chief-architect`, `market-researcher`, `coder`, `independent-tester`, `security-auditor`, `ui-designer`, `token-manager`) produced independent specifications grounded in [AGENTS.md](file:///C:/Users/emman/Desktop/ai_trading_system/AGENTS.md), [README.md](file:///C:/Users/emman/Desktop/ai_trading_system/README.md), and direct inspection of the existing workspace (`app/analysis/`, `tests/analysis/`, `.github/workflows/ci.yml`, `.gitignore`, `.agents/agents/`, and the 4 analysis design folders). The **Supervisor** then independently audited all 7 deliverables (`#11`–`#17`), confirming **15/15 required architecture capabilities**, **11/11 Mission 001 deliverables**, and **7/7 strict restrictions** are covered, while identifying **10 cross-deliverable conflicts (`C1`–`C10`)** and **6 architectural gaps (`G1`–`G6`)**.

Every conflict and gap below has been resolved and locked into this unified Master Architecture:

### Conflict & Gap Resolution Log

| Ref | Severity | Finding | Locked Master Architecture Resolution |
|---|---|---|---|
| **C1** | **P0** | `RiskApprovalToken` crypto/TTL/replay mismatch (HMAC + in-memory LRU vs Ed25519 + PG ledger + `account_login`; 5s vs 120s TTL) | **Asymmetric Ed25519** (Zone 3 holds private signing key; Zone 4 holds public verify key only). **TTL `<= 5s`** on execution tokens (HITL UI keeps separate 60s proposal TTL and re-runs Risk Engine to mint a fresh 5s token on operator click). Canonical signed payload includes `account_login`. Durable **`executed_tokens` (`UNIQUE(token_id)`)** replay check before `order_send`. |
| **C2** | **P0** | Shared `CoreAppSettings` bundled DB, risk-signing, and JWT secrets into one class | Split into **zone-scoped `BaseSettings`** (`IngestorSettings`, `AgentRuntimeSettings`, `RiskEngineSettings`, `ExecutionCoreSettings`, `MT5GatewaySettings`, `ApiControlSettings`). Add `allowed_account_logins` to `MT5GatewaySettings`. Store secrets in Windows DPAPI/Credential Manager (local) or Vault/KMS (staging), never plaintext `.env`. |
| **C3** | **P0** | Hardcoded `21:55–22:15 UTC` rollover breaks during US EDT summer; flat news blackout misses FOMC/ECB press conferences | Use IANA **`ZoneInfo("America/New_York")`** rollover (`16:50–17:30 NY`), Sunday open (`17:00–18:00 NY`), Friday cutoff (`15:00 NY`). Tiered news blackouts (`CB -30/+60m`, `Macro T1 -20/+30m`, `T2 -10/+10m` + spread re-entry). Two-tier spread caps against **session-aware** rolling median + `M1` ATR 2-tick flash-spike quarantine. |
| **C4** | **P1** | Kill-switch states (2/3/4 states) and OS sentinel path drifted across specs | Standardize on **4-state model** (`ARMED`, `HALT_NEW_ENTRIES`, `EMERGENCY_FLATTEN`, `LOCKED_OUT`) across DB/Python/UI. Standardize OS sentinel path to admin-ACL **`C:\ProgramData\ai_forex\KILL_SWITCH.LOCK`** and include sentinel status in UI Gate-1 re-arm pre-flight check. |
| **C5** | **P1** | `OrderStatus` omitted `UNKNOWN_RECONCILING` in Coder spec; `ExecutionMode` casing drifted | Lock **`ExecutionMode = {"paper_sim", "demo_mt5"}`** and full **10-state `OrderStatus`** (including `RISK_APPROVED`, `GATEWAY_REJECTED`, `BROKER_REJECTED`, `UNKNOWN_RECONCILING`). |
| **C6** | **P1** | Canonical symbol format (`EUR/USD` vs `EURUSD`) | Lock internal/DB/API canonical symbol to **`EURUSD` (`^[A-Z]{6}$`)**; store `display_symbol` (`EUR/USD`) and `broker_symbol` (`EURUSDm`) in `instruments`. |
| **C7** | **P1** | PostgreSQL schema fragmented across Chief Architect, Token Manager, Security Auditor, Market Researcher, Coder | Unified into one canonical **22-table PostgreSQL 16 schema**: includes 4 LLM cost/pricing/circuit-breaker tables, `executed_tokens`, `system_control` + scoped kill-switch SQL functions, anti-look-ahead `economic_events`, spread/gap candle columns, `margin_level_pct` on `PortfolioSnapshot`, and 3 rate-limit windows (`min`/`hr`/`day`). |
| **C8** | **P1** | REST/WS route paths drifted across UI, Security, Token Manager, Chief Architect | Unified all routes under **`/api/v1/...`** and **`/ws/v1/...`**: `POST /api/v1/auth/ws-ticket`, `POST /api/v1/safety/kill-switch/{trip,rearm}`, `GET /api/v1/telemetry/llm/{summary,budget-status}`, `WS /ws/v1/{market,dashboard}`. |
| **C9** | **P2** | Gateway folder (`app/` vs `services/`), `pandas-ta`, runtime LLM phase | Standardize isolated gateway at **`services/mt5_gateway/`**, drop `pandas-ta` (use existing pure pandas/numpy), defer runtime LLMs to **Phase 5** (`RUNTIME_LLM_ENABLED=false` in Phases 1–4). |
| **C10** | **P1** | Python 3.13 vs `MetaTrader5` wheel availability (Market Researcher verified PyPI `win_amd64` 3.6–3.14 wheels exist as of 2026-12-23) | Require **empirical Windows wheel + ML dependency verification in Phase 0** before locking Python 3.12 LTS vs 3.13, while always isolating `services/mt5_gateway/` in its own dedicated virtualenv. |
| **G1–G6** | **P1** | Supervisor-identified architectural gaps | Added: (**G1**) durable replay ledger (`execution_gateway_role` INSERT to PG `executed_tokens`, plus optional local WAL cache); (**G2**) MT5 `account_info().margin_mode` (`HEDGING`/`NETTING`) startup assertion; (**G3**) NTP clock-skew watchdog (`>2s` skew vs PG/broker -> alert + `HALT_NEW_ENTRIES`); (**G4**) canonical indicator smoothing/ddof lock; (**G5**) FastAPI mutating endpoint boundary (manual close is strictly risk-reducing close-only; HITL approve re-runs Risk Engine to mint a fresh 5s Ed25519 token); (**G6**) `StrategyEvaluator` fail-closed on `insufficient_data` or `volatility == "unavailable"`. |

### Verified Baseline Repository Defects (Queued for Phase 0 / Phase 1)
1. **[P0 Security] [`.gitignore`](file:///C:/Users/emman/Desktop/ai_trading_system/.gitignore)**: Currently only 3 lines (`__pycache__/`, `.pytest_cache/`, `.venv/`). Missing `.env`, `.env.*`, `venv/`, `*.key`, `*.pem`, `*.log`, `*.sqlite*`, `secrets/`, `node_modules/`.
2. **[P1 Correctness] `app/analysis/`**:
   - [trend_analysis.py](file:///C:/Users/emman/Desktop/ai_trading_system/app/analysis/trend_analysis.py): `bear = 4 - bull` misclassifies a completely flat series as `("bearish", "strong")`.
   - [indicators.py](file:///C:/Users/emman/Desktop/ai_trading_system/app/analysis/indicators.py): `rsi()` returns `NaN` on flat series (`0/0`); `atr()` raises `IndexError` on empty input; no `period <= 0` guard; `bollinger_bands()` uses `ddof=0` while `VolatilityAnalyzer` uses `ddof=1`.
   - [validation.py](file:///C:/Users/emman/Desktop/ai_trading_system/app/analysis/validation.py): permits empty DataFrames; omits `low <= close <= high`, `open` bounds, UTC timestamps, monotonicity, duplicates, and row-count caps.
   - [market_conditions.py](file:///C:/Users/emman/Desktop/ai_trading_system/app/analysis/market_conditions.py): does not explicitly handle `volatility == "unavailable"`.
3. **[P1 Supply Chain] [ci.yml](file:///C:/Users/emman/Desktop/ai_trading_system/.github/workflows/ci.yml) & [requirements.txt](file:///C:/Users/emman/Desktop/ai_trading_system/requirements.txt)**: Missing `permissions: contents: read`, mutable action tags (`@v4`/`@v5`), unpinned dependencies, zero lint/type/SAST/secret/coverage gates.
4. **[P2 Cost] `.agents/agents/*.md`**: All 8 project agent definitions currently use `model: inherit`.
5. **[P2 Hygiene] Legacy Doc Folders**: `technical analysis/` (space in name, stale status), `votality_module/` (typo, inaccurate validation claim), `market_condition/` (broken test path), `supportandresistance_analysis/` (three 0-byte empty files) — consolidate into `docs/modules/analysis/`.

---

## Deliverable 1: System Architecture Diagram & Trust Zones

```mermaid
flowchart TB
    subgraph Z0["TRUST ZONE 0: Untrusted External Data Sources"]
        EXT_MKT["Market Data Feeds (MT5 Demo Ticks and Bars)"]
        EXT_NEWS["Economic Calendar and Macro APIs (Untrusted Text)"]
    end

    subgraph Z1["TRUST ZONE 1: Deterministic Ingestion and Data Quality Gate"]
        MDC["Market Data Collector (Streaming and Backfill)"]
        DQV["Data Quality Validator (UTC, Freshness, Bid-Ask, Spread, Closed Bar)"]
        CAL["Economic Calendar and IANA Session Guard (NY Rollover and Blackouts)"]
    end

    subgraph Z2["TRUST ZONE 2: Advisory Analytics and Strategy Sandbox (ZERO Broker Creds / ZERO Exec Access)"]
        TA["Technical Analysis Engine (app/analysis plus S/R Analyzer)"]
        FA["Fundamental Analysis Service (Deterministic Rules plus Phase 5 Bounded LLM)"]
        ML["Supervised ML Inference (Walk-Forward Validated, ONNX or skops)"]
        SG["Strategy Generator (Hybrid TA + ML + FA to TradeProposal)"]
        SE["Independent Strategy Evaluator (Regime Fit, Net R:R, No Self-Approval)"]
        EXP["Read-Only Explainability and Post-Mortem Agent (Phase 5)"]
    end

    subgraph Z3["TRUST ZONE 3: Deterministic Risk, Portfolio and Recovery Core (Pure Python Decimal, ZERO LLM)"]
        KS["Emergency Kill Switch Controller (4-State Fail-Closed plus OS Sentinel)"]
        RE["Independent Deterministic Risk Engine (Gates 0-9, Ed25519 Private Key)"]
        OM["Order Manager and Execution Router (10-State Idempotent, demo_mt5 or paper_sim)"]
        PM["Portfolio Manager and Reconciler (Positions, PnL, Equity, Drawdown)"]
        PAPER["Paper Simulator Adapter (CI, Offline Dev and Backtesting)"]
        MON["Health and NTP Clock-Skew Watchdog"]
    end

    subgraph Z4["TRUST ZONE 4: Isolated Windows MT5 Demo Gateway (Sole Holder of Demo Credentials)"]
        MT5GW["MT5 Gateway Process (Single-Thread IPC, Ed25519 Public Verify Key, Demo Lock)"]
        MT5TERM["Local Portable MetaTrader 5 Terminal (DEMO ACCOUNT ONLY)"]
    end

    subgraph Z5["TRUST ZONE 5: Persistence, Event Bus and Immutable Audit"]
        BUS["Event Bus (Phase 1 AsyncIO + PG Outbox; Phase 2+ Redis Streams + DLQ)"]
        PG[("PostgreSQL 16 (22 Tables, Partitioned Market Data, Hash-Chained Audit Log)")]
        LOGS["Structured JSON Logs and Metrics (Secret-Redacted)"]
    end

    subgraph Z6["TRUST ZONE 6: Operator Control Plane and UI"]
        API["FastAPI Backend (REST /api/v1 + WS /ws/v1 + RBAC Viewer/Operator)"]
        UI["React TypeScript Dashboard (DEMO MODE ONLY Banner, Kill Switch, Audit Viewer)"]
    end

    subgraph PA["PLANE A: Build and Governance Agents (Antigravity Orchestration)"]
        DEV["Orchestrator -> Chief Architect -> Coder -> Tester and Security -> Supervisor -> Human"]
    end

    EXT_MKT --> MDC --> DQV
    EXT_NEWS --> CAL
    EXT_NEWS --> FA
    DQV -->|"Valid Ticks and Closed Candles"| BUS
    DQV -->|"Rejected Data"| PG
    CAL --> BUS

    BUS --> TA
    BUS --> ML
    BUS --> FA
    TA --> SG
    ML --> SG
    FA --> SG
    SG -->|"Unsigned TradeProposal"| SE
    SE -->|"EvaluatedProposal PASS"| RE

    KS -.->|"Fail-Closed Check"| RE
    KS -.->|"Fail-Closed Check"| OM
    KS -.->|"Fail-Closed Check"| MT5GW
    PM -->|"Live Equity, Exposure, DD"| RE

    RE -->|"Ed25519 RiskApprovalToken (5s TTL)"| OM
    RE -->|"Approved and Rejected Verdicts"| PG
    OM -->|"demo_mt5 Authenticated IPC"| MT5GW
    OM -->|"paper_sim"| PAPER
    MT5GW <--> MT5TERM
    MT5GW -->|"Fills, Positions, Heartbeats"| OM
    MT5GW -->|"Atomic executed_tokens Check"| PG
    PAPER -->|"Simulated Fills"| OM
    OM --> PM
    PM <--> PG
    MON -.->|"Heartbeat, NTP, Reconcile"| MT5GW
    MON -.->|"Auto-Trip"| KS

    BUS <--> PG
    PG --> API
    BUS --> API
    API <--> UI
    UI -->|"Operator Kill Switch (2-Step)"| API --> KS
    PG --> EXP
    Z3 --> LOGS
    Z4 --> LOGS
    Z6 --> LOGS
```

**Non-Negotiable Structural Invariants**:
1. **Air-Gapped Advisory Sandbox**: Zone 2 has zero MT5 credentials, zero `MetaTrader5` SDK imports, zero IPC route to Zone 4, and read-only DB access to `risk_policies`.
2. **Zero-Bypass Cryptographic Execution Gate**: Every order dispatched to Zone 4 requires a fresh (`<= 5s`), single-use, **Ed25519-signed `RiskApprovalToken`** bound to exact order parameters and `account_login`, verified against PostgreSQL `executed_tokens`.
3. **Demo-Only Hard Ceiling**: No live execution enum, code branch, UI toggle, or live credential slot exists in Mission 001.

---

## Deliverable 2: Agent Hierarchy, Authority Matrix & Token Governance

### 2.1 Two-Plane Separation
- **Plane A — Engineering / Development Agents (Antigravity Orchestration)**: Offline software engineering and governance (`Orchestrator`, `Chief Architect`, `Coder`, `Independent Tester`, `Security Auditor`, `Market Researcher`, `UI Designer`, `Token Manager`, `Supervisor`). Zero access to runtime trading execution or broker credentials.
- **Plane B — Runtime Trading Platform Agents**:
  - **Zone 0 (Strictly Zero-LLM — Pure Python `Decimal` / NumPy / Classical ML)**: Market ingestion & validation, `app/analysis/` technical indicators/regime/S&R, structured economic calendar blackouts, tabular ML inference, deterministic `StrategyEvaluator`, `DeterministicRiskEngine`, `OrderManager`, `MT5DemoGateway`, `PaperSimulatorAdapter`, `PortfolioManager`, `KillSwitchController`, `HealthWatchdog`.
  - **Zone 1 (Optional Bounded Advisory LLM Agents — Deferred to Phase 5, `RUNTIME_LLM_ENABLED=false` in Phases 1–4)**: `runtime.fundamental_analyst` (sanitized macro/central-bank synthesis), `runtime.explainer` (Tier-0 template default; Tier-1 LLM on executed trades or user click), `runtime.postmortem_analyst` (offline incident RCA), `runtime.strategy_researcher` (offline weekly batch). **Never on the tick or order hot path.**

### 2.2 Authority Matrix & Separation of Duties

| Plane | Agent / Service | Code/Config | Risk Policy DB | Market Data | Trade Proposal | Proposal Eval | Risk Verdict & Ed25519 Token | Demo Exec | Kill Switch Trip | Kill Switch Re-Arm | Broker Creds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **A** | Orchestrator | Coord | None | None | None | None | None | None | None | None | **NONE** |
| **A** | Chief Architect | Design Spec | Propose Spec | None | None | None | None | None | None | None | **NONE** |
| **A** | Coder | Write PR | Migration PR | None | None | None | None | None | None | None | **NONE** |
| **A** | Independent Tester | Independent Tests | Read | Fixtures | None | None | None | Mock/Paper/QA Demo | Test Only | Test Only | **NONE** |
| **A** | Security Auditor | Audit / Veto | Audit | None | None | None | Audit | Audit | Audit | None | **NONE** |
| **A** | Market Researcher | Domain Specs | Recommend | Spec | None | None | None | None | None | None | **NONE** |
| **A** | UI Designer | Frontend Spec | Read Spec | Display Spec | None | None | Display | None | UI Flow | UI Flow | **NONE** |
| **A** | Token Manager | Model/Cost Policy | None | None | None | None | None | None | Cost Breaker | None | **NONE** |
| **A** | Supervisor | Approve/Reject PR | Approve PR | None | None | None | None | None | None | None | **NONE** |
| **B** | Technical / ML / Fundamental | None | Read-Only | Read | None | None | None | None | None | None | **NONE** |
| **B** | Strategy Generator | None | Read-Only | Read | **CREATE** | **NONE** | **NONE** | **NONE** | None | None | **NONE** |
| **B** | Strategy Evaluator | None | Read-Only | Read | Read | **PASS/FAIL** | **NONE** | **NONE** | None | None | **NONE** |
| **B** | Deterministic Risk Engine | None | Read-Only | Read | Read | Read | **SIGN (Ed25519)** | **NONE** | **AUTO-TRIP** | **NONE** | **NONE** |
| **B** | Order Manager | None | Read-Only | Read | None | None | **VERIFY** | Route | **AUTO-TRIP** | **NONE** | **NONE** |
| **B** | MT5 Demo Gateway | None | None | Publish Ticks | None | None | **VERIFY + CONSUME** | **MT5 DEMO** | **AUTO-TRIP** | **NONE** | **DEMO ONLY** |
| **B** | Health/NTP Watchdog | None | Read-Only | Monitor | None | None | None | None | **AUTO-TRIP** | **NONE** | **NONE** |
| **Human** | **Human Operator / Owner** | Final Merge | **APPROVE** | Read | Read | Read | Audit | Risk-Reducing Close | **TRIGGER** | **EXCLUSIVE** | **PROVISION** |

### 2.3 Explicit No-Self-Approval Chains
- **Plane A (Build-Time)**: `Coder` -> Automated CI Gates -> `Independent Tester` (writes & executes independent adversarial/property/failure tests without editing production code) -> `Security Auditor` (veto on secrets/MT5/risk/API) -> `Supervisor` (`APPROVED`/`REJECTED`) -> **Human Sign-Off**.
- **Plane B (Runtime — 4 Independent Stages)**: `StrategyGenerator` (advisory proposal, no `lot_size`) -> `StrategyEvaluator` (`evaluator_id != strategy_id`; fails closed if `technical.status == "insufficient_data"` or `volatility == "unavailable"`) -> `DeterministicRiskEngine` (independently reloads live market data, portfolio state, blackouts, and active policy; computes `Decimal` size; signs 5s Ed25519 token) -> `MT5DemoGateway` (independently verifies Ed25519 signature, TTL, durable replay nonce, 4-layer kill switch, and `ACCOUNT_TRADE_MODE_DEMO`).

### 2.4 Model Allocation, Token Efficiency & Cost Controls (Token Manager)
- **Tier Definitions**: **Tier 0** (Deterministic Python / Classical ML — $0 tokens), **Tier 1** (Fast/Lightweight LLM), **Tier 2** (Balanced Generalist LLM), **Tier 3** (Flagship Reasoning LLM).
- **Plane A Tiered Routing** (recommended update to `.agents/agents/*.md`):
  - **Tier 3 Floor (Never Downgrade for Safety/Arch Sign-Off)**: `Chief Architect`, `Supervisor`, `Security Auditor` (after Tier 0 CLI scans `ruff`/`mypy`/`bandit`/`gitleaks`/`pip-audit`).
  - **Tier 2 Default (Escalate to Tier 3 after 2 failed fix iterations or concurrency/financial-math RCA)**: `Orchestrator`, `Coder`, `Independent Tester`, `Market Researcher`, `UI Designer`.
  - **Tier 1 Default**: `Token Manager` (Tier 0 SQL aggregation for routine checks).
- **Plane B Runtime Efficiency & Circuit Breakers (Phase 5+)**:
  - **Hard Ban on Raw Tick/OHLCV Dumps**: Pre-compute compact `StateSummaryDTO` (~150–300 tokens/pair); enforce strict JSON Schema output; freeze static prompt prefix for provider prompt caching; cache outputs in Redis/PG by `(agent_id, event_or_signal_id, prompt_hash, model_version)`.
  - **Event-Driven Only**: Never per-tick or polling; invoke only on deduplicated high-impact news, material H1/H4 regime changes, executed demo trades, incident triage, or weekly offline batch.
  - **Per-Call Token Caps**: `fundamental_analyst` (`1,500 in / 250 out`), `explainer` (`800 / 200`), `postmortem_analyst` (`8,000 / 1,200`), `strategy_researcher` (`12,000 / 2,000`).
  - **Hierarchical Budgets & Circuit Breaker**: Isolated Plane A vs Plane B caps (Phases 1–4 Plane B = `$0/mo`; Phase 5 starter proposal = `$2/day`, `$40/mo`). Alerts at 70%/85%; runaway velocity breaker (`>30%` daily cap in 10m); states `NORMAL` -> `THROTTLED` -> `LLM_OFFLINE_DEGRADED` (hard-blocks LLM calls while deterministic Risk Engine, SL/TP monitoring, and Kill Switch continue uninterrupted).

---

## Deliverable 3: Communication Protocol & Event Architecture

### 3.1 Event Bus & Transport Topology
- **Phase 1**: Typed in-process `asyncio` `EventBus` backed by a **PostgreSQL Transactional Outbox** for durable critical events (`risk.verdict.*`, `execution.*`, `killswitch.*`, `audit.*`).
- **Phase 2+**: Swap implementation behind the identical `EventBus` Protocol to **Redis Streams** (`XADD`/`XREADGROUP`/`XACK`, PEL recovery, DLQ streams).
- **Zone 3 <-> Zone 4 IPC**: Authenticated loopback (`127.0.0.1` mTLS) or ACL-restricted Windows Named Pipe (see Human Decision #1), with per-request cryptographic integrity and strict timeouts.

### 3.2 Canonical JSON Message Envelope (v1.0.0)
```json
{
  "event_id": "0194b1e8-4f20-7c12-9a31-8b4d0e2f11a9",
  "schema_version": "1.0.0",
  "event_type": "risk.verdict.issued",
  "correlation_id": "0194b1e8-3a01-7b00-8000-000000000042",
  "causation_id": "0194b1e8-4910-7b55-8000-000000000099",
  "idempotency_key": "EURUSD:M15:2026-12-23T12:15:00Z:strat_hybrid_v1:BUY",
  "source_service": "deterministic_risk_engine",
  "execution_mode": "demo_mt5",
  "occurred_at_utc": "2026-12-23T12:15:01.245Z",
  "occurred_at_ms": 1798028101245,
  "published_at_utc": "2026-12-23T12:15:01.248Z",
  "payload": {}
}
```
- `event_id`: UUIDv7; `execution_mode`: hard enum `demo_mt5 | paper_sim` (never `live`).
- `correlation_id`: traces candle/news trigger -> technical/fundamental/ML -> proposal -> evaluation -> risk verdict -> order -> fill -> portfolio -> audit log.

### 3.3 Topic Catalog & Delivery Semantics

| Topic | Producer | Consumers | Delivery & Retry Policy |
|---|---|---|---|
| `market.tick.valid` | DataQualityValidator | PaperSim, PositionMonitor, WS Hub | Async latest-wins (drop if lagging) |
| `market.candle.closed` | DataQualityValidator | TA Engine, ML Service, PostgreSQL | Async at-least-once, idempotent |
| `market.data.rejected` | DataQualityValidator | AuditLog, Watchdog, Dashboard | Async at-least-once |
| `calendar.blackout.updated` | CalendarGuard | RiskEngine, StrategyEvaluator, Dashboard | Async at-least-once |
| `analysis.technical.completed` | TA Engine | StrategyGenerator, PG, Dashboard | Async at-least-once |
| `analysis.fundamental.updated` | FundamentalService | StrategyGenerator, Evaluator, PG | Async at-least-once |
| `strategy.proposal.created` | StrategyGenerator | StrategyEvaluator, PG, Audit | Async at-least-once |
| `strategy.evaluation.completed` | StrategyEvaluator | RiskEngine, PG, Audit | Async at-least-once |
| `risk.verdict.issued` | RiskEngine | OrderManager, PG, Dashboard, Audit | Sync (500ms timeout, fail-closed) + Outbox |
| `execution.order.updated` | OrderManager / MT5GW | PortfolioManager, PG, Dashboard, Audit | Sync (3000ms timeout; **NEVER blind-retry on timeout -> `UNKNOWN_RECONCILING`**) + Outbox |
| `execution.fill.recorded` | MT5GW / PaperSim | PortfolioManager, PG, Dashboard, Audit | At-least-once (idempotent on broker deal ticket) |
| `portfolio.snapshot.updated` | PortfolioManager | RiskEngine, Dashboard, PG | Async latest + periodic persist |
| `system.killswitch.changed` | KillSwitchController | RiskEngine, OrderManager, MT5GW, Dashboard | **Sync broadcast + DB + OS Sentinel Lockfile** |
| `system.health.heartbeat` | All Services | Health/NTP Watchdog, Dashboard | Async every 5s |

- **DLQ Policy**: Transient infra errors retry 3x with jitter (`0.5s, 1s, 2s`) -> `dlq.<topic>` + alert. Schema, crypto, OHLC, or business rejections get **0 retries** -> immediate DLQ + `audit_log`.

### 3.4 Cryptographic `RiskApprovalToken` Contract (Ed25519, Harmonized C1)
- **Key Separation**: Zone 3 (`DeterministicRiskEngine`) holds `RISK_SIGNING_PRIVATE_KEY` (Ed25519); Zone 4 (`MT5DemoGateway`) holds only `RISK_VERIFY_PUBLIC_KEY` (`kid`-tagged for 90-day rotation).
- **Signed Canonical Payload**: `token_id (UUIDv7) | decision_id | proposal_id | evaluation_id | idempotency_key | correlation_id | execution_mode | account_login | symbol | side | order_type | approved_volume_lots | entry_ref_price | stop_loss | take_profit | max_slippage_pips | policy_version | issued_at_utc | expires_at_utc (<= +5s)`.
- **Zone 4 Verification**: Recomputes canonical SHA-256 payload hash from `OrderRequest`, verifies Ed25519 signature + `now_utc <= expires_at_utc`, executes atomic `INSERT` into PostgreSQL `executed_tokens (UNIQUE(token_id), UNIQUE(idempotency_key))` BEFORE `mt5.order_send()`. Any failure -> fail-closed `GATEWAY_REJECTED` + critical audit event.

### 3.5 Unified FastAPI REST & WebSocket Contract (Harmonized C8 & G5)
- **Auth & Tickets**: `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/ws-ticket` (30s single-use WS ticket — never JWT in query strings).
- **System & Safety**: `GET /api/v1/system/health`, `GET /api/v1/safety/kill-switch`, `POST /api/v1/safety/kill-switch/trip` (operator), `POST /api/v1/safety/kill-switch/rearm` (operator, fresh re-auth + pre-flight checks + typed phrase), `GET /api/v1/safety/approvals`, `POST /api/v1/safety/approvals/{proposal_id}/decision` (optional HITL: re-runs Risk Engine to mint fresh 5s Ed25519 token).
- **Market & Analysis**: `GET /api/v1/market/{pairs,prices,candles}`, `GET /api/v1/market/analysis/{symbol}`, `GET /api/v1/calendar/events`.
- **Intelligence, Risk & Telemetry**: `GET /api/v1/signals`, `GET /api/v1/signals/{correlation_id}`, `GET /api/v1/risk/{status,verdicts,policy}`, `GET /api/v1/telemetry/llm/{summary,budget-status}`.
- **Portfolio, Trades, Analytics & Audit**: `GET /api/v1/portfolio`, `GET /api/v1/trades/{open,orders,history}`, optional `POST /api/v1/trades/open/{position_id}/close` (operator, **strictly risk-reducing close-only**), `GET /api/v1/analytics/{performance,equity-curve,backtests}`, `GET /api/v1/audit/events`, `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/ack`.
- **WebSockets**: `WS /ws/v1/market` (high-frequency throttled 4–10 Hz ticks, candles, analysis, stale flags) and `WS /ws/v1/dashboard` (reliable sequence-numbered kill switch `<250ms`, risk verdicts, orders, portfolio, alerts, 5s heartbeats).
- **Forbidden Endpoints**: Zero `POST /api/v1/orders` and zero `PUT /api/v1/risk/policy` endpoints exist on FastAPI.

---

## Deliverable 4: Project Directory Structure & Python Module Interfaces

### 4.1 Reconciled Monorepo Directory Structure (Harmonized C9)
```text
ai_trading_system/
├── .agents/                          # Existing dev-agent role specs (update model tiering per Decision #6)
├── .github/workflows/ci.yml          # Upgraded CI: SHA-pinned actions, ruff, mypy, import-linter, security, pytest, frontend
├── config/                           # Versioned non-secret YAML policies (hashed into audit trail)
│   ├── risk_policy.yaml              # Deterministic caps, drawdown breakers, rate limits
│   ├── pairs.yaml                    # Canonical symbols (EURUSD, GBPUSD, USDJPY), pip/lot specs, broker aliases
│   ├── sessions.yaml                 # IANA session anchors, NY rollover & holiday rules
│   └── agents.yaml                   # Runtime agent schedules, timeouts, token budgets
├── docs/                             # Consolidated docs (replaces 4 legacy root folders in Phase 0)
│   ├── architecture/                 # Mission 001 master spec, threat model, ADRs
│   └── modules/analysis/             # Merged technical_analysis.md, volatility.md, market_conditions.md, support_resistance.md
├── app/
│   ├── domain/                       # Pure immutable Pydantic v2 DTOs & enums (ZERO I/O, ZERO app.* imports)
│   │   ├── enums.py                  # ExecutionMode(paper_sim|demo_mt5), 10-state OrderStatus, 4-state KillSwitchState
│   │   ├── market.py                 # TickEvent, CandleEvent, DataValidationResult, EconomicEvent
│   │   ├── analysis.py               # TechnicalSnapshot, FundamentalSnapshot, MLPrediction
│   │   ├── strategy.py               # TradeProposal (NO volume_lots!), StrategyEvaluation
│   │   ├── risk.py                   # RiskPolicy, RiskApprovalToken, RiskDecision, KillSwitchStatus
│   │   ├── execution.py              # OrderRequest, OrderFill, DemoGuardReport, BrokerAccountState
│   │   ├── portfolio.py              # PortfolioSnapshot (with margin_level_pct), PositionRecord, ReconciliationReport
│   │   └── events.py                 # Generic EventEnvelope[T] & domain errors
│   ├── core/                         # Cross-cutting infra: zone-split BaseSettings, Clock, JSON redacting logger, EventBus, Ed25519 signing
│   ├── market_data/                  # MarketDataProvider, DataValidator, CandleBuilder, IANA SessionCalendar, EconomicCalendar, MT5/Replay feeds
│   ├── analysis/                     # EXISTING package preserved & fixed (indicators, validation, trend_analysis, volatility, market_conditions + support_resistance + facades)
│   ├── ml/                           # Chronological feature engineering, walk-forward CV, ONNX/skops registry (NO pickle/joblib!)
│   ├── strategies/                   # StrategyGenerator & independent StrategyEvaluator (evaluator_id != strategy_id)
│   ├── agents/                       # Advisory runtime agents ONLY + centralized LLMGateway (ZERO imports from execution/ or services/)
│   ├── risk/                         # Pure Python Decimal DeterministicRiskEngine (Gates 0-9), sizing, exposure, drawdown, KillSwitchController
│   ├── execution/                    # ExecutionAdapter protocol, 10-state OrderManager, PaperSimulatorAdapter, MT5DemoAdapter IPC client
│   ├── portfolio/                    # PortfolioManager, Decimal PnL/margin accounting, startup & 30s broker reconciler
│   ├── backtesting/                  # Event-driven historical simulation reusing RiskEngine + PaperSimulatorAdapter
│   ├── db/                           # PostgreSQL 16 + SQLAlchemy 2.0 async + Alembic + least-privilege role DDL + append-only repos
│   ├── api/                          # FastAPI app factory, RBAC auth, /api/v1/* routes, /ws/v1/* hub
│   └── monitoring/                   # Health/NTP watchdog, structured audit writer, audit hash-chain verifier, alerting
├── services/
│   └── mt5_gateway/                  # ISOLATED WINDOWS-ONLY PROCESS (own venv, sole holder of MT5 demo creds)
│       ├── config.py                 # MT5GatewaySettings (server + login allowlists, demo hard-lock)
│       ├── demo_guard.py             # 6-point startup & per-order ACCOUNT_TRADE_MODE_DEMO + margin_mode verifier
│       ├── bridge.py                 # Single-thread executor serializing sync MetaTrader5 C-extension calls
│       └── server.py                 # Authenticated 127.0.0.1 mTLS or Windows Named Pipe IPC server
├── frontend/                         # React + TypeScript + Vite + Tailwind + Radix UI + Lightweight Charts + ECharts
├── examples/demo.py                  # Existing quickstart preserved
├── scripts/                          # kill_switch.py (out-of-band OS sentinel CLI), verify_audit_chain.py, run_mt5_gateway.py, backfill.py
├── infra/                            # docker-compose.yml (PostgreSQL 16, optional Redis, API, Frontend)
├── tests/
│   ├── analysis/test_analysis.py     # Existing baseline tests preserved & expanded
│   ├── unit/                         # domain, market_data, risk, execution, portfolio, config
│   ├── property/                     # Hypothesis financial & algebraic invariant tests
│   ├── contract/                     # EventEnvelope, ExecutionAdapter compliance, OpenAPI/WS contracts
│   ├── integration/                  # Real PostgreSQL + Alembic round-trip, FastAPI/WS, EventBus
│   ├── backtest/                     # Anti-leakage future-perturbation, walk-forward, cost stress
│   └── security/                     # Risk-bypass, replay, live-account block, DB privilege escalation, prompt injection
├── pyproject.toml                    # Canonical config (ruff, mypy --strict, import-linter, pytest markers)
├── requirements.txt                  # Cross-platform core pinned/hash-locked deps
├── requirements-mt5.txt              # Windows-only MT5 gateway deps (MetaTrader5; sys_platform == "win32")
├── .env.example                      # Non-secret config template only
└── .gitignore                        # Hardened in Phase 0
```

**CI-Enforced Import Boundaries (`import-linter`)**:
- `app.domain` imports nothing from `app.*` or `services.*`.
- `app.agents`, `app.strategies`, `app.ml`, `app.analysis` MUST NEVER import `app.execution`, `services.mt5_gateway`, or `MetaTrader5`.
- `app.risk` MUST NEVER import `app.agents`, `app.execution`, `services.mt5_gateway`, or any LLM SDK.
- Only `services.mt5_gateway` may import `MetaTrader5`.

### 4.2 Core Python Interfaces & Zone-Split Config (Harmonized C2, C4, C5, C7)
- **Canonical Enums (`app/domain/enums.py`)**:
  - `ExecutionMode`: `PAPER_SIM = "paper_sim"`, `DEMO_MT5 = "demo_mt5"` (no `live` value representable).
  - `KillSwitchState`: `ARMED`, `HALT_NEW_ENTRIES`, `EMERGENCY_FLATTEN`, `LOCKED_OUT`.
  - `OrderStatus` (10 states): `RISK_APPROVED`, `SUBMITTING`, `ACCEPTED_PENDING`, `PARTIALLY_FILLED`, `FILLED`, `GATEWAY_REJECTED`, `BROKER_REJECTED`, `CANCELLED`, `EXPIRED`, `UNKNOWN_RECONCILING`.
- **Precision Boundary**: `decimal.Decimal` enforced across `app/domain/`, `app/risk/`, `app/execution/`, `app/portfolio/`, and PostgreSQL `NUMERIC`; `float64` confined strictly to `app/analysis/` and `app/ml/` with explicit validated conversion at the boundary.
- **Core Protocols**: `MarketDataProvider`, `DataValidator`, `TechnicalAnalyzer`, `FundamentalAnalyzer`, `StrategyGenerator`, `StrategyEvaluator`, `DeterministicRiskEngine` (pure synchronous `evaluate(...) -> RiskDecision`), `ExecutionAdapter`, `PortfolioManager`, `KillSwitchController`, `EventBus`, `AuditLogRepository` (append-only: no `update()`/`delete()`), `OrderRepository`, `UnitOfWork`.
- **Zone-Scoped `BaseSettings` (C2 Fix)**: Separate settings classes per trust zone (`IngestorSettings`, `AgentRuntimeSettings`, `RiskEngineSettings`, `ExecutionCoreSettings`, `MT5GatewaySettings`, `ApiControlSettings`). No single process loads credentials belonging to another zone. `MT5GatewaySettings` enforces `enforce_demo_trade_mode: Literal[True] = True`, `live_trading_enabled: Literal[False] = False`, non-empty `allowed_demo_servers`, and non-empty `allowed_account_logins`, rejecting any server name containing `"live"` or `"real"`.

---

## Deliverable 5: PostgreSQL 16 Database Design (Unified 22-Table Schema)

**Global Rules**: All prices `NUMERIC(18,8)`, lots `NUMERIC(12,4)`, currency/PnL/margins `NUMERIC(18,6)`, ratios `NUMERIC(8,6)`. Zero `FLOAT` for financial state. All timestamps `TIMESTAMPTZ` UTC. Migrations exclusively via Alembic (`db_migrator` role, never runtime).

### 5.1 Master Table Catalog

| # | Table | Partition / Immutability | Key Columns & Integrity Constraints |
|---|---|---|---|
| 1 | `instruments` | Reference | PK `symbol VARCHAR(16)` (`^[A-Z]{6}$`), `display_symbol`, `broker_symbol`, `base_ccy`, `quote_ccy`, `pip_size`, `contract_size`, `min_lot`, `max_lot`, `lot_step`, `max_spread_pips`, `is_active` |
| 2 | `market_ticks` | Daily `RANGE(ts_utc)` (30d hot -> Parquet) | PK `(symbol, ts_utc, tick_seq)`, `ts_broker_raw`, `broker_utc_offset_sec`, `bid`, `ask`, `spread_pips`, `is_valid`, `reject_reason`, `CHECK (bid > 0 AND ask >= bid)` when valid |
| 3 | `market_candles` | Monthly `RANGE(open_time_utc)` | PK `(symbol, timeframe, open_time_utc)`, Bid OHLC, `tick_volume`, `spread_open_pts`, `spread_max_pts`, `spread_close_pts`, `spread_quality`, `is_complete`, `is_session_gap`, full OHLC `CHECK` invariants |
| 4 | `economic_events` | Anti-look-ahead versioned | PK `event_id`, `provider`, `currency`, `category`, `impact`, `scheduled_time_utc`, `released_time_utc`, `ingested_at_utc`, `actual`, `forecast`, `previous`, `revised_previous`, `surprise_raw`, `surprise_zscore`, `blackout_start_utc`, `blackout_end_utc` |
| 5 | `technical_snapshots` | Append-only | PK `snapshot_id`, UK `(symbol, timeframe, candle_open_time_utc, analyzer_version)`, EMA 20/50/200, RSI, ATR, MACD/BB/SR JSONB, `trend`, `trend_strength`, `volatility_class`, `market_condition`, `correlation_id` |
| 6 | `fundamental_assessments` | Append-only | PK `assessment_id`, `target_ccy_or_pair`, `as_of_utc`, `news_blackout_active`, `bias_score [-1,1]`, `sentiment_label`, `generator_type (DETERMINISTIC|LLM_ADVISORY)`, `rationale`, `correlation_id` |
| 7 | `model_versions` | Registry | PK `model_version_id`, UK `(model_name, version)`, `algorithm`, `train_start/end_utc`, `oos_metrics_json`, `artifact_path`, `artifact_sha256`, `status (CANDIDATE|APPROVED_DEMO|RETIRED)`, `approved_by` |
| 8 | `strategy_proposals` | Append-only | PK `proposal_id`, UK `idempotency_key`, `correlation_id`, `strategy_id`, `symbol`, `timeframe`, `side`, `entry_price_ref`, `proposed_sl`, `proposed_tp`, `confidence`, snapshot FKs, `expires_at_utc` (**no `lot_size` column**) |
| 9 | `strategy_evaluations` | Append-only | PK `evaluation_id`, UK/FK `proposal_id`, `evaluator_id`, `verdict (PASS|FAIL)`, `regime_compatible`, `expected_net_rr`, `checks_json`, `fail_codes[]` |
| 10 | `risk_policies` | Human-admin write only | PK `policy_version_id`, partial UK `(is_active) WHERE is_active = TRUE`, all exposure/DD/spread/staleness/rate-limit (`min`/`hr`/`day`)/cooldown caps, `approved_by_human`, `effective_from_utc` |
| 11 | `risk_decisions` | **Immutable** | PK `decision_id`, UK/FK `proposal_id`, FKs `evaluation_id`, `policy_version_id`, `verdict (APPROVED|REJECTED)`, `approved_lot_size`, `approved_sl`, `approved_tp`, `rule_checks_json`, `rejection_codes[]`, `approval_token_id`, `approval_token_hash`, `token_expires_at_utc` |
| 12 | `executed_tokens` | **Immutable Replay Ledger (C1/G1)** | PK `token_id UUID`, UK `idempotency_key`, FK `risk_decision_id`, `payload_sha256`, `account_login`, `consumed_at_utc` — atomic `INSERT` before `mt5.order_send()` prevents replays across restarts |
| 13 | `orders` | State-tracked | PK `order_id`, UK `client_order_id`, UK/FK `risk_decision_id` (**1:1 enforces no order without persisted APPROVED risk decision**), `execution_mode (demo_mt5|paper_sim)`, `broker_account_id`, `broker_order_ticket`, `magic_number`, 10-state `status`, `broker_retcode` |
| 14 | `order_fills` | Append-only | PK `fill_id`, FK `order_id`, UK `(execution_mode, broker_deal_ticket)`, `fill_price`, `fill_lot`, `commission`, `swap`, `slippage_pips`, `filled_at_utc` |
| 15 | `positions` | State-tracked | PK `position_id`, UK `(execution_mode, broker_position_ticket)`, FK `opening_order_id`, `symbol`, `side`, `open_lot`, `remaining_lot`, `entry_price`, `current_sl`, `current_tp`, `unrealized_pnl`, `realized_pnl`, `status (OPEN|CLOSED|RECONCILING)`, `close_reason` |
| 16 | `portfolio_snapshots` | Monthly `RANGE(captured_at_utc)` | PK `(snapshot_id, captured_at_utc)`, `execution_mode`, `balance`, `equity`, `margin_used`, `free_margin`, `margin_level_pct`, `daily_start_equity`, `peak_equity`, `daily_dd_pct`, `weekly_dd_pct`, `max_dd_pct`, `open_positions_count` |
| 17 | `system_control` | Singleton authoritative state | PK `id SMALLINT CHECK (id = 1)`, `kill_switch_state (4-state)`, `updated_at_utc`, `updated_by` — mutated ONLY via `SECURITY DEFINER` SQL functions `trip_kill_switch()` (trip-only) and `rearm_kill_switch()` (operator-only) |
| 18 | `kill_switch_events` | **Immutable** | PK `event_id BIGSERIAL`, `previous_state`, `new_state`, `trigger_source`, `trigger_reason`, `actor_type`, `actor_id`, `correlation_id`, `occurred_at_utc` |
| 19 | `llm_usage_events` | Monthly `RANGE(created_at)` | PK `event_id`, `plane`, `agent_id`, `task_id`, `correlation_id`, UK `idempotency_key`, `provider`, `model`, `model_tier`, `prompt_tokens`, `cached_tokens`, `completion_tokens`, `reasoning_tokens`, `usage_source (provider_reported|missing)`, FK `pricing_version`, `estimated_cost_usd`, `semantic_cache_hit`, `outcome` |
| 20 | `llm_model_pricing` | Versioned rate card | PK `pricing_version`, `provider`, `model`, `input/cached/output/reasoning_per_1m_usd`, `effective_from`, `effective_to` |
| 21 | `llm_budget_policies` | Human-admin write only | `plane`, `agent_id`, `daily_usd_cap`, `monthly_usd_cap`, `daily_token_cap`, `max_input/output_tokens`, `degradation_mode`, `updated_by_human` |
| 22 | `llm_circuit_breaker_events` | **Immutable** | `plane`, `agent_id`, `from_state`, `to_state`, `reason`, `triggered_at`, `reset_by`, `reset_at` |
| + | `audit_log` *(core #23)* | **Immutable Hash-Chained** | PK `seq_id BIGSERIAL`, `event_id UUID`, `occurred_at_utc`, `actor_zone`, `actor_id`, `event_type`, `entity_type`, `entity_id`, `correlation_id`, `payload_jsonb`, `prev_hash CHAR(64)`, `record_hash CHAR(64)` |

### 5.2 Least-Privilege PostgreSQL Roles & Immutability
- `db_migrator` (offline Alembic DDL only); `market_ingestor_role`; `ai_sandbox_role` (`SELECT` + `INSERT` on analysis/proposals/evaluations/LLM usage ONLY — **DENIED** writes to `risk_policies`, `risk_decisions`, `orders`, `positions`, `system_control`); `risk_engine_role` (`INSERT` `risk_decisions`/`audit_log` + `EXECUTE trip_kill_switch()`); `execution_gateway_role` (`INSERT` `executed_tokens`/`orders`/`order_fills`/`audit_log`, scoped `UPDATE` `orders`/`positions`/`portfolio_snapshots`, `SELECT system_control`, `EXECUTE trip_kill_switch()`); `api_viewer_role` (`SELECT` only); `api_operator_role` (`SELECT` + `EXECUTE trip_kill_switch()/rearm_kill_switch()` + `INSERT audit_log`).
- `REVOKE UPDATE, DELETE, TRUNCATE` + `BEFORE UPDATE OR DELETE` trigger raising `audit_immutable_violation` on `audit_log`, `risk_decisions`, `executed_tokens`, `kill_switch_events`. Periodic `verify_audit_chain.py` validates SHA-256 chain continuity and exports WORM checkpoints.

---

## Deliverable 6: MT5 Integration & Forex Market Microstructure Design

### 6.1 Isolated Windows `services/mt5_gateway/` Architecture
- Runs as a dedicated native 64-bit Windows process in its own virtualenv with a **single-threaded priority executor** (`KILL_SWITCH/CLOSE` > `RECONCILE` > `ORDER_SEND` > `TICK/BAR_POLL`) serializing all synchronous `MetaTrader5` C-extension calls.
- Dedicated portable MT5 Demo terminal install (`portable=True` recommended for isolation from any other terminal on host). Sole holder of `MT5_DEMO_LOGIN`, `MT5_DEMO_PASSWORD`, `MT5_DEMO_SERVER`.
- **6-Point Startup Verification Handshake (Harmonized G2)**:
  1. `acct.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO` (`0`; hard-reject `CONTEST=1` and `REAL=2`).
  2. `acct.server in MT5_ALLOWED_DEMO_SERVERS` (exact match; reject `"live"`/`"real"`).
  3. `acct.login in MT5_ALLOWED_ACCOUNT_LOGINS`.
  4. `acct.margin_mode == EXPECTED_MARGIN_MODE` (`ACCOUNT_MARGIN_MODE_RETAIL_HEDGING` or `NETTING` per Decision #2).
  5. `term.connected is True` and `term.trade_allowed is True`.
  6. Broker `symbol_info` specs (`point`, `trade_contract_size`, `volume_min/step/max`, `trade_stops_level`, `trade_freeze_level`, `filling_mode`) match `instruments` table.
  - Any failure -> `mt5.shutdown()`, `CRITICAL` log, trip `LOCKED_OUT`, non-zero exit.
- **Per-Order Pre-Flight Gate**: Re-assert `ACCOUNT_TRADE_MODE_DEMO` + login -> check 4-layer Kill Switch == `ARMED` -> verify Ed25519 signature, payload hash, `expires_at_utc` (`<=5s`) -> atomic PG `INSERT executed_tokens` -> live quote freshness + spread check -> `mt5.order_check()` -> `mt5.order_send()` with deterministic `magic` + `comment = "AIFX:<client_order_id[:20]>"`.
- **Heartbeat, Reconnect & Reconciliation**: 5s heartbeat checks connection, demo mode, tick age, and broker clock offset. Disconnect `> 15s` -> `HALT_NEW_ENTRIES` + backoff reconnect (`2s, 4s, 8s, 15s`). Startup + 30s + post-reconnect reconciliation compares `positions_get()`, `orders_get()`, `history_deals_get()` against PostgreSQL: resolves `UNKNOWN_RECONCILING` orders and syncs broker SL/TP fills; any unmapped open position or balance drift trips `LOCKED_OUT` (`RECONCILIATION_MISMATCH`).
- **`PaperSimulatorAdapter`**: Implements identical `ExecutionAdapter` protocol for Linux/CI, offline dev, and backtesting. Switching between `demo_mt5` and `paper_sim` is an explicit startup config choice — **never** a silent runtime fallback.

### 6.2 Order State Machine (10 States)
```mermaid
stateDiagram-v2
    [*] --> PROPOSED
    PROPOSED --> EVALUATED_FAIL: Evaluator FAIL
    PROPOSED --> EVALUATED_PASS: Evaluator PASS
    EVALUATED_PASS --> RISK_REJECTED: Risk Engine REJECT
    EVALUATED_PASS --> RISK_APPROVED: Risk Engine APPROVE + Ed25519 Token
    RISK_APPROVED --> EXPIRED: Token TTL > 5s before submit
    RISK_APPROVED --> SUBMITTING: OrderManager dispatches to Adapter
    SUBMITTING --> GATEWAY_REJECTED: Token, Replay, Demo, or KillSwitch fail
    SUBMITTING --> BROKER_REJECTED: MT5 retcode != DONE or PLACED
    SUBMITTING --> UNKNOWN_RECONCILING: Timeout or IPC drop mid-send
    SUBMITTING --> ACCEPTED_PENDING: MT5 PLACED
    SUBMITTING --> PARTIALLY_FILLED: MT5 DONE_PARTIAL
    SUBMITTING --> FILLED: MT5 DONE
    UNKNOWN_RECONCILING --> FILLED: Reconciler finds deal
    UNKNOWN_RECONCILING --> ACCEPTED_PENDING: Reconciler finds active order
    UNKNOWN_RECONCILING --> BROKER_REJECTED: Confirmed absent on MT5
    ACCEPTED_PENDING --> PARTIALLY_FILLED: Partial fill deal
    ACCEPTED_PENDING --> FILLED: Full fill deal
    ACCEPTED_PENDING --> CANCELLED: Cancel confirmed
    PARTIALLY_FILLED --> FILLED: Remaining filled
    PARTIALLY_FILLED --> CANCELLED: Remainder cancelled
```

### 6.3 Forex Market Data, Sessions, Microstructure & Economic Calendar (Market Researcher)
- **Initial Universe (Phase 1)**: **`EURUSD`**, **`GBPUSD`**, **`USDJPY`** (highest liquidity; exercises both 5-digit `XXX/USD` and 3-digit `USD/XXX` math). Phase 2 expansion: 1 cross (`EURGBP`/`EURJPY`) + 1 commodity major (`AUDUSD`/`USDCAD`).
- **Timeframes & Completed-Candle Invariant**: `TICK` + `M1` (300 bars), `M5` (300), `M15` (500), `H1` (500), `H4` (300), `D1` (300). Tag MT5 index `0` as `is_complete=False`; Technical/ML/Strategy consume `is_complete=True` bars exclusively (zero repainting).
- **Bid/Ask Law & Spread Capture**: MT5 bars are Bid-only and native `rates['spread']` records bar *minimum* only. Aggregate `spread_open/max/close_pts` from live ticks (fallback `spread_quality="mt5_min_only"`). **BUY** enters at Ask, exits/SL/TP on Bid; **SELL** enters at Bid, exits/SL/
TP on Ask (simulators MUST add spread when evaluating Short SL/TP).
- **UTC Canonicalization & DST-Safe Sessions (C3 Fix)**: Store all times in UTC `TIMESTAMPTZ`. Dynamically cross-check MT5 broker server offset every 15m (`BROKER_CLOCK_OFFSET_MISMATCH` halts new entries). Compute Sydney, Tokyo (no DST), London, New York sessions and overlaps dynamically via Python **`zoneinfo.ZoneInfo`** (eliminating March/Oct-Nov DST mismatch bugs). Daily rollover = **`17:00 America/New_York`**.
- **Deterministic Data Quality & Stale Rejection Gate (Zone 1)**:
  - Hard reject `NaN`/`Inf`/`<=0`, `ask < bid`, OHLC violations (`low <= open,close <= high`), non-monotonic or future (`> +5s`) timestamps.
  - **Max Tick Age**: Active London/NY `> 5s` (`STALE_TICK`); Asian/off-peak `> 15s`; closed bar late `> min(15s, 0.25*T)` (`STALE_BAR`); `>=3` zero-range `M1`/`M5` bars in London/NY (`REJECT_FROZEN_FEED`).
  - **Flash Bad-Tick Quarantine**: Single-tick mid jump `> max(10 * median_spread, 3.0 * ATR(14, M1))` quarantined until confirmed by 2nd tick within 1s.
  - **Gaps**: Never forward-fill weekend/holiday gaps (`is_session_gap=True`); enforce missing-bar tolerances (`M1 >=2` consec, `M5/M15 >=1` in last 20, `H1/H4/D1 = 0` missing weekday bars).
- **Economic Calendar & Anti-Look-Ahead**: Because Python `MetaTrader5` does not expose MQL5's calendar, use pluggable `CalendarProvider` (Option A: read-only MQL5 bridge + FRED/ALFRED; Option B: Finnhub/FMP + FRED). Filter all queries strictly by `max(released_time_utc, ingested_at_utc) <= bar_close_utc`; preserve ALFRED revision vintages; lock `forecast` prior to release.

---

## Deliverable 7: Deterministic Risk Management Specification

Implemented in **100% pure Python `decimal.Decimal`** — zero LLMs, zero external network I/O, fail-closed on any missing input or exception.

### 7.1 Ordered Validation Pipeline (Gates 0–9, Harmonized C3/C7)

| Gate | Check | Proposed Default Policy (Human-Ratified `risk_policies`) | Rejection Codes |
|---|---|---|---|
| **0** | Global Safety & Health | Kill Switch == `ARMED`; `execution_mode in {'demo_mt5','paper_sim'}`; DB/MT5/Data/NTP (`<=2s` skew) == `HEALTHY` | `KILL_SWITCH_ACTIVE`, `UNSAFE_MODE`, `SYSTEM_UNHEALTHY`, `CLOCK_SKEW_EXCEEDED` |
| **1** | Proposal & Eval Integrity | Valid schema; `now <= proposal.expires_at_utc`; `evaluation.verdict == 'PASS'`; `evaluator_id != strategy_id`; unused `idempotency_key` | `PROPOSAL_EXPIRED`, `EVALUATION_FAILED`, `SELF_APPROVAL_BLOCKED`, `DUPLICATE_PROPOSAL` |
| **2** | Data Freshness & Sanity | Tick age `<= 5s` (London/NY) / `<= 15s` (Asian); market open; `bid > 0`, `ask >= bid`; closed candle verified; no unconfirmed `M1` ATR flash spike | `STALE_MARKET_DATA`, `INVALID_PRICE`, `MARKET_CLOSED`, `ANOMALOUS_PRICE_SPIKE` |
| **3** | Spread, Session & News Blackouts | Spread `<=` entry cap (`EURUSD: 2.0p`, `GBPUSD: 2.5p`, `USDJPY: 2.0p`) AND `<= 2.5x` **session-aware** rolling 30d median; outside `16:50–17:30 NY` rollover, `Sun 17:00–18:00 NY`, `Fri >= 15:00 NY`; outside tiered news blackouts (`CB -30/+60m`, `Macro T1 -20/+30m`, `T2 -10/+10m` + 2-min spread re-entry) | `SPREAD_TOO_WIDE`, `ROLLOVER_BLACKOUT`, `SESSION_BLOCKED`, `NEWS_BLACKOUT` |
| **4** | Mandatory SL/TP & Net R:R | Finite SL & TP required; BUY `SL < entry < TP`, SELL `TP < entry < SL`; `SL_pips >= max(broker_stops_level + 2p, 1.5*spread, 10p)` and `<= 150p`; net R:R after spread+commission `>= 1.5` | `MISSING_SL_TP`, `INVALID_SL_TP_DIRECTION`, `SL_TOO_TIGHT`, `SL_TOO_WIDE`, `INSUFFICIENT_RR` |
| **5** | Drawdown Circuit Breakers | Daily DD `< 2.0%` (equity incl. floating PnL); Weekly DD `< 4.0%`; Max Peak-to-Trough DD `< 8.0%`. **Breach auto-trips Kill Switch!** | `DAILY_DD_BREACHED`, `WEEKLY_DD_BREACHED`, `MAX_DD_BREACHED` |
| **6** | `Decimal` Sizing & Margin | Exact `ROUND_FLOOR` lot formula (below); `approved_lot >= min_lot`; pip-value cross-checked against MT5 within `1.0%`; margin level floor (`500%` or `300%` per Decision #3) | `LOT_BELOW_MINIMUM`, `PIP_VALUE_DIVERGENCE`, `INSUFFICIENT_MARGIN` |
| **7** | Exposure & Correlation Caps | Open positions `< 3` (max 1/pair, no hedging/pyramiding in Phase 1); Per-pair `<= 1.0%`; Net single-currency (USD) `<= 1.5%`; Correlated cluster (`|rho_60d| >= 0.70`, same directional bias) `<= 1.5%`; Total open risk `<= 2.5%`; Effective leverage `<= 5:1` | `MAX_POSITIONS_REACHED`, `PAIR_EXPOSURE_EXCEEDED`, `CURRENCY_EXPOSURE_EXCEEDED`, `CORRELATED_EXPOSURE_EXCEEDED`, `TOTAL_RISK_EXCEEDED`, `LEVERAGE_CAP_EXCEEDED` |
| **8** | Rate Limits & Cooldowns | Orders `<= 2/min`, `6/hr`, `12/day`; post-SL symbol cooldown `>= 30m`; no duplicate same-symbol/side within active candle | `RATE_LIMIT_EXCEEDED`, `SYMBOL_COOLDOWN_ACTIVE` |
| **9** | Atomic Persist & Ed25519 Sign | Atomic PG insert `risk_decisions` + `audit_log` (serialized reservation `SELECT ... FOR UPDATE` preventing TOCTOU races); mint 5s-TTL Ed25519 `RiskApprovalToken` | `PERSISTENCE_ERROR` (fail-closed) |

### 7.2 Exact `Decimal` Position Sizing Formula
- `RiskBudget = Equity * risk_per_trade_pct (default 0.5%) * volatility_scale (1.0 normal | 0.5 elevated | 0.0 unstable)`
- `SL_pips = |EntryExec - SL| / PipSize` (`EntryExec = ask` for BUY, `bid` for SELL)
- `PipVal_lot`: `XXX/USD -> PipSize * ContractSize ($10)`; `USD/XXX -> (PipSize * ContractSize) / Rate`; Cross -> `(PipSize * ContractSize) * QuoteToAccountRate` (fresh validated tick required)
- `LossPerStdLot = (SL_pips + ExpectedSlippagePips) * PipVal_lot + RoundTripCommissionPerLot`
- `ApprovedLots = floor(min(RiskBudget / LossPerStdLot, InstrumentMaxLot, PolicyMaxLot) / LotStep) * LotStep` (**ALWAYS `ROUND_FLOOR`**; if `< min_lot` -> **REJECT**, never round up!)

### 7.3 4-State Emergency Kill-Switch State Machine (Harmonized C4)
```mermaid
stateDiagram-v2
    [*] --> LOCKED_OUT: Startup Fail-Closed Default
    LOCKED_OUT --> ARMED: Human 2-Step Re-Arm (Pre-Flight + Sentinel Clear + Phrase)
    ARMED --> HALT_NEW_ENTRIES: Daily/Weekly DD | Stale >15s | MT5 Drop >15s | NTP Skew >2s | Soft-Halt
    ARMED --> EMERGENCY_FLATTEN: Max DD 8% (if Flatten Enabled) | Human Emergency Flatten
    ARMED --> LOCKED_OUT: Demo Violation | Recon Mismatch | Token Tamper | DB Unreachable
    HALT_NEW_ENTRIES --> EMERGENCY_FLATTEN: Escalation or Human Flatten
    HALT_NEW_ENTRIES --> LOCKED_OUT: Critical Integrity Breach
    HALT_NEW_ENTRIES --> ARMED: Human Explicit Resume
    EMERGENCY_FLATTEN --> LOCKED_OUT: Flatten Completed or Max Retry Alert
```
- **4 Independent Trigger Layers (Logical OR)**: (1) Out-of-band OS sentinel `C:\ProgramData\ai_forex\KILL_SWITCH.LOCK` (Admin/Operator write ACL, service read-only); (2) PostgreSQL `system_control` + `kill_switch_events`; (3) Automated Zone 3/4 deterministic circuit breakers; (4) Authenticated Operator API/UI.
- **Manual-Only Reset**: Zero automated services or AI agents hold permission to re-arm. Requires OS sentinel removal + Gate-1 automated health/demo/recon/sentinel checks + fresh operator auth + typed `"RE-ARM DEMO TRADING"` attestation.

---

## Deliverable 8: Testing & Validation Strategy (Independent Tester)

### 8.1 7-Layer Testing Pyramid
1. **Unit (`@pytest.mark.unit`, `<10s`)**: Indicators, `Decimal` FX math, risk rules, state machines, zone-split config validation.
2. **Property-Based (`@pytest.mark.property`, `hypothesis`)**: Financial/algebraic invariants (flooring never exceeds risk cap, RSI in `[0,100]`, BB ordering, ATR `>=0`, SL/TP geometry, exposure caps, idempotency) — 200 examples/PR (fixed seed), 2,000 nightly.
3. **Contract (`@pytest.mark.contract`, `<15s`)**: `EventEnvelope` schemas, shared `ExecutionAdapter` compliance suite run identically on `FakeMT5Gateway`, `PaperSimulatorAdapter`, and Windows staging `MT5DemoAdapter`, plus FastAPI OpenAPI/WS contract checks against generated TypeScript types.
4. **Integration (`@pytest.mark.integration`, `<60s`)**: Real PostgreSQL 16 + Alembic `upgrade -> downgrade -> upgrade`, least-privilege DB role enforcement, `audit_log` immutability triggers, FastAPI REST/WS auth & RBAC.
5. **Backtest & Anti-Leakage (`@pytest.mark.backtest`)**: **Future-Perturbation Invariance Test** (overwrite `D[T+1..end]` -> outputs for `t <= T` must be bit-for-bit identical), purged/embargoed chronological walk-forward CV, point-in-time `available_at_utc` calendar test, cost stress sweeps (`1x/1.5x/2x/3x` spreads + `0..2p` slippage + commission + triple-Wednesday swap), deterministic replay, and separate reporting of ML accuracy vs post-cost trading profitability.
6. **E2E System (`e2e_sim` every PR / `e2e_mt5_demo` Windows staging)**: Full pipeline on Paper/FakeMT5 in CI + controlled Windows MT5 Demo read-only smoke (`--run-mt5-demo-smoke`) and serialized isolated QA 0.01-lot round-trip (`--run-mt5-demo-exec`).
7. **React UI (`vitest`, RTL, MSW, `playwright`)**: Persistent `DEMO MODE ONLY` banner, stale-feed degraded mode, Kill Switch trigger/re-arm modals, rejected verdict inspector.

### 8.2 Canonical Indicator & Math Verification (Harmonized G4)
- Lock `app/analysis/indicators.py` formulas explicitly (`pandas.ewm(alpha=1/period, adjust=False)` for Wilder RSI/ATR; resolve `bollinger_bands` `ddof=0` vs `VolatilityAnalyzer` `ddof=1`) and validate against independent hand-computed golden vectors (never reusing production helpers as test oracles).
- Enforce `TypeError` / strict rejection if raw `float` enters `app/risk/` or `app/portfolio/`.
- Adversarial negative tests proving zero bypass: missing/forged/expired/replayed/tampered `RiskApprovalToken`, `ACCOUNT_TRADE_MODE_REAL`/`CONTEST` hard-block, rogue AI proposals (`bypass_risk=True`, `mode="live"`), prompt-injected news strings.

### 8.3 10-Scenario Failure, Chaos & Recovery Matrix
Covers: (1) Stale feed; (2) Corrupted OHLC/ticks/10-sigma spikes; (3) PostgreSQL disconnect pre- and post-`order_send`; (4) MT5 crash / `10031` / heartbeat timeout; (5) 10x concurrent duplicate `idempotency_key` replay; (6) 10x concurrent correlated signals (TOCTOU race tested with `SELECT ... FOR UPDATE`); (7) Kill switch triggered mid-burst of 20 proposals + persistence across restart; (8) `SIGKILL` crash mid-order -> restart reconciliation (`UNKNOWN_RECONCILING`); (9) LLM/News HTTP 429/500/timeout -> graceful degradation without blocking Risk/SL loop; (10) Rollover 10x spread / weekend close / NFP blackout.

### 8.4 Upgraded CI Quality Gates & Independent Sign-Off
- **PR Gates**: `ruff`, `mypy --strict`, `bandit`, `semgrep`, `gitleaks`, `pip-audit`, `npm audit`, `import-linter`, hash-locked deps, coverage **`>= 85%` repo-wide** and **`>= 95%` line / `>= 90%` branch** on safety-critical modules (`risk/`, `execution/`, `portfolio/`, `kill_switch/`, `validation.py`).
- **Nightly Gates**: `mutmut` mutation testing on `risk/` (`>= 85%` score), 2,000-example Hypothesis, anti-leakage walk-forward suite, Windows MT5 Demo smoke.
- **No-Self-Approval Sign-Off**: Coder PR -> CI Green -> Independent Tester executes independent verification & publishes command-evidenced Verification Report -> Security Auditor sign-off -> Supervisor approval -> Merge.

---

## Deliverable 9: Security Specification & Threat Model (Security Auditor)

### 9.1 STRIDE + Trading Threat Model Summary

| ID | Threat | Primary Architectural Mitigation |
|---|---|---|
| **T1** | Prompt injection via news/calendar text | Quarantine raw text in Zone 1; typed sanitized DTOs only; strict JSON schema output; zero tools/egress; deterministic Risk Engine enforces SL/TP/sizing/blackouts independently. |
| **T2** | Rogue/compromised AI agent or malicious `pickle` ML model | Zone 2 has zero MT5 creds/SDK/route and read+append-only DB role; Ed25519 tokens enforced by Zone 4; **ban `pickle`/`joblib`** (use `ONNX`/`safetensors`/`skops` + SHA-256 verification). |
| **T3** | Accidental/malicious Live MT5 connection (**CRITICAL**) | 5-layer Demo Lock: no live code path, dedicated portable demo terminal, startup + heartbeat + pre-order `ACCOUNT_TRADE_MODE_DEMO`, exact server + login allowlists, instant `LOCKED_OUT` + `mt5.shutdown()` on drift. |
| **T4** | Credential/secret leakage | Harden `.gitignore`; Windows DPAPI/Credential Manager (local) / Vault (staging); zone-split `BaseSettings`; `SecretStr`; central log/traceback redaction; `DEBUG=False`; CI `gitleaks`. |
| **T5** | Replay / duplicate / race orders | UUIDv7 `idempotency_key`; 5s single-use Ed25519 token bound to canonical payload + `account_login`; atomic PG `executed_tokens` insert before `order_send`; serialized risk reservation. |
| **T6** | Unauthorized FastAPI / WS access & CSWSH | Loopback `127.0.0.1` default (TLS 1.3 + MFA if remote); short-lived JWT in `HttpOnly; Secure; SameSite=Strict` cookies; `viewer`/`operator`/`admin` RBAC; 30s single-use WS tickets; strict `Origin` allowlist; disable `/docs` outside `local_dev`; **zero** order-creation or risk-policy-edit APIs (optional manual close strictly close-only; HITL re-runs Risk Engine). |
| **T7** | Stale / poisoned market data | Zone 1 structural/freshness/spike validator + independent Zone 3 & Zone 4 live quote age/spread re-check pre-order. |
| **T8** | Supply-chain & CI compromise | `permissions: contents: read`; 40-char SHA-pinned GitHub Actions; hash-locked Python/npm deps; `pip-audit`/`npm audit`/`bandit`/`semgrep`; verified official `MetaTrader5` wheels only. |
| **T9** | Audit log tampering | `REVOKE UPDATE/DELETE/TRUNCATE`; DB immutability triggers; SHA-256 hash-chained `audit_log`; periodic `verify_audit_chain.py` + external WORM checkpoints. |

### 9.2 Mandatory Security Sign-Off Gates
- **Gate A (Pre-Implementation)**: Hardened `.gitignore` + clean git history (`gitleaks`), upgraded SHA-pinned CI security pipeline, Python/MT5 wheel parity verified, Trust Zones / Ed25519 / DB role DDL locked.
- **Gate B (Pre-Demo-Run)**: Independent execution passing all 7 negative security test suites (Demo-Lock negative tests, Risk-Bypass & Replay tests, DB Privilege Escalation tests, 4-layer Kill Switch tests, Prompt-Injection fuzzing, Audit Tamper & Canary Secret-Leak tests, API/WS RBAC & CSWSH tests) with zero Critical/High SCA/SAST findings.
- **Out-of-Band Live Trading Barrier**: Future live trading cannot be enabled via agent, DB flag, env toggle, or API call — requires a separate human-approved ADR, full independent Security + Tester + Supervisor sign-off, new signed release artifact, and out-of-band human deployment.

---

## Deliverable 10: React Trading Dashboard Specification (UI Designer)

> **Detailed Specification**: [frontend_spec.md](file:///C:/Users/emman/Desktop/ai_trading_system/docs/frontend/frontend_spec.md) ([review log](file:///C:/Users/emman/Desktop/ai_trading_system/docs/frontend/frontend_spec_review.md))

### 10.1 Persistent Global Shell & 7 Primary Views
- **Non-Collapsible Top Global Safety Header (48px)**: High-contrast amber **`DEMO MODE ONLY — NO REAL MONEY`** badge + execution pill (`MT5 DEMO VERIFIED` / `PAPER SIMULATOR`) + live `HH:MM:SS UTC` & active Forex session/blackout clock + 4 clickable health LEDs (`MT5`, `Feed`, `DB`, `Risk`) + always-accessible crimson **`EMERGENCY KILL SWITCH`** button (`TRADING ARMED [DEMO]` / `HALTED [substate]`). Zero "Enable Live Trading" switch anywhere in UI.
- **7 Primary Screens + Global Inspector Drawer (`?inspect=<correlation_id>`)**:
  1. `/overview` — **Command Center**: Demo balance/equity/margin/PnL KPIs, daily/weekly/max drawdown progress bars (70% warn / 100% breaker), live summary grid.
  2. `/markets` — **Market Watch & MTF Charting**: Live bid/ask/spread/age/`STALE` table + `M1..D1` candlesticks, `app/analysis/` overlays (`EMA 20/50/200`, `SMA`, `BB`), S/R zone bands (graceful empty state until implemented), Entry/SL/TP lines, filled/hollow signal markers, collapsible `RSI`/`MACD`/`Volatility`/`Regime` sub-panes, explicit `Insufficient Data (N/200)` and `STALE FEED` overlays.
  3. `/intelligence` — **AI & Multi-Agent Monitor**: Per-pair cards for Technical 4-point checklist, Fundamental + News Blackout countdown, ML class/confidence/`model_version`, Strategy Generator + Independent Evaluator (`PASS|FAIL`), Hybrid explainability card, pipeline stepper, and LLM Cost/Quota strip.
  4. `/risk` — **Risk Engine & Compliance Console**: Exposure by pair & aggregated currency (highlighting USD clustering), correlation & drawdown gauges, virtualized ledger of **ALL approved AND rejected proposals** with exact rule-by-rule math, and locked read-only Risk Policy view.
  5. `/positions` — **Active Positions & Order/Trade History**: Open demo positions with inline SL/TP visual track, 10-state Order Lifecycle tab, closed trade history with `DEMO_DATA` watermarked export.
  6. `/analytics` — **Performance & Backtest Comparison**: Strict empty state at 0 trades; separates ML prediction accuracy from post-cost trading profitability; equity/underwater drawdown curves overlaid against historical backtests.
  7. `/system` — **Health, Logs & Audit Trail**: MT5 demo verification & reconciliation status, `LIVE_TRADING_ENABLED = false` lock card, alert feed, searchable immutable audit viewer with hash-chain verification badge.

### 10.2 Frontend Stack, Degraded-State UX & Safety Flows
- **Stack**: React 18/19 + TypeScript (strict) + Vite + **TanStack Query v5** (REST + reconnect resync) + **Zustand** (atomic selectors + `rAF` WS coalescing) + **TradingView Lightweight Charts v5 (Apache 2.0)** (live candlesticks/overlays) + **Apache ECharts** (analytics) + **TanStack Table + Virtual** + **Tailwind CSS + Radix UI** + dark-first WCAG AA palette (`JetBrains Mono` `tabular-nums` for prices/timestamps). Types auto-generated from FastAPI OpenAPI (`openapi-typescript`).
- **Fail-Closed Degraded UX**: WS disconnect `>15s` -> exponential backoff + automatic REST snapshot resync on reconnect; live figures dim + `STALE` badge; manual/HITL actions disable while **Emergency Kill Switch stays active over REST**.
- **Safety UX Flows**:
  - *Kill Switch Trip*: Low-friction Radix `AlertDialog` showing open positions/orders, mandatory cancel-pending, optional flatten checkbox, reason -> loud failure modal with CLI fallback if network fails.
  - *Kill Switch Re-Arm*: High-friction 2-gate modal — **Gate 1** live pre-flight checks (MT5 Demo Verified, Feeds Fresh, PostgreSQL/Audit Healthy, Risk Engine Within Limits, Zero Unreconciled Orders, **OS Sentinel Lockfile Cleared**) + **Gate 2** resolution note + typed `"RE-ARM DEMO TRADING"` (never bound to single-key Enter/Space).
  - *Rejected Proposal Inspector*: Slide-over drawer showing primary deterministic rule failure math, full rule-by-rule table, originating AI evidence, and direct link to filtered immutable audit trail.

---

## Deliverable 11: Monitoring, Recovery & Phased Development Roadmap

### 11.1 Health Probes, Watchdog & Deterministic Crash Recovery
- Every service exposes `/health/live` and `/health/ready`; **Health & NTP Watchdog** tracks 5s heartbeats across PG, EventBus, MarketDataCollector, RiskEngine, OrderManager, MT5Gateway, and **host OS NTP clock skew vs PostgreSQL/broker (`>2s` -> alert + `HALT_NEW_ENTRIES`, Gap G3)**.
- **Auto-Protective Trips**: Active-session feed stale `>15s` or MT5 disconnect `>15s` -> `HALT_NEW_ENTRIES`; PostgreSQL unreachable, demo-mode drift, or reconciliation mismatch -> `LOCKED_OUT`.
- **7-Step Deterministic Startup Sequence**: (1) Validate zone-split config & `demo_mt5|paper_sim` lock -> (2) Connect PG & assert Alembic revision -> (3) Read persisted Kill Switch + OS sentinel (fail-closed; never auto-arm) -> (4) Start `services/mt5_gateway` & run 6-point Demo handshake -> (5) Full DB-vs-MT5 state reconciliation (resolve `UNKNOWN_RECONCILING`, sync SL/TP fills, lock out on mismatch) -> (6) Backfill completed OHLCV candles (`>=200` bars for `TrendAnalyzer`, `>=121` for `VolatilityAnalyzer`) -> (7) Start streaming & emit `SYSTEM_STARTED` audit entry.

### 11.2 Phased Development Roadmap & Mandatory Approval Gates

| Phase | Scope | Mandatory Exit & Independent Approval Gates |
|---|---|---|
| **Phase 0: Governance & Foundation Prep** | Ratify Mission 001 & Decisions 1–7; harden `.gitignore`; upgrade SHA-pinned CI + security scanners; empirically verify Python 3.12 vs 3.13 + `MetaTrader5` Windows wheel; consolidate 4 legacy doc folders into `docs/modules/analysis/`; fix verified `app/analysis/` bugs (`TrendAnalyzer`, `indicators.py`, `validation.py`, `market_conditions.py`). | **Human Approval** -> Security Gate A -> Independent Tester PASS -> Supervisor APPROVED. |
| **Phase 1: Core Domain, Persistence & Kill Switch** | `app/domain/` (`Decimal`, 10-state `OrderStatus`, 4-state `KillSwitchState`), zone-split `BaseSettings`, PostgreSQL 16 22-table Alembic schema + least-privilege roles + hash-chained `audit_log` + `executed_tokens`, Phase 1 `AsyncIOEventBus` + PG Outbox, 4-layer Kill Switch + `scripts/kill_switch.py`, `import-linter` rules. | Coder PR -> CI Green -> Independent Tester PASS -> Security Auditor PASS -> Supervisor APPROVED. |
| **Phase 2: Market Data, Sessions, Calendar & Analysis** | `MarketDataCollector`, `DataQualityValidator` (freshness, OHLC, flash-tick quarantine, gaps), IANA `ZoneInfo` sessions & NY rollover guard, `CalendarProvider` (anti-look-ahead), typed `TechnicalAnalyzer` facade + `SupportResistanceAnalyzer`, candle/tick persistence. | Unit + Property + Contract tests -> Independent Tester PASS -> Supervisor APPROVED. |
| **Phase 3: Deterministic Risk Engine, Paper Sim & Backtester** | Pure Python `Decimal` Risk Engine (Gates 0–9, Ed25519 `RiskApprovalToken`), `PaperSimulatorAdapter`, `PortfolioManager`, event-driven walk-forward Backtesting harness with full cost/slippage/swap stress testing. | Hypothesis + `mutmut >=85%` + Adversarial zero-bypass tests (Independent Tester PASS) -> Security Auditor PASS -> Supervisor APPROVED. |
| **Phase 4: Isolated Windows MT5 Demo Gateway** | `services/mt5_gateway/` single-thread process, 6-point Demo-Only + `margin_mode` lock, durable `executed_tokens` replay check, 10-state order machine, heartbeat/reconnect, startup & 30s reconciliation, `FakeMT5Gateway` CI contract suite + Windows Demo smoke/QA suite. | Security Gate B PASS (demo lock, cred isolation, replay, kill switch) -> Independent Tester PASS (chaos/crash/recon) -> Supervisor APPROVED -> **Human Gate**. |
| **Phase 5: Hybrid Intelligence, ML & Optional Bounded LLMs** | Chronological tabular ML (`ONNX`/`skops`, walk-forward OOS validated), Hybrid `StrategyGenerator`, independent `StrategyEvaluator`, optional bounded Phase 5 LLM `fundamental_analyst`/`explainer` behind `LLMGateway` budgets & circuit breakers. | Future-perturbation anti-leakage + walk-forward OOS PASS (Independent Tester) -> Token Manager budget audit -> Security Auditor PASS (prompt-injection fuzzing) -> Supervisor APPROVED. |
| **Phase 6: FastAPI Backend & React Dashboard** | `/api/v1/*` REST + `/ws/v1/{market,dashboard}` with RBAC (`viewer`/`operator`), React TypeScript dashboard (persistent `DEMO MODE ONLY` banner, Lightweight Charts + ECharts, Risk Console, Audit Viewer, 2-gate Kill Switch UX). | API/WS auth & CSWSH audit (Security Auditor PASS) -> Vitest + Playwright E2E PASS (Independent Tester) -> Supervisor APPROVED. |
| **Phase 7: Demo Soak & Operational Readiness** | 2–4 week continuous MT5 Demo soak test, chaos & kill-switch drills, reconciliation accuracy audit, walk-forward vs demo drift report, token/cost telemetry report. | Independent Tester + Security Auditor + Supervisor final report -> **Human Review**. *(Live trading remains architecturally excluded & blocked.)* |

---

## Section 12: Unresolved Questions & Decisions Requiring Human Approval

Please review and confirm your decisions on these **7 consolidated items** before Phase 0 begins (recommended defaults marked):

1. **Python Version & Hosting Topology**:
   - *(Recommended)* Pin core workspace & CI to **Python 3.12 LTS** (or keep **3.13** if Phase 0 empirical Windows wheel check confirms `MetaTrader5` + ML stack compatibility), and always run `services/mt5_gateway/` in its own isolated Windows virtualenv.
   - Choose topology: **(A)** Single Windows host (native `mt5_gateway` + local/Docker Postgres/API/UI) vs **(B)** Linux/Docker core + separate Windows host for `mt5_gateway`. *(Also determines **127.0.0.1 mTLS** vs **Windows Named Pipes** IPC, and self-hosted Windows staging runner vs manual local Windows QA sign-off).*
2. **MT5 Demo Broker & Account Parameters**:
   - Confirm target regulated MT5 demo broker, exact `MT5_ALLOWED_DEMO_SERVERS` and `MT5_ALLOWED_ACCOUNT_LOGINS`, base currency (`USD`), starting demo balance, leverage (**`1:30` recommended**), and account mode (**`HEDGING`** vs **`NETTING`**).
3. **Risk Policy & Drawdown Governance**:
   - Ratify Phase 1 pairs (`EURUSD`, `GBPUSD`, `USDJPY`) and default limits: **`0.5%`** per trade, **`1.0%`** per pair, **`1.5%`** single currency / correlated cluster (`|rho_60d| >= 0.70`), **`2.5%`** total open risk, **`5:1`** max effective leverage, **`2%`** daily / **`4%`** weekly / **`8%`** max DD.
   - Choose margin-level floor: **`500%`** (conservative, Market Researcher) vs **`300%`** (Chief Architect).
   - Confirm daily DD reset anchor (**`17:00 America/New_York` recommended** vs `00:00 UTC`, equity incl. floating PnL) and holding policy (**intraday-only flat before Fri `15:00 NY`** vs overnight/weekend permitted).
4. **Kill Switch Flatten, Operator Controls & Dashboard Access**:
   - On `8%` max-DD breach: **`EMERGENCY_FLATTEN`** (auto-close open demo positions) vs **`HALT_NEW_ENTRIES`** (block new trades, keep broker-side SL/TP active)? And in UI Kill Switch modal, default `Flatten open positions` checkbox to **OFF** *(recommended)* or **ON**?
   - Dashboard access in Phase 1: **Local-only `127.0.0.1`** *(recommended for Phase 1)* vs LAN/remote (requires TLS 1.3 + MFA from Day 1)? Ship full `viewer`+`operator` RBAC in Phase 1?
   - Default demo automation mode: **`DEMO SEMI-AUTO (HITL APPROVAL)`** vs **`DEMO AUTO (RISK-GATED)`**? Enable strictly close-only **Manual Demo Close** endpoint on FastAPI?
5. **Historical Data & Economic Calendar Providers**:
   - Approve **Dukascopy (`.bi5`) / TrueFX** as the multi-year historical tick source for backtesting/ML (with documented spread/slippage calibration offset vs MT5 demo)?
   - Select Economic Calendar source: **Option A** (read-only MQL5 Calendar Bridge + free FRED/ALFRED) vs **Option B** (Finnhub/FMP free API + FRED) vs paid API (EODHD/TradingEconomics).
6. **AI / Token Governance & Runtime LLM Phasing**:
   - Confirm **Phases 1–4 = `$0` runtime LLM** (`RUNTIME_LLM_ENABLED=false`), introducing bounded LLM advisory agents in **Phase 5** only after deterministic + ML demo baseline is validated?
   - Ratify target monthly USD caps for **Plane A (Dev)** and **Phase 5 Plane B (Runtime; suggested `$2/day`, `$40/mo`)**, cloud vs hybrid/local LLM provider, `LLM_OFFLINE_DEGRADED` behavior (**Mode A: deterministic continue** vs **Mode B: strict `HOLD`**), and updating `.agents/agents/*.md` from `model: inherit` to tiered assignments.
7. **Stack & Scope Trade-Offs**:
   - Phase 1 EventBus: **`AsyncIOEventBus` + PG Outbox** *(recommended)* vs Redis Streams Day 1?
   - Packaging: **`pyproject.toml` + `uv`** *(recommended)* vs `pip-tools`?
   - Frontend charting: **TradingView Lightweight Charts + Apache ECharts** *(recommended, keeping Plotly for Python notebooks)*?
   - `SupportResistanceAnalyzer`: Single price lines vs **shaded price zones (`zone_low`, `zone_high`, `touches`, `strength`, `timeframe`)** *(recommended)*, and Phase 1 vs Phase 2 priority?
   - `MarketConditionsAnalyzer`: Preserve existing `moderate -> weak_<dir>` mapping or introduce `moderate_<dir>`?
