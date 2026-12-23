# ADR-001: Mission 001 & Phase 0 Ratified Architecture Defaults

- **Status**: Accepted (Ratified by Human Owner — Mission 001 Approval)
- **Date**: 2026-12-23
- **Scope**: Governance & Foundation Prep (Phase 0) through Demo Soak (Phase 7)
- **Reference**: `docs/architecture/mission_001_architecture.md`

---

## Context

Mission 001 produced a harmonized multi-specialist architecture for the AI Forex Trading System covering 15 required capabilities, 11 architecture deliverables, and 7 strict trading-safety restrictions. All 10 cross-deliverable conflicts (`C1`–`C10`) and 6 supervisor-identified gaps (`G1`–`G6`) were resolved prior to human sign-off. The user approved Mission 001 with its recommended defaults so Phase 0 foundation work can proceed cleanly.

---

## Ratified Decisions & Defaults

1. **Strict Demo-Only Safety Ceiling**:
   - Allowed `ExecutionMode` values are strictly `paper_sim` and `demo_mt5`. No live-trading enum, code path, UI toggle, or live credential slot exists in Mission 001.
   - All orders require a fresh (`<= 5s` TTL), single-use **Ed25519-signed `RiskApprovalToken`** minted exclusively by the independent pure-Python `Decimal` `DeterministicRiskEngine` and verified against PostgreSQL `executed_tokens` before execution.
   - 4-state fail-closed Emergency Kill Switch (`ARMED`, `HALT_NEW_ENTRIES`, `EMERGENCY_FLATTEN`, `LOCKED_OUT`) backed by an out-of-band OS sentinel (`C:\ProgramData\ai_forex\KILL_SWITCH.LOCK`), PostgreSQL `system_control`, automated breakers, and operator UI. Manual human-only re-arm.

2. **Python Runtime, Packaging & Hosting Topology**:
   - Standardize metadata/tooling in `pyproject.toml` alongside cross-platform pinned `requirements.txt` and isolated Windows-only `requirements-mt5.txt` (`MetaTrader5; sys_platform == "win32"`).
   - Local development host is verified on Python 3.13 (`win_amd64`); `services/mt5_gateway/` will run in its own isolated Windows virtualenv with empirical `MetaTrader5` wheel verification prior to Phase 4.
   - Single-host Windows local development topology (`127.0.0.1` loopback default) with `services/mt5_gateway/` isolated from `app/agents/`, `app/strategies/`, and FastAPI.

3. **Initial Universe, Timezones & Risk Policy Defaults**:
   - Phase 1 currency pairs: `EURUSD`, `GBPUSD`, `USDJPY` (canonical 6-char ISO format `^[A-Z]{6}$`).
   - All internal timestamps in UTC `TIMESTAMPTZ`; Forex sessions and daily rollover (`17:00 America/New_York`) computed via `zoneinfo.ZoneInfo("America/New_York")`.
   - Default deterministic risk limits: `0.5%` per trade, `1.0%` per pair, `1.5%` single-currency / correlated cluster (`|rho_60d| >= 0.70`), `2.5%` total open risk, `5:1` max effective leverage, `2%` daily / `4%` weekly / `8%` max drawdown (daily reset at `17:00 America/New_York`, equity including floating PnL), intraday-flat before Friday `15:00 NY`, conservative `500%` margin-level floor.

4. **Control Plane, Event Bus & UI Stack**:
   - Phase 1 `EventBus`: in-process `AsyncIOEventBus` + PostgreSQL transactional outbox (swappable to Redis Streams in Phase 2+ behind the same `EventBus` protocol).
   - Dashboard access in Phase 1: local-only `127.0.0.1`, default `DEMO SEMI-AUTO` posture, Kill Switch UI `Flatten open positions` unchecked by default.
   - Frontend stack: React + TypeScript + Vite + TradingView Lightweight Charts (Apache 2.0) + Apache ECharts.
   - Drop `pandas-ta`; keep pure `pandas`/`numpy` indicators in `app/analysis/`.

5. **AI / Runtime LLM Phasing & Analysis Contracts**:
   - `RUNTIME_LLM_ENABLED=false` across Phases 1–4 (`$0` runtime LLM spend until deterministic + ML demo baseline is validated; bounded advisory LLMs deferred to Phase 5).
   - `SupportResistanceAnalyzer` (planned) will emit shaded price zones (`zone_low`, `zone_high`, `touches`, `strength`, `timeframe`).
   - `app/analysis/` public exports remain backwards-compatible while Phase 0 fixes verified defects (`validation.py`, `indicators.py`, `trend_analysis.py`, `market_conditions.py`).

---

## Deferred Human Inputs (Required Prior to Phase 4 — MT5 Demo Gateway)

The following broker-specific parameters are **intentionally NOT hardcoded** and MUST be supplied by the human operator via secure out-of-band configuration (Windows Credential Manager / DPAPI or isolated `.env.mt5`) before Phase 4 execution testing begins:

1. Selected regulated MT5 Demo broker & server name(s) (`MT5_ALLOWED_DEMO_SERVERS`).
2. Approved MT5 Demo account login ID(s) (`MT5_ALLOWED_ACCOUNT_LOGINS`).
3. Demo account base currency (default expected `USD`), starting demo balance, leverage (recommended `1:30`), and broker margin mode (`ACCOUNT_MARGIN_MODE_RETAIL_HEDGING` vs `NETTING`) for the Gateway startup assertion.
4. Portable MT5 Demo terminal path (`MT5_TERMINAL_PATH`) and chosen historical tick / economic calendar provider credentials.
