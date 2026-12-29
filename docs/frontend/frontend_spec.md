# AI Forex Demo Trading System — React Dashboard Frontend Specification

- **Status**: Draft for Chief Architect / Security Auditor / Supervisor review — **documentation only, zero code**
- **Author**: UI Designer (Plane A)
- **Delivery phase**: Phase 6 (FastAPI Backend & React Dashboard), per mission_001_architecture.md §11.2
- **Sources of truth (do not contradict)**: `AGENTS.md`; `docs/architecture/mission_001_architecture.md` (§3.3, §3.5, §4.2, §5, §7.3, Deliverable 10, §11.2); `docs/adr/ADR-001-phase0-architecture-defaults.md`; `.agents/agents/ui-designer.md`
- **Approved presentation decisions**: ASCII/mermaid wireframes only; desktop-first, tablet read-only, no mobile; location `docs/frontend/`.

---

## 1. Scope & Non-Goals

### 1.1 In scope
A React 18/19 + TypeScript (strict) + Vite dashboard (TanStack Query v5, Zustand, TradingView Lightweight Charts v5, Apache ECharts, TanStack Table + Virtual, Tailwind CSS, Radix UI). It covers account overview, live prices, open positions, trade/order history, agent activity, risk monitoring, P&L, system health, alerts and emergency stop controls for **demo-only** execution (`paper_sim` | `demo_mt5`).

### 1.2 Hard non-goals (must not exist anywhere in the bundle)
| # | Prohibited | Rationale |
|---|---|---|
| NG-1 | Any "Enable Live Trading" toggle, live-mode enum value, or live credential field | ADR-001 §1; Arch Invariant 3 |
| NG-2 | Any order-entry form (new order, size, side, modify SL/TP, reverse) | §3.5: no `POST /api/v1/orders` |
| NG-3 | Any risk-policy editing UI | §3.5: no `PUT /api/v1/risk/policy`; policy is read-only |
| NG-4 | Any client-side holding, display or forwarding of `RiskApprovalToken` | §3.4 / G5: tokens never leave Zones 3–4 |
| NG-5 | Fabricated, sample, simulated or "illustrative" performance figures in production builds | ui-designer.md |
| NG-6 | Broker credentials or MT5 login/password fields | AGENTS.md Safety #8 |
| NG-7 | Mobile layouts (<768px) | Approved decision |

### 1.3 Backend status labelling
The backend **does not exist yet**. Every data source in this spec carries a status label in this format:

> **NYI(P6←Pn)** = "backend endpoint not yet implemented (Phase 6 API; data producer delivered in Phase n)".

| Producer phase | Data |
|---|---|
| P1 | Kill switch, `system_control`, `kill_switch_events`, `audit_log` |
| P2 | Market ticks/candles, sessions, calendar, technical analysis, S/R zones |
| P3 | Risk decisions, risk policy, portfolio snapshots, positions (paper), backtests |
| P4 | MT5 demo verification, reconciliation, broker orders/fills |
| P5 | ML predictions, strategy proposals/evaluations, LLM telemetry, HITL proposals |

### 1.4 No-fabrication rule (normative)
1. The UI renders **only** values received from the API. When a value is absent, null or not yet produced, the UI shows an **empty state** (e.g. "No demo trades yet — analytics require ≥1 closed trade"). It never shows zero-filled charts, placeholder curves or invented numbers.
2. `0` and `null` are different. `"0.00"` from the API renders as zero. `null` renders as `—` with an `aria-label="not available"`.
3. MSW fixtures and Storybook data exist only in test and dev builds. CI fails if the production bundle contains the MSW worker or the fixture module path (see §10).
4. All wireframes in this document use placeholders such as `‹bid›` and `‹pct›`. They intentionally contain no example figures.

---

## 2. Information Architecture

```mermaid
flowchart LR
    SHELL["Global Shell: Safety Header + Side Nav"] --> OV["/overview Command Center"]
    SHELL --> MK["/markets Market Watch and MTF Charts"]
    SHELL --> IN["/intelligence AI and Multi-Agent Monitor"]
    SHELL --> RK["/risk Risk Engine and Compliance"]
    SHELL --> PS["/positions Positions, Orders, History"]
    SHELL --> AN["/analytics Performance and Backtests"]
    SHELL --> SY["/system Health, Alerts, Audit"]
    SHELL -.-> INS["Inspector Drawer ?inspect=correlation_id (any route)"]
    SHELL -.-> KSD["Kill Switch Dialogs (global, modal)"]
```

| Route | Title | Primary user question | Nav key |
|---|---|---|---|
| `/overview` | Command Center | "Is the demo account safe and what is it doing right now?" | `g o` |
| `/markets` | Market Watch | "Are prices fresh, and what do the charts and analysis say?" | `g m` |
| `/intelligence` | Agent Monitor | "What did each agent conclude, and why?" | `g i` |
| `/risk` | Risk Console | "What did the Risk Engine approve or reject, and how close are we to limits?" | `g r` |
| `/positions` | Positions & History | "What is open, what is in flight, what has closed?" | `g p` |
| `/analytics` | Performance | "How has the demo performed, after costs, against backtests?" | `g a` |
| `/system` | System & Audit | "Is every component healthy and is the audit trail intact?" | `g s` |
| `/login` | Operator Login | "Authenticate to view or operate the demo dashboard" | — |

- **Default route**: `/` redirects to `/overview`. Unknown routes go to a 404 page with the shell intact.
- **Inspector drawer**: setting `?inspect=<correlation_id>` (UUIDv7) on any route opens a right-hand drawer that traces one `correlation_id` end to end. The query param is preserved on navigation so links can be shared. `Esc` closes the drawer and removes the param. The param is validated against a UUID regex; anything invalid is ignored and a toast reports "Invalid correlation id".
- **Deep-link params** (URL is the source of truth for view state): `/markets?symbol=EURUSD&tf=M15`, `/risk?verdict=REJECTED&symbol=GBPUSD`, `/positions?tab=orders&status=UNKNOWN_RECONCILING`, `/system?tab=audit&q=…`. Symbols in URLs use the canonical `EURUSD`. The UI always displays `display_symbol` (`EUR/USD`) from `/api/v1/market/pairs`.

---

## 3. Global Shell

### 3.1 Wireframe (desktop ≥1280px)
```
┌─────────────────────────────────────────── SAFETY HEADER 48px · position:sticky · NOT collapsible ────────────────────────────────────────────┐
│[▲ DEMO MODE ONLY — NO REAL MONEY] [◉ MT5 DEMO VERIFIED]│ ‹HH:MM:SS› UTC · ‹SESSION› · ⚠ ‹BLACKOUT› ends ‹mm:ss› │ ●MT5 ●Feed ●DB ●Risk │ [■ EMERGENCY KILL SWITCH · TRADING ARMED [DEMO]] │ ‹user› (‹role›) ▾│
├────────┬───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
│ ⌂ Ovw  │ [degraded/stale banner slot — only rendered when active]                                                                               │
│ ↗ Mkts │                                                                                                                                        │
│ ✦ Intel│                                   ROUTE CONTENT (min-width 1024px; horizontal scroll below)                                            │
│ ⛨ Risk │                                                                                                                                        │
│ ▤ Pos  │                                                                                                                                        │
│ ∿ Anlyt│                                                                                                                  ┌── Inspector drawer ──┐│
│ ⚙ Sys  │                                                                                                                  │ 480px, overlays      ││
│ ────── │                                                                                                                  │ content, focus-trap  ││
│ 🔔 ‹n› │                                                                                                                  └──────────────────────┘│
│ « fold │                                                                                                                                        │
└────────┴───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
 Side nav: 200px expanded / 56px icon rail (user-collapsible, state persisted in Zustand uiSlice → sessionStorage; never tokens)
```

### 3.2 Header elements
| Element | Behaviour | Source | Status |
|---|---|---|---|
| **DEMO badge** | Static text `DEMO MODE ONLY — NO REAL MONEY`, amber bg `#F2C94C`, text `#1A1300`, ▲ icon. Always rendered, including on error, 404 and login pages. Not configurable. | Static | n/a |
| **Execution pill** | `MT5 DEMO VERIFIED` (◉ green outline) only when `execution_mode="demo_mt5"` AND `demo_verified=true`. `PAPER SIMULATOR` (◇ blue outline) when `paper_sim`. `MT5 DEMO — UNVERIFIED` (⚠ red) when `demo_mt5` and not verified. `MODE UNKNOWN` (? grey) when health is unavailable. **Any other `execution_mode` value → full-screen blocking error "Unsupported execution mode received — contact operator"**, kill switch remains usable. | `GET /api/v1/system/health` + `system.health.heartbeat` via WS dashboard | NYI(P6←P4) |
| **UTC clock** | `HH:MM:SS UTC`, ticks every 1s from **server-corrected time** (`Date.now() + serverOffsetMs`; offset from the `server_time_utc` response header / WS heartbeat). Shows ⚠ when the browser↔server offset exceeds 2s. | Response header + WS heartbeat | NYI(P6←P1) — **GAP-03** |
| **Session / blackout** | Active sessions (`SYDNEY`, `TOKYO`, `LONDON`, `NEW_YORK`, overlaps) + regime (`ACTIVE` 5s stale threshold / `ASIAN_OFFPEAK` 15s). When a blackout is active: `⚠ NEWS BLACKOUT ‹event›` or `ROLLOVER BLACKOUT` / `SESSION BLOCKED` + countdown to end. Otherwise the next blackout + countdown. | `GET /api/v1/calendar/events` + `calendar.blackout.updated` | NYI(P6←P2) — **GAP-10** |
| **Health LEDs** | 4 LEDs: `MT5`, `Feed`, `DB`, `Risk`. Each shows shape + label + colour: ● HEALTHY (green), ◐ DEGRADED (amber), ✕ DOWN (red), ? UNKNOWN (grey). Click navigates to `/system?component=<id>`. Tooltip shows last heartbeat age. In `paper_sim` the MT5 LED shows `N/A (paper)`. | `system/health` + heartbeat | NYI(P6←P1/P4) |
| **Kill Switch button** | Crimson, always enabled for `operator` (even in degraded mode — uses REST). Label by state: `ARMED` → `■ EMERGENCY KILL SWITCH · TRADING ARMED [DEMO]`; `HALT_NEW_ENTRIES` → `⏸ HALTED [HALT_NEW_ENTRIES]`; `EMERGENCY_FLATTEN` → `⏹ HALTED [EMERGENCY_FLATTEN] · flattening…`; `LOCKED_OUT` → `🔒 HALTED [LOCKED_OUT] · Re-arm…`; unknown → `? KILL SWITCH STATE UNKNOWN` (treated as not-ARMED for all gating). Viewer: same label, non-interactive status chip (`aria-disabled`, tooltip "Operator role required"). | `GET /api/v1/safety/kill-switch` + `system.killswitch.changed` | NYI(P6←P1) |
| **User menu** | Username, role badge, session expiry, Logout. | `GET /api/v1/auth/me` | **GAP-01** |

### 3.3 Global banners (stacked below header, max 2 visible, never cover the header)
| Priority | Condition | Text | Style |
|---|---|---|---|
| 1 | Kill switch ≠ ARMED | `TRADING HALTED — ‹state› since ‹ts› (‹trigger_source›: ‹reason›)` | crimson, `role="alert"` once on change |
| 2 | WS dashboard disconnected >15s | `LIVE UPDATES LOST — DEGRADED MODE. Figures may be stale. Approvals and manual close disabled. Kill switch remains available.` | amber |
| 3 | Any priced symbol stale | `STALE FEED: ‹display_symbols›` | amber |
| 4 | `RUNTIME_LLM_ENABLED=false` (Phases 1–4) | shown only on `/intelligence`: `Runtime LLM agents disabled (Phase 5)` | info |

---

## 4. Per-Screen Specifications

Conventions for every screen:
- **States**: `loading` (skeletons with the same geometry, `aria-busy="true"`; never spinners over stale data without a label) · `empty` (explicit sentence plus the reason, e.g. "No open demo positions") · `stale` (values kept but dimmed to `--text-muted`, ⏱ `STALE ‹age›` badge, `aria-describedby` on the stale reason) · `error` (inline card: error code, `request_id`, Retry button; other panels unaffected) · `insufficient-data` (analysis has fewer than the required bars: `Insufficient Data (N/200)`) · `not-yet-available` (producer phase not delivered, e.g. endpoint returns 404/501: "This data source is not yet implemented (Phase n)").
- **RBAC**: `viewer` = read-only everywhere. `operator` = viewer + Kill Switch trip/re-arm + HITL decisions + risk-reducing manual close + alert ack. The UI hides nothing for safety awareness: operator-only controls render disabled with an explanatory tooltip for viewers. **The server is authoritative**; UI gating is convenience only.
- Interfaces referenced below (`PriceTick`, `PortfolioSnapshot` etc.) are defined in §5.2.

### 4.1 `/overview` — Command Center
```
┌ Command Center ─────────────────────────────────────────────────── as of ‹ts› · ● LIVE / ⏱ STALE ┐
│┌Balance────┐┌Equity─────┐┌Margin level┐┌Free margin┐┌Floating P&L┐┌Daily P&L──┐┌Open positions┐│
││‹ccy› ‹v›  ││‹ccy› ‹v›  ││ ‹pct›%     ││‹ccy› ‹v›  ││ ▲/▼ ‹v›    ││ ▲/▼ ‹v›   ││ ‹n› / ‹max›   ││
│└───────────┘└───────────┘└────────────┘└───────────┘└────────────┘└───────────┘└──────────────┘│
│┌Drawdown circuit breakers──────────────────────────┐┌Safety state───────────────────────────────┐│
││Daily   [██████░░░░░░] ‹pct› / ‹limit›  ⚠ at 70%   ││Kill switch: ‹state icon+label›            ││
││Weekly  [███░░░░░░░░░] ‹pct› / ‹limit›             ││Changed ‹ts› by ‹actor› · ‹reason›         ││
││Max     [█░░░░░░░░░░░] ‹pct› / ‹limit›             ││Mode: ‹execution pill› · Automation ‹mode› ││
││Reset at 17:00 America/New_York (‹countdown›)      ││Reconciliation: ‹status› ‹ts›              ││
│└───────────────────────────────────────────────────┘└───────────────────────────────────────────┘│
│┌Market summary───────────────────────────┐┌Pending HITL approvals (operator)───────────────────┐│
││Pair    Bid    Ask    Sprd  Age  State   ││EUR/USD BUY  ‹ttl›s  [Review →]                     ││
││EUR/USD ‹›     ‹›     ‹›    ‹›   ● LIVE  ││ (empty: "No proposals awaiting approval")          ││
│└─────────────────────────────────────────┘└────────────────────────────────────────────────────┘│
│┌Open positions (compact, links /positions)┐┌Recent alerts (5)──────────── [View all → /system] ┐│
│└──────────────────────────────────────────┘└───────────────────────────────────────────────────┘│
│┌Recent risk verdicts (last 10, APPROVED ✓ and REJECTED ✕) — row click → ?inspect=‹corr_id›────┐│
│└───────────────────────────────────────────────────────────────────────────────────────────────┘│
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```
**Component tree**: `OverviewPage` → `KpiStrip`(`KpiCard`×7) · `DrawdownPanel`(`BreakerBar`×3, `ResetCountdown`) · `SafetyStatePanel` · `MarketSummaryTable` · `HitlQueueCompact` · `PositionsCompact` · `AlertsCompact` · `VerdictsCompact`.

| Element | Source | Type | Status |
|---|---|---|---|
| KPIs, DD bars, open count | `GET /api/v1/portfolio` + WS dashboard `portfolio.snapshot.updated` | `PortfolioSnapshot` | NYI(P6←P3) |
| DD limits (`‹limit›`), max positions | `GET /api/v1/risk/policy` | `RiskPolicyView` | NYI(P6←P3) |
| Daily P&L | derived server-side (`equity − daily_start_equity`) — **must be a server field** | `DecimalString` | **GAP-12** |
| Safety state | `GET /api/v1/safety/kill-switch` + `system.killswitch.changed` | `KillSwitchStatus` | NYI(P6←P1) |
| Automation mode | not defined | `'DEMO_SEMI_AUTO' \| 'DEMO_AUTO'` | **GAP-28** |
| Market summary | `GET /api/v1/market/prices` + WS market `market.tick.valid` | `PriceTick[]` | NYI(P6←P2) |
| HITL queue | `GET /api/v1/safety/approvals` + WS dashboard | `HitlApproval[]` | NYI(P6←P5) — **GAP-16** |
| Positions compact | `GET /api/v1/trades/open` + `execution.fill.recorded` / `portfolio.snapshot.updated` | `Position[]` | NYI(P6←P3/P4) |
| Alerts | `GET /api/v1/alerts?limit=5` + WS dashboard | `Alert[]` | NYI(P6←P1) — **GAP-17** |
| Verdicts | `GET /api/v1/risk/verdicts?limit=10` + `risk.verdict.issued` | `RiskDecisionSummary[]` | NYI(P6←P3) |

- **BreakerBar semantics**: fill = `dd_pct / limit_pct`. 0–69% neutral; ≥70% amber + ⚠ "Warning"; ≥100% crimson + ⛔ "Breaker tripped". Text is always visible; colour is never the only signal. Bar width uses `toChartNumber()` (§5.6); the text comes from the original strings.
- **States**: no portfolio snapshot yet → empty "No portfolio snapshot received yet (Portfolio Manager, Phase 3)". `margin_level_pct=null` (no open positions) → `—` with tooltip "No margin in use".
- **RBAC**: HITL "Review" opens Inspector for both roles; Approve/Reject is operator-only (§6.4).

### 4.2 `/markets` — Market Watch & MTF Charting
```
┌ Market Watch ───────────────────────────────────────────────────────────────────────────────────────┐
│┌Pairs──────────────────────────────────────────┐┌ EUR/USD · [M1][M5][M15][H1][H4][D1] · overlays ▾ ┐│
││Pair     Bid     Ask     Sprd(p) Age   State   ││ ┌ candlestick (Lightweight Charts, Bid OHLC) ──┐ ││
││EUR/USD  ‹›▲     ‹›      ‹›      ‹s›   ● LIVE  ││ │ EMA20/50/200 · BB · S/R zone bands           │ ││
││GBP/USD  ‹›      ‹›      ‹›      ‹s›   ⏱ STALE ││ │ Entry ─ SL ─ TP lines (open position only)   │ ││
││USD/JPY  ‹›▼     ‹›      ‹›      ‹s›   ● LIVE  ││ │ ● filled = executed / ○ hollow = rejected sig│ ││
│└───────────────────────────────────────────────┘│ │ [overlay: STALE FEED] [Insufficient Data N/200]│ ││
│┌Analysis snapshot (closed bars only)───────────┐│ └──────────────────────────────────────────────┘ ││
││Trend ‹label› ‹strength› · Vol ‹class›          ││ ▸ RSI(14)  ▸ MACD  ▸ Volatility  ▸ Regime (panes)││
││Condition ‹label› · Analyzer ‹version› ‹ts›     ││ [Show data table] (accessible alternative)        ││
│└───────────────────────────────────────────────┘└───────────────────────────────────────────────────┘│
│┌Economic calendar (next 24h, blackout windows shaded)───────────────────────────────────────────────┐│
│└────────────────────────────────────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
**Component tree**: `MarketsPage` → `PairsTable`(`PriceCell`, `AgeCell`, `FreshnessBadge`) · `ChartPanel`(`TimeframeTabs`, `OverlayMenu`, `CandleChart`, `SubPaneStack`, `ChartStateOverlay`, `ChartDataTable`) · `AnalysisSnapshotCard` · `CalendarStrip`.

| Element | Source | Type | Status |
|---|---|---|---|
| Pairs list, display names, pip size | `GET /api/v1/market/pairs` | `Instrument[]` | NYI(P6←P2) |
| Bid/Ask/Spread/Age | `GET /api/v1/market/prices` snapshot + WS market `market.tick.valid` (4–10 Hz) | `PriceTick` | NYI(P6←P2) |
| Rejected-data indicator | WS market stale flags / `market.data.rejected` | `DataRejectedEvent` | NYI(P6←P2) — **GAP-11** |
| Candles | `GET /api/v1/market/candles?symbol&timeframe&limit` + WS market `market.candle.closed` | `Candle[]` | NYI(P6←P2) — **GAP-22** |
| Overlays/indicators, S/R zones | `GET /api/v1/market/analysis/{symbol}?timeframe` + `analysis.technical.completed` | `TechnicalAnalysisView` | NYI(P6←P2) — **GAP-22/23** |
| Signal markers, Entry/SL/TP | `GET /api/v1/signals?symbol` ; `GET /api/v1/trades/open` | `SignalSummary[]`, `Position[]` | NYI(P6←P5/P3) |
| Calendar | `GET /api/v1/calendar/events?from&to` + `calendar.blackout.updated` | `CalendarEvent[]` | NYI(P6←P2) |

- **Price rendering**: strings rendered as-is, padded to instrument digits derived from `pip_size` (**GAP-24**). The last digit (pipette) is rendered smaller. Direction since the previous tick is ▲/▼ plus colour plus a 300ms background flash (flash is suppressed under `prefers-reduced-motion`). The direction comparison uses the decimal library, not floats.
- **Stale rule**: `STALE` when `server_now − ts_utc > threshold` (5s in London/NY, 15s Asian/off-peak, threshold from session regime) OR server `is_stale=true` OR the WS market channel is disconnected. Whichever is most pessimistic wins.
- **Chart states**: `insufficient-data` overlay `Insufficient Data (N/200)` for TrendAnalyzer (N/121 for volatility) driven by server-provided `bars_available/bars_required`. Indicators on the incomplete bar are never drawn. The live forming candle is drawn hollow-dashed and labelled "forming". Session gaps are not forward-filled (gap marker). S/R not yet produced → legend item "S/R zones: not yet available (Phase 2)".
- **RBAC**: identical for both roles (read-only screen).

### 4.3 `/intelligence` — AI & Multi-Agent Monitor
```
┌ Agent Monitor ───────────────────────── [Runtime LLM agents disabled (Phase 5)] ─────────────────────┐
│ Pipeline stepper (latest correlation per pair):                                                      │
│  Candle ▸ Technical ▸ Fundamental ▸ ML ▸ Proposal ▸ Evaluator ▸ Risk Engine ▸ Order ▸ Fill            │
│   ✓        ✓           ✓            —     ✓          ✕ FAIL      ·            ·       ·              │
│┌ EUR/USD ─────────────────────┐┌ GBP/USD ─────────────────────┐┌ USD/JPY ─────────────────────┐      │
││Technical checklist (4)       ││ …                            ││ …                            │      │
││ ✓ trend ✓ momentum ✕ vol …   ││                              ││                              │      │
││Fundamental: bias ‹› · ⚠ NEWS ││                              ││                              │      │
││ BLACKOUT ends ‹mm:ss›        ││                              ││                              │      │
││ML: ‹class› ‹conf› v‹model›   ││                              ││                              │      │
││Proposal: ‹side› ‹ts›         ││                              ││                              │      │
││Evaluator (independent): PASS ││                              ││                              │      │
││Explain ▸ (Tier-0 template)   ││                              ││                              │      │
││[Inspect ↗]                   ││                              ││                              │      │
│└──────────────────────────────┘└──────────────────────────────┘└──────────────────────────────┘      │
│┌ Signal feed (virtualized; filters: pair, stage, verdict) ──────────────────────────────────────────┐ │
│┌ LLM cost / quota strip: ‹spent›/‹cap› today · breaker ‹NORMAL|THROTTLED|LLM_OFFLINE_DEGRADED› ─────┐ │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
**Component tree**: `IntelligencePage` → `PipelineStepper` · `PairAgentCard`×N(`TechChecklist`, `FundamentalBlock`, `BlackoutCountdown`, `MlBlock`, `ProposalBlock`, `EvaluatorBlock`, `ExplainBlock`) · `SignalFeed` · `LlmCostStrip`.

| Element | Source | Type | Status |
|---|---|---|---|
| Technical checklist | `GET /api/v1/market/analysis/{symbol}` + `analysis.technical.completed` | `TechnicalAnalysisView` | NYI(P6←P2) |
| Fundamental + blackout | `GET /api/v1/signals/{correlation_id}` (fundamental part) + `calendar.blackout.updated` | `FundamentalView` | NYI(P6←P2/P5) — **GAP-15** (no WS topic for `analysis.fundamental.updated` to Dashboard) |
| ML block | `GET /api/v1/signals/{correlation_id}` | `MlPredictionView` | NYI(P6←P5) — **GAP-15** (no ML predictions table in §5) |
| Proposal / evaluator / stepper | `GET /api/v1/signals`, `GET /api/v1/signals/{correlation_id}` | `SignalSummary`, `SignalTrace` | NYI(P6←P5) — **GAP-14** (stage events not on Dashboard WS) |
| LLM strip | `GET /api/v1/telemetry/llm/summary`, `/budget-status` (poll 60s) | `LlmBudgetStatus` | NYI(P6←P5) |

- **Separation-of-duty display**: the Evaluator block always shows `evaluator_id` and `strategy_id`. If they are equal (which should be impossible), it shows ⛔ `SELF_APPROVAL_BLOCKED` in crimson.
- **Fail-closed display**: when `technical.status="insufficient_data"` or `volatility="unavailable"`, the card shows `HOLD — evaluator fails closed (G6)`. It never shows a directional bias.
- **States**: Phases 1–4 → ML/LLM blocks show "Not active until Phase 5". This is not an error.
- **RBAC**: read-only for both.

### 4.4 `/risk` — Risk Engine & Compliance Console
```
┌ Risk Console ──────────────────────────────────────────────────────────── policy v‹ver› (read-only) ┐
│┌Exposure by pair (% equity at risk)──┐┌Net currency exposure──────────┐┌Drawdown gauges──────────────┐│
││EUR/USD [███░░] ‹pct› / ‹cap›        ││USD [██████░] ‹pct› / ‹cap› ⚠  ││Daily ◔ ‹pct›/‹lim›           ││
││GBP/USD …                            ││EUR … GBP … JPY …              ││Weekly ◔ · Max ◔              ││
││Total open risk ‹pct› / ‹cap›        ││Correlated cluster ‹pct›/‹cap› ││Leverage ‹x› / ‹cap›          ││
│└─────────────────────────────────────┘└───────────────────────────────┘└─────────────────────────────┘│
│┌ Verdict ledger — ALL approved AND rejected (virtualized, server-paginated) ───────────────────────────┐│
││ Time(UTC)  Pair    Side  Verdict     Primary code          Lots  SL  TP  Policy  [⟶ inspect]        ││
││ ‹ts›       EUR/USD BUY   ✕ REJECTED  SPREAD_TOO_WIDE       —     ‹›  ‹›  v‹›                        ││
││ ‹ts›       USD/JPY SELL  ✓ APPROVED  —                     ‹›    ‹›  ‹›  v‹›                        ││
││ Filters: verdict · pair · code · gate · time range   (empty: "No risk decisions recorded yet")      ││
│└──────────────────────────────────────────────────────────────────────────────────────────────────────┘│
│┌ Rejection reasons (counts by code, selected range) ┐┌ Risk Policy (locked 🔒 — edit not possible in UI)┐│
│└────────────────────────────────────────────────────┘└──────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
**Component tree**: `RiskPage` → `ExposureByPair` · `CurrencyExposure` · `DrawdownGauges` · `VerdictLedger`(`VerdictRow`, `VerdictFilters`) · `RejectionHistogram` (ECharts) · `PolicyViewer`(read-only definition list with ✓ `approved_by_human`, `effective_from_utc`).

| Element | Source | Type | Status |
|---|---|---|---|
| Exposure, currency, correlation, leverage | `GET /api/v1/risk/status` + `portfolio.snapshot.updated` | `RiskStatus` | NYI(P6←P3) — **GAP-13** |
| Ledger | `GET /api/v1/risk/verdicts?cursor&limit&verdict&symbol&code&from&to` + `risk.verdict.issued` (prepend) | `Page<RiskDecisionSummary>` | NYI(P6←P3) — **GAP-19** |
| Rule-by-rule math | `GET /api/v1/signals/{correlation_id}` → `risk_decision.rule_checks` | `RuleCheck[]` | NYI(P6←P3) — **GAP-14** |
| Histogram | not defined (client aggregation over pages is wrong for large ranges) | `CodeCount[]` | **GAP-13** |
| Policy | `GET /api/v1/risk/policy` | `RiskPolicyView` | NYI(P6←P3) |

- **Rejected Proposal Inspector** (opened via `?inspect=`): primary failing gate first ("Gate 3 · SPREAD_TOO_WIDE: observed ‹› p > cap ‹› p"), then the full Gate 0–9 table (✓/✕/— not reached + observed + limit + server-rendered math string), originating AI evidence (technical/ML/fundamental snapshot ids), and a link `/system?tab=audit&correlation_id=…`.
- **RBAC**: read-only for both. The policy viewer never renders editable inputs (an accidental input element is caught by a test, §10).

### 4.5 `/positions` — Active Positions & Order/Trade History
```
┌ Positions & History ─────────── [Open positions (‹n›)] [Order lifecycle] [Closed trades] ───────────┐
│ OPEN                                                                                                 │
│ Pair    Side  Lots  Entry  Current  SL ──●────────── TP   Unreal. P&L  Opened   Mode     Actions      │
│ EUR/USD BUY   ‹›    ‹›     ‹›       ‹›  [SL|····●···|TP] ‹›           ‹ts›     demo_mt5 [Close…][↗]   │
│ (empty: "No open demo positions")                                                                    │
│ ORDER LIFECYCLE  status filter: [all 10 states ▾]                                                    │
│ Client ID  Pair  Side  Lots  Status                 Retcode  Updated   [↗]                           │
│ ‹›         ‹›    ‹›    ‹›    ⟳ UNKNOWN_RECONCILING  —        ‹ts›                                    │
│ CLOSED TRADES  range ▾  pair ▾   [Export CSV (DEMO_DATA watermark)]                                  │
│ Pair Side Lots Entry Exit Gross P&L Commission Swap Net P&L Slippage(p) Close reason Opened Closed   │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
**Component tree**: `PositionsPage` → `Tabs` → `OpenPositionsTable`(`SlTpTrack`, `ManualCloseButton`) · `OrderLifecycleTable`(`OrderStatusBadge`) · `ClosedTradesTable`(`ExportButton`).

**OrderStatusBadge — exactly 10 states (§4.2)**:
| Status | Icon + label | Tone | Terminal |
|---|---|---|---|
| `RISK_APPROVED` | ✓ Risk approved | info | no |
| `SUBMITTING` | ↻ Submitting | info | no |
| `ACCEPTED_PENDING` | ◷ Accepted (pending) | info | no |
| `PARTIALLY_FILLED` | ◑ Partially filled | warning | no |
| `FILLED` | ● Filled | positive | yes |
| `GATEWAY_REJECTED` | ⛔ Gateway rejected | negative | yes |
| `BROKER_REJECTED` | ✕ Broker rejected | negative | yes |
| `CANCELLED` | ⊘ Cancelled | neutral | yes |
| `EXPIRED` | ⌛ Expired | neutral | yes |
| `UNKNOWN_RECONCILING` | ⟳ Reconciling — outcome unknown | warning, pinned to top | no |

Unknown status string → `? Unrecognised status ‹raw›` plus a console error and a telemetry event. Never mapped to a known state.

| Element | Source | Type | Status |
|---|---|---|---|
| Open positions | `GET /api/v1/trades/open` + `execution.fill.recorded`, `portfolio.snapshot.updated` | `Position[]` | NYI(P6←P3/P4) |
| Current price on SL/TP track | WS market tick for symbol (BUY → Bid, SELL → Ask, per Bid/Ask law) | `PriceTick` | NYI(P6←P2) |
| Orders | `GET /api/v1/trades/orders?status&cursor` + `execution.order.updated` | `Page<Order>` | NYI(P6←P3/P4) — **GAP-33** |
| Closed trades | `GET /api/v1/trades/history?cursor&from&to&symbol` | `Page<ClosedTrade>` | NYI(P6←P3/P4) — **GAP-19** |
| Manual close | `POST /api/v1/trades/open/{position_id}/close` | `ManualCloseRequest/Response` | NYI(P6←P4) — **GAP-20** |
| Export | client-side CSV from fetched pages (or server endpoint) | — | **GAP-19** |

- **SlTpTrack**: horizontal track from SL to TP with entry tick and current-price marker. Text labels for SL, entry, current and TP are always present. Position of the marker uses `toChartNumber()`.
- **Export**: first line `# DEMO_DATA — NOT REAL MONEY — exported ‹utc› by ‹user› — execution_mode=‹mode›` (with `\r` and `\n` stripped from `user` and `mode`), plus a `data_class=DEMO_DATA` column on every row. Filename `aifx_DEMO_DATA_trades_‹from›_‹to›.csv`. Money columns are exported as the original strings. CSV formula injection guard: any cell whose `lstrip()` value begins with `=`, `+`, `-`, `@`, `\t`, or `\r` is prefixed with `'` (except validated negative numeric money strings matching `^-\d+(\.\d+)?$`).
- **RBAC**: Close… visible to operator only when the position is `OPEN`, WS is connected, and kill switch ∈ {`ARMED`, `HALT_NEW_ENTRIES`} (pending **GAP-20**). Export is allowed for both roles.

### 4.6 `/analytics` — Performance & Backtest Comparison
```
┌ Performance ─────────────── range ▾ · pair ▾ · mode ▾ ─────────────────────────────────────────────┐
│ ┌ STRICT EMPTY STATE (0 closed demo trades) ───────────────────────────────────────────────────────┐ │
│ │ "No closed demo trades yet. Performance metrics appear after the first closed trade.             │ │
│ │  Nothing on this page is estimated or simulated."                                                │ │
│ └──────────────────────────────────────────────────────────────────────────────────────────────────┘ │
│ (when n ≥ 1)                                                                                          │
│┌Trading profitability (post-cost)──────────┐┌ML prediction quality (separate — not profit)──────────┐│
││Trades ‹n› · Net P&L ‹› · Win rate ‹›       ││Model v‹› · OOS accuracy ‹› · Live hit-rate ‹› (n=‹›)   ││
││Profit factor ‹› · Expectancy ‹›R           ││ "Prediction accuracy ≠ trading profitability"          ││
││⚠ Low sample (n < 30): metrics unreliable  ││                                                        ││
│└───────────────────────────────────────────┘└────────────────────────────────────────────────────────┘│
│┌Equity curve (demo) vs backtest overlay (ECharts) ──────────────────────────────────────────────────┐│
│┌Underwater drawdown curve ──────────────────────────────────────────────────────────────────────────┐│
│┌Backtest runs table (id, strategy, period, cost model, n trades, net, max DD) ─────────────────────┐│
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
**Component tree**: `AnalyticsPage` → `AnalyticsEmptyState` | (`ProfitabilityCard`, `MlQualityCard`, `EquityCurveChart`, `UnderwaterChart`, `BacktestRunsTable`, `ChartDataTable`).

| Element | Source | Type | Status |
|---|---|---|---|
| Metrics | `GET /api/v1/analytics/performance?from&to&symbol` | `PerformanceSummary` | NYI(P6←P3/P4) — **GAP-21** |
| Equity / underwater | `GET /api/v1/analytics/equity-curve?from&to` | `EquityPoint[]` | NYI(P6←P3) |
| Backtests | `GET /api/v1/analytics/backtests` | `BacktestRun[]` | NYI(P6←P3) — **GAP-21** (no backtest table in §5) |
| ML quality | not defined | `MlQualitySummary` | **GAP-21** |

- All metrics are **computed server-side**. The UI performs no performance arithmetic. A low-sample warning shows when `n_trades < 30`. A backtest overlay always carries a legend tag `BACKTEST (simulated)` with a hatched/dashed line style, so it is never confused with demo results. Every chart has an accessible data-table toggle.
- **RBAC**: read-only for both.

### 4.7 `/system` — Health, Logs & Audit Trail
```
┌ System ───────── [Health] [Alerts] [Audit trail] [Kill switch history] ─────────────────────────────┐
│┌ LIVE TRADING LOCK ──────────────────────────────┐┌ MT5 demo verification ─────────────────────────┐│
││ 🔒 LIVE_TRADING_ENABLED = false                 ││ trade_mode DEMO ✓ · server allowlisted ✓      ││
││ Live trading is architecturally excluded.       ││ login allowlisted ✓ (‹masked›) · margin_mode ‹›││
││ No UI control can change this.                  ││ terminal connected ✓ · symbols match ✓        ││
│└─────────────────────────────────────────────────┘│ Last reconciliation ‹ts› ‹status›              ││
│┌ Components (5s heartbeats) ───────────────────────┴───────────────────────────────────────────────┐│
││ Component        State        Last beat   Detail                                                   ││
││ PostgreSQL       ● HEALTHY    ‹s› ago     alembic rev ‹›                                           ││
││ EventBus / MDC / RiskEngine / OrderManager / MT5Gateway / NTP (skew ‹ms›, limit 2000ms)            ││
│└───────────────────────────────────────────────────────────────────────────────────────────────────┘│
│ ALERTS: severity ▾ · unacked only ☐ · [Ack] (operator)                                               │
│ AUDIT: search · event_type ▾ · entity ▾ · correlation_id · range   Chain: ✓ VERIFIED to seq ‹n› ‹ts›  │
│ seq  time(UTC)  zone  actor  event_type  entity  correlation  record_hash(8)… [expand JSON]          │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```
**Component tree**: `SystemPage` → `Tabs` → `HealthTab`(`LiveLockCard`, `DemoVerificationCard`, `ComponentTable`) · `AlertsTab`(`AlertList`, `AckButton`) · `AuditTab`(`AuditFilters`, `AuditTable` virtualized, `ChainBadge`, `JsonViewer` read-only/escaped) · `KillSwitchHistoryTab`.

| Element | Source | Type | Status |
|---|---|---|---|
| Live lock, demo verification, components, NTP, reconciliation | `GET /api/v1/system/health` + `system.health.heartbeat` | `SystemHealth` | NYI(P6←P1/P4) — **GAP-09/26** |
| Alerts | `GET /api/v1/alerts`, `POST /api/v1/alerts/{id}/ack` + WS dashboard | `Alert` | NYI(P6←P1) — **GAP-17** |
| Audit | `GET /api/v1/audit/events?cursor&q&event_type&entity_type&correlation_id&from&to` | `Page<AuditEvent>` | NYI(P6←P1) — **GAP-18** |
| Chain badge | not defined | `AuditChainStatus` | **GAP-18** |
| Kill switch history | not defined (`kill_switch_events` exists in §5) | `KillSwitchEvent[]` | **GAP-05** |

- `LiveLockCard`: if the API ever returns `live_trading_enabled !== false`, the whole app shows a blocking crimson screen "SAFETY INVARIANT VIOLATED — live trading flag not false". The kill switch remains usable and a client telemetry event is sent.
- Audit JSON payloads are rendered as escaped text in a `<pre>` (never `dangerouslySetInnerHTML`). Payloads are server-redacted; the UI does no secret filtering of its own.
- **RBAC**: Ack is operator-only. Everything else is read-only for both.

### 4.8 Global Inspector Drawer (`?inspect=<correlation_id>`)
Vertical timeline for one `correlation_id`: Candle/news trigger → technical/fundamental/ML snapshots → proposal → evaluation (`PASS|FAIL`, fail_codes) → risk decision (rule-by-rule table) → order (status transitions) → fills → position → audit events (link). Source: `GET /api/v1/signals/{correlation_id}` (`SignalTrace`) + `GET /api/v1/audit/events?correlation_id=`. NYI(P6←P1–P5), **GAP-14**. If a HITL proposal is pending for this correlation, the drawer hosts the Approve/Reject panel (§6.4). The drawer and API responses **never** expose `approval_token_id`, `approval_token_hash`, or any prefix thereof; tracing uses `decision_id` and `correlation_id` exclusively.
---

## 5. Data Layer

### 5.1 Principles
1. **Server state lives in TanStack Query. Ephemeral or high-frequency client state lives in Zustand.** Kill switch, portfolio, positions, orders, alerts and approvals live only in the Query cache. WS events patch them via `queryClient.setQueryData` or `invalidateQueries`, so there is one source of truth per entity.
2. Types are generated from FastAPI OpenAPI (`openapi-typescript`). The sketches in §5.2 are design intent only; the generated types win, and any mismatch becomes a contract bug.
3. Every response and WS payload is runtime-validated at the boundary with `zod` schemas generated or derived from OpenAPI. Invalid payloads are rejected, shown as an error state and logged. They are never partially rendered (this mirrors the backend's "reject invalid data" rule).

### 5.2 TypeScript interface sketches
```ts
/** Decimal value serialized as a string, e.g. "1.08452". NEVER parse to float for arithmetic. */
type DecimalString = string;
/** ISO-8601 UTC with ms and 'Z', e.g. "2026-12-23T12:15:01.245Z". */
type UtcIso = string;
/** Canonical symbol, ^[A-Z]{6}$ (e.g. "EURUSD"). */
type CanonicalSymbol = string;
type Uuid = string;

type ExecutionMode = 'paper_sim' | 'demo_mt5';
type KillSwitchState = 'ARMED' | 'HALT_NEW_ENTRIES' | 'EMERGENCY_FLATTEN' | 'LOCKED_OUT';
type OrderStatus =
  | 'RISK_APPROVED' | 'SUBMITTING' | 'ACCEPTED_PENDING' | 'PARTIALLY_FILLED' | 'FILLED'
  | 'GATEWAY_REJECTED' | 'BROKER_REJECTED' | 'CANCELLED' | 'EXPIRED' | 'UNKNOWN_RECONCILING';
type Role = 'viewer' | 'operator';
type HealthLevel = 'HEALTHY' | 'DEGRADED' | 'DOWN' | 'UNKNOWN';
type Timeframe = 'M1' | 'M5' | 'M15' | 'H1' | 'H4' | 'D1';
type Side = 'BUY' | 'SELL';

interface SessionInfo { user_id: string; username: string; role: Role; session_expires_at_utc: UtcIso; reauth_valid_until_utc: UtcIso | null; } // GAP-01/03
interface Instrument { symbol: CanonicalSymbol; display_symbol: string; base_ccy: string; quote_ccy: string;
  pip_size: DecimalString; price_digits: number /* GAP-24 */; min_lot: DecimalString; max_lot: DecimalString;
  lot_step: DecimalString; max_spread_pips: DecimalString; is_active: boolean; }
interface PriceTick { symbol: CanonicalSymbol; bid: DecimalString; ask: DecimalString; spread_pips: DecimalString;
  ts_utc: UtcIso; is_stale: boolean /* GAP-11 */; stale_threshold_ms: number /* GAP-11 */; }
interface Candle { symbol: CanonicalSymbol; timeframe: Timeframe; open_time_utc: UtcIso; open: DecimalString;
  high: DecimalString; low: DecimalString; close: DecimalString; tick_volume: number; is_complete: boolean;
  is_session_gap: boolean; spread_quality: string; }
interface SrZone { zone_low: DecimalString; zone_high: DecimalString; touches: number; strength: string; timeframe: Timeframe; }
interface TechnicalAnalysisView { symbol: CanonicalSymbol; timeframe: Timeframe; status: 'ok' | 'insufficient_data';
  bars_available: number; bars_required: number; analyzer_version: string; candle_open_time_utc: UtcIso;
  trend: string | null; trend_strength: string | null; volatility_class: string | null /* 'unavailable' allowed */;
  market_condition: string | null; checklist: { key: string; passed: boolean | null; label: string }[];
  overlays: { name: string; points: { t: UtcIso; v: DecimalString }[] }[] /* GAP-22 */; sr_zones: SrZone[] | null; correlation_id: Uuid; }
interface CalendarEvent { event_id: string; currency: string; category: string; impact: string; title: string /* GAP-10 */;
  scheduled_time_utc: UtcIso; blackout_start_utc: UtcIso | null; blackout_end_utc: UtcIso | null;
  actual: string | null; forecast: string | null; previous: string | null; }
interface SessionState { active_sessions: ('SYDNEY'|'TOKYO'|'LONDON'|'NEW_YORK')[]; stale_regime: 'ACTIVE_5S' | 'OFFPEAK_15S';
  active_blackout: { kind: 'NEWS'|'ROLLOVER'|'SESSION'|'FRIDAY_CUTOFF'; label: string; ends_at_utc: UtcIso } | null;
  next_blackout: { kind: string; label: string; starts_at_utc: UtcIso } | null; } // GAP-10
interface RuleCheck { gate: number; rule: string; passed: boolean | null /* null = not reached */; observed: string | null;
  limit: string | null; code: string | null; math: string | null; } // GAP-14
interface RiskDecisionSummary { decision_id: Uuid; proposal_id: Uuid; correlation_id: Uuid; symbol: CanonicalSymbol; side: Side;
  verdict: 'APPROVED' | 'REJECTED'; primary_code: string | null; rejection_codes: string[];
  approved_lot_size: DecimalString | null; approved_sl: DecimalString | null; approved_tp: DecimalString | null;
  policy_version_id: string; decided_at_utc: UtcIso; }
interface RiskPolicyView { policy_version_id: string; approved_by_human: string; effective_from_utc: UtcIso;
  limits: { key: string; value: DecimalString | number | string; unit: string; label: string }[]; daily_dd_limit_pct: DecimalString;
  weekly_dd_limit_pct: DecimalString; max_dd_limit_pct: DecimalString; max_open_positions: number; }
interface RiskStatus { as_of_utc: UtcIso; pair_exposure: { symbol: CanonicalSymbol; risk_pct: DecimalString; cap_pct: DecimalString }[];
  currency_exposure: { ccy: string; net_pct: DecimalString; cap_pct: DecimalString }[];
  correlated_cluster_pct: DecimalString; total_open_risk_pct: DecimalString; effective_leverage: DecimalString; } // GAP-13
interface PortfolioSnapshot { execution_mode: ExecutionMode; account_ccy: string /* GAP-12 */; balance: DecimalString; equity: DecimalString;
  margin_used: DecimalString; free_margin: DecimalString; margin_level_pct: DecimalString | null; floating_pnl: DecimalString /* GAP-12 */;
  daily_pnl: DecimalString /* GAP-12 */; daily_start_equity: DecimalString; peak_equity: DecimalString; daily_dd_pct: DecimalString;
  weekly_dd_pct: DecimalString; max_dd_pct: DecimalString; open_positions_count: number; captured_at_utc: UtcIso; }
interface Position { position_id: Uuid; correlation_id: Uuid; execution_mode: ExecutionMode; symbol: CanonicalSymbol; side: Side;
  open_lot: DecimalString; remaining_lot: DecimalString; entry_price: DecimalString; current_sl: DecimalString; current_tp: DecimalString;
  unrealized_pnl: DecimalString; status: 'OPEN' | 'CLOSED' | 'RECONCILING'; opened_at_utc: UtcIso; }
interface Order { order_id: Uuid; client_order_id: string; correlation_id: Uuid; execution_mode: ExecutionMode; symbol: CanonicalSymbol;
  side: Side; volume_lots: DecimalString; status: OrderStatus; broker_retcode: number | null; updated_at_utc: UtcIso;
  status_history: { status: OrderStatus; at_utc: UtcIso }[] /* GAP-33 */; }
interface ClosedTrade { position_id: Uuid; correlation_id: Uuid; symbol: CanonicalSymbol; side: Side; lots: DecimalString;
  entry_price: DecimalString; exit_price: DecimalString; gross_pnl: DecimalString; commission: DecimalString; swap: DecimalString;
  net_pnl: DecimalString; slippage_pips: DecimalString | null; close_reason: string; opened_at_utc: UtcIso; closed_at_utc: UtcIso; }
interface KillSwitchStatus { state: KillSwitchState; updated_at_utc: UtcIso; updated_by: string; trigger_source: string | null;
  trigger_reason: string | null; sentinel_present: boolean /* GAP-05 */; flatten_progress: { open_remaining: number; attempts: number } | null; }
interface RearmPreflight { evaluated_at_utc: UtcIso; all_passed: boolean;
  checks: { id: 'MT5_DEMO_VERIFIED'|'FEEDS_FRESH'|'DB_AUDIT_HEALTHY'|'RISK_WITHIN_LIMITS'|'ZERO_UNRECONCILED'|'OS_SENTINEL_CLEARED'|'NTP_SKEW_OK';
    passed: boolean; detail: string; not_applicable?: boolean }[]; } // GAP-06
interface ComponentHealth { id: string; label: string; level: HealthLevel; last_heartbeat_utc: UtcIso | null; detail: string | null; }
interface SystemHealth { execution_mode: ExecutionMode; demo_verified: boolean; live_trading_enabled: false; runtime_llm_enabled: boolean;
  leds: { mt5: HealthLevel; feed: HealthLevel; db: HealthLevel; risk: HealthLevel }; components: ComponentHealth[];
  ntp_skew_ms: number | null; demo_verification: { check: string; passed: boolean }[] | null;
  account_login_masked: string | null; margin_mode: string | null;
  reconciliation: { last_run_utc: UtcIso | null; status: 'OK' | 'MISMATCH' | 'RUNNING' | 'NEVER' }; } // GAP-09/26
interface HitlApproval { proposal_id: Uuid; correlation_id: Uuid; symbol: CanonicalSymbol; side: Side; entry_price_ref: DecimalString;
  proposed_sl: DecimalString; proposed_tp: DecimalString; evaluation_verdict: 'PASS'; indicative_risk: RuleCheck[] | null;
  created_at_utc: UtcIso; expires_at_utc: UtcIso /* created + 60s */; } // GAP-16
interface HitlDecisionRequest { decision: 'APPROVE' | 'REJECT'; reason: string; }
interface HitlDecisionResponse { proposal_id: Uuid; outcome: 'RISK_APPROVED_ORDER_CREATED' | 'RISK_REJECTED' | 'PROPOSAL_EXPIRED' | 'REJECTED_BY_OPERATOR' | 'KILL_SWITCH_ACTIVE';
  order_id: Uuid | null; rejection_codes: string[]; } // never contains a token
interface Alert { id: Uuid; severity: 'INFO'|'WARNING'|'CRITICAL'; code: string; message: string; correlation_id: Uuid | null;
  created_at_utc: UtcIso; acked_at_utc: UtcIso | null; acked_by: string | null; }
interface AuditEvent { seq_id: number; event_id: Uuid; occurred_at_utc: UtcIso; actor_zone: string; actor_id: string; event_type: string;
  entity_type: string; entity_id: string; correlation_id: Uuid | null; payload: unknown; record_hash: string; }
interface AuditChainStatus { verified_through_seq: number; verified_at_utc: UtcIso; status: 'VERIFIED'|'BROKEN'|'UNKNOWN'; } // GAP-18
interface Page<T> { items: T[]; next_cursor: string | null; as_of_seq?: number; }
interface ApiError { code: string; message: string; request_id: string; details?: unknown; } // GAP-27
interface WsEnvelope<T> { channel: 'market' | 'dashboard'; type: string /* topic name from §3.3 or 'hello'|'heartbeat'|'resync_required' */;
  seq: number | null /* dashboard: strictly +1; market: null */; sent_at_utc: UtcIso; payload: T; } // GAP-02
```

### 5.3 TanStack Query keys & policies
Global defaults: `retry: 2` (exponential, max 4s) for GET; **mutations never auto-retry**; `refetchOnWindowFocus: true` for safety keys only; `gcTime: 5 min`.

| Key | Endpoint | staleTime | Refetch policy | WS patch |
|---|---|---|---|---|
| `['session','me']` | `GET /auth/me` (GAP-01) | 60s | on focus | — |
| `['safety','killSwitch']` | `GET /safety/kill-switch` | 0 | on mount/focus; **poll 2s while degraded or during a pending mutation**; poll 10s otherwise as a belt-and-braces check | `system.killswitch.changed` → setQueryData |
| `['safety','preflight']` | `GET /safety/kill-switch/preflight` (GAP-06) | 0 | poll 3s while re-arm Gate 1 open | — |
| `['safety','approvals']` | `GET /safety/approvals` | 0 | poll 5s if degraded | approval events → setQueryData (GAP-16) |
| `['system','health']` | `GET /system/health` | 5s | poll 5s if degraded, else 30s | `system.health.heartbeat` → merge |
| `['market','pairs']` | `GET /market/pairs` | 1h | on mount | — |
| `['market','prices']` | `GET /market/prices` | 0 | only on (re)connect / resync | ticks go to Zustand, not cache |
| `['market','candles',symbol,tf,limit]` | `GET /market/candles` | until next bar close | on resync | `market.candle.closed` → append |
| `['market','analysis',symbol,tf]` | `GET /market/analysis/{symbol}` | 60s | on resync | `analysis.technical.completed` → invalidate |
| `['calendar','events',from,to]` | `GET /calendar/events` | 5m | 5m | `calendar.blackout.updated` → invalidate |
| `['signals',filters]` / `['signals',corrId]` | `GET /signals[...]` | 15s / 30s | on resync | invalidate on `risk.verdict.issued` with matching corr |
| `['risk','status']` | `GET /risk/status` | 5s | on resync | `portfolio.snapshot.updated` → invalidate (throttled 2s) |
| `['risk','verdicts',filters]` (infinite) | `GET /risk/verdicts` | 30s | on resync | `risk.verdict.issued` → prepend to page 0 |
| `['risk','policy']` | `GET /risk/policy` | 10m | on mount | — |
| `['portfolio']` | `GET /portfolio` | 5s | poll 5s if degraded | `portfolio.snapshot.updated` → setQueryData (only if `captured_at_utc` newer) |
| `['trades','open']` | `GET /trades/open` | 5s | poll 5s if degraded | fill/snapshot events → invalidate |
| `['trades','orders',filters]` (infinite) | `GET /trades/orders` | 10s | on resync | `execution.order.updated` → upsert by `order_id` |
| `['trades','history',filters]` (infinite) | `GET /trades/history` | 60s | manual | `execution.fill.recorded` (close) → invalidate |
| `['analytics',kind,range]` | `GET /analytics/{performance,equity-curve,backtests}` | 5m | manual | — |
| `['telemetry','llm',kind]` | `GET /telemetry/llm/{summary,budget-status}` | 60s | 60s | — |
| `['alerts',filters]` | `GET /alerts` | 15s | poll 5s if degraded | alert events → prepend (GAP-17) |
| `['audit','events',filters]` (infinite) | `GET /audit/events` | 60s | manual | — |

Out-of-order guard: WS patches are applied only if the entity timestamp (`updated_at_utc` / `captured_at_utc`) is ≥ the cached one.

### 5.4 Zustand slices (no server-authoritative entities)
| Slice | State | Notes |
|---|---|---|
| `connectionSlice` | per channel: `status: 'connecting'\|'open'\|'reconnecting'\|'closed'`, `lastSeq`, `lastMessageAtMs`, `disconnectedSinceMs`, `degraded: boolean` | `degraded = dashboard not open for >15s` |
| `tickSlice` | `Record<CanonicalSymbol, PriceTick & { prevBid?: DecimalString }>` | Written only by the rAF flusher; components use per-symbol atomic selectors |
| `clockSlice` | `serverOffsetMs`, `offsetWarning` | Updated from `server_time_utc` header and heartbeats |
| `uiSlice` | nav collapsed, density, shortcutsEnabled, chart overlay toggles, last route params | Persisted to `sessionStorage` (non-sensitive only) |
| `toastSlice` | transient toasts queue | Kill switch and CRITICAL alerts also go to the aria-live region (§8) |

### 5.5 WebSocket ticket flow, resync & degraded mode
```mermaid
sequenceDiagram
    participant UI as React App
    participant API as FastAPI
    participant WS as WS Hub
    UI->>API: POST /api/v1/auth/ws-ticket (cookie auth, X-CSRF header, body {channel})
    API-->>UI: 200 {ticket, expires_at_utc (+30s)} single-use
    UI->>WS: Connect wss/ws ://127.0.0.1/ws/v1/dashboard, then first frame {type:"auth", ticket}
    Note over UI,WS: Ticket sent exclusively in first WS frame (3-5s server auth timeout); never in Sec-WebSocket-Protocol, JWT, or URL (GAP-34)
    WS-->>UI: hello {seq: N, server_time_utc}
    UI->>API: GET snapshots for all dashboard-bound keys
    API-->>UI: snapshots (as_of_seq <= N)
    WS-->>UI: events seq N+1, N+2 ... (buffered until snapshots land, then applied if seq > as_of_seq)
    Note over UI: Gap detected (seq != last+1) or resync_required -> invalidate dashboard keys, re-snapshot
    WS--xUI: Disconnect
    Note over UI: Backoff 0.5,1,2,4,8,15s (+-20% jitter, cap 15s); new ticket per attempt
    Note over UI: Disconnected >15s -> degraded mode
```
- **Ticket rules**: one ticket per connection attempt. Tickets are never cached, logged or reused, and never put into URLs, `localStorage` or `sessionStorage`. On ticket failure (401) → refresh session (`POST /auth/refresh`) once → else redirect to login. **The safety header persists on the login page.**
- **Resync**: on every (re)connect and on any sequence gap, invalidate `safety/*`, `portfolio`, `trades/*`, `risk/status`, `risk/verdicts`, `alerts`, `system/health`. The kill switch key is refetched first, before any other query.
- **Market channel**: latest-wins with no seq. Ticks older than the cached `ts_utc` for that symbol are dropped.
- **rAF coalescing**: the WS `onmessage` for `market` writes into a mutable `Map<symbol, PriceTick>` buffer. One `requestAnimationFrame` flush per frame commits the buffer to `tickSlice` in a single `setState`. If the tab is hidden, the flush runs every 1s via `setTimeout`. **The dashboard channel is never coalesced or dropped.** Kill switch messages are applied synchronously and bypass rAF.
- **Stale thresholds**: tick stale at >5s (ACTIVE regime: London/NY) or >15s (Asian/off-peak), evaluated every 1s against server-corrected time. A WS heartbeat missing for >10s marks the channel suspect. Dashboard disconnected for >15s → **degraded mode**: global amber banner, all live figures dimmed with `STALE` badges, HITL Approve and Manual Close disabled with reason "Disabled while live updates are lost", REST polling per §5.3. **The Kill Switch stays enabled over REST.**

### 5.6 Decimal handling (normative)
1. All prices, lots, money, pips and percentages arrive as `DecimalString`. **They are never `parseFloat`/`Number`-ed for arithmetic, comparison or formatting.**
2. Formatting is string-based: `formatPrice(str, digits)` pads or truncates without rounding through float. `formatMoney(str, ccy)` inserts grouping separators on the integer part.
3. When client arithmetic is unavoidable (tick direction, a P&L sign, an SL/TP-track ordering), use a single wrapper module (`lib/decimal.ts`) around an arbitrary-precision library (`decimal.js-light` or `big.js`; library choice is open decision D-5).
4. **The only allowed float conversion** is `toChartNumber(str)`, used solely for chart coordinates and bar/track geometry. It is never used for displayed text. An ESLint rule (`no-restricted-syntax`) bans `parseFloat`, `Number(` and unary `+` on identifiers typed `DecimalString`, outside `lib/decimal.ts`.
5. Derived financial values (daily P&L, exposure %, R-multiples, performance metrics) **must come from the server** (gaps logged).

---

## 6. Safety UX Flows

### 6.1 Kill switch state presentation (exactly 4 states, §7.3)
```mermaid
stateDiagram-v2
    [*] --> LOCKED_OUT: Startup fail-closed default
    LOCKED_OUT --> ARMED: Operator 2-gate re-arm (6.3)
    ARMED --> HALT_NEW_ENTRIES: Operator trip, flatten OFF / auto breakers
    ARMED --> EMERGENCY_FLATTEN: Operator trip, flatten ON / Max DD 8 pct if enabled
    ARMED --> LOCKED_OUT: Integrity breach (auto only)
    HALT_NEW_ENTRIES --> EMERGENCY_FLATTEN: Operator escalate (flatten) / auto escalation
    HALT_NEW_ENTRIES --> LOCKED_OUT: Critical integrity breach (auto only)
    HALT_NEW_ENTRIES --> ARMED: Operator explicit resume (2-gate, see GAP-08)
    EMERGENCY_FLATTEN --> LOCKED_OUT: Flatten complete or max retry
```
The UI never renders a transition that the diagram does not allow. Available actions per state:
| State | Operator actions in UI | Viewer |
|---|---|---|
| `ARMED` | Trip (→ HALT, or → FLATTEN if checkbox) | status only |
| `HALT_NEW_ENTRIES` | Escalate to flatten; Resume (2-gate) | status only |
| `EMERGENCY_FLATTEN` | none (progress view; CLI shown for reference) | status only |
| `LOCKED_OUT` | Re-arm (2-gate) | status only |
| unknown / fetch failed | Trip (always offered; server decides) | status only |

### 6.2 Kill switch trip (low friction)
```mermaid
flowchart TD
    A["Operator clicks header Kill Switch or Ctrl+Shift+K"] --> B["Radix AlertDialog opens; focus on Halt button"]
    B --> C["Shows: current state, open positions N, pending orders M (as-of ts, from cache)"]
    C --> D["Fixed notice: pending entry orders WILL be cancelled"]
    D --> E["Checkbox: Also flatten all open demo positions (default OFF)"]
    E --> F["Reason: preset select, default Operator manual halt + optional note"]
    F --> G{"Confirm clicked"}
    G -->|"flatten OFF"| H["POST /safety/kill-switch/trip target=HALT_NEW_ENTRIES"]
    G -->|"flatten ON"| H2["POST /safety/kill-switch/trip target=EMERGENCY_FLATTEN"]
    H --> I{"200 + state confirmed by WS or GET within 3s?"}
    H2 --> I
    I -->|"yes"| J["Dialog closes; header + crimson banner; aria-live assertive announcement"]
    I -->|"no / network error / 5xx / timeout"| K["FAILURE MODAL: KILL SWITCH NOT CONFIRMED"]
    K --> L["Retry button + CLI fallback: python scripts/kill_switch.py (exact args GAP-07) + OS sentinel instructions"]
    L --> M["Keep polling GET kill-switch every 2s; auto-dismiss failure only when server shows non-ARMED"]
```
- No optimistic UI: the header shows `⏳ TRIP PENDING…` until the server confirms. It never shows HALTED before confirmation.
- Idempotency: the request carries an `Idempotency-Key` (UUIDv4, generated per dialog open). Double clicks are suppressed. A 409 "already in target state" counts as success.
- Enter may confirm (this is a risk-reducing action). `Esc` / Cancel closes without action.
- The failure modal is `role="alertdialog"` and cannot be dismissed while state remains unconfirmed, except via an explicit "I have used the CLI fallback" button. It shows a copyable command block. The CLI text is static documentation; the UI never executes anything.
- Session expired during trip → the server returns 401. The UI does an inline silent refresh and retries once **with the same Idempotency-Key**. If that fails, it shows the failure modal including the CLI fallback (GAP-35: should trip be allowed with refresh-only auth?).

### 6.3 Two-gate re-arm (high friction) — `LOCKED_OUT → ARMED` and (per GAP-08) `HALT_NEW_ENTRIES → ARMED`
```mermaid
flowchart TD
    S["Operator clicks Re-arm (operator only, WS connected required)"] --> G1["GATE 1: Pre-flight (server-evaluated, polled 3s)"]
    G1 --> C1["MT5 Demo Verified (N/A in paper_sim)"]
    G1 --> C2["Feeds fresh (all active symbols)"]
    G1 --> C3["PostgreSQL + audit chain healthy"]
    G1 --> C4["Risk Engine within limits (DD below breakers)"]
    G1 --> C5["Zero UNKNOWN_RECONCILING orders / RECONCILING positions"]
    G1 --> C6["OS sentinel C:\\ProgramData\\ai_forex\\KILL_SWITCH.LOCK cleared"]
    G1 --> C7["NTP skew at most 2s"]
    C1 & C2 & C3 & C4 & C5 & C6 & C7 --> P{"all_passed and evaluated_at under 10s old?"}
    P -->|"no"| X["Continue disabled; failing checks listed with remediation text"]
    P -->|"yes"| G2["GATE 2: Attestation"]
    G2 --> N["Resolution note (required, at least 20 chars)"]
    N --> T["Type exactly: RE-ARM DEMO TRADING (case-sensitive)"]
    T --> R["Fresh re-auth: password re-entry, POST step-up endpoint (GAP-03), single-use and valid at most 120s"]
    R --> B["Explicit mouse/keyboard activation of Re-arm button (not default-focused; Enter in fields does NOT submit)"]
    B --> API["POST /safety/kill-switch/rearm + Idempotency-Key {note, phrase, preflight_evaluated_at} (server validates step-up & re-runs pre-flight atomically)"]
    API -->|"200 + WS confirms ARMED"| OK["Close; polite announcement; audit link"]
    API -->|"4xx preflight failed / reauth expired / phrase mismatch"| BACK["Return to failing gate with server message; phrase field cleared"]
```
- Gate 2 is unreachable until Gate 1 passes. If any Gate 1 check flips to failed while the operator is in Gate 2, the wizard returns to Gate 1 automatically and announces why.
- The Re-arm button stays disabled until note, phrase and re-auth are all valid. It has no keyboard shortcut and is never the default action. The form uses `onSubmit` prevention, so Enter/Space in text fields cannot submit. Step-up re-auth is **single-use** (invalidated immediately upon successful re-arm or 120s expiry, whichever comes first) and enforced strictly server-side.
- The OS sentinel check text explains that the sentinel must be removed by an administrator on the host. **The UI cannot and must not remove it.**
- The re-auth password is sent once to the step-up endpoint, cleared immediately on form submission (and on unmount), and never stored in state or captured in error telemetry.

### 6.4 HITL approval (DEMO SEMI-AUTO)
```mermaid
sequenceDiagram
    participant Op as Operator
    participant UI as Dashboard
    participant API as FastAPI
    participant RE as Risk Engine
    API-->>UI: approval event / GET /safety/approvals (expires_at = created + 60s)
    UI->>Op: Card with countdown (server-corrected), proposal, indicative rule checks
    Op->>UI: Approve (or Reject + reason)
    UI->>API: POST /safety/approvals/{proposal_id}/decision {decision, reason} + Idempotency-Key
    API->>RE: Re-run full Gates 0-9 with live data
    RE-->>API: APPROVED -> mints fresh 5s Ed25519 token internally / REJECTED
    API-->>UI: {outcome, order_id | rejection_codes} (NO token)
    UI->>Op: Outcome; order tracked via execution.order.updated
```
- Approve is disabled when: role = viewer, degraded mode, kill switch ≠ `ARMED`, fewer than 3s remaining (to avoid an expiry race; the server is authoritative), or a request is already in flight.
- The copy explicitly states: "Approval asks the Risk Engine to re-evaluate with live data. It may still reject."
- When the countdown reaches 0, the card greys out with `⌛ Expired` and the buttons are removed. No auto-approve exists anywhere.

### 6.5 Risk-reducing manual close (only)
- Single action: **Close entire position** (partial close is open in GAP-20). There is no volume input, no SL/TP edit and no reverse/hedge option.
- Confirm dialog shows symbol, side, remaining lots, entry, latest price with age, and the server's unrealized P&L with as-of. Copy reads "Close at market (demo). Slippage may apply." Buttons are [Cancel] (default focus) and [Close position].
- `POST /api/v1/trades/open/{position_id}/close` with `Idempotency-Key`. The UI then tracks the resulting order through the 10-state badge. `UNKNOWN_RECONCILING` shows "Outcome unknown — reconciling with broker. Do not retry." and the retry button is hidden.
---

## 7. Design System

### 7.1 Colour tokens (dark-first; contrast ratios are against `--bg` `#0B0F14` unless noted; Supervisor/Tester to re-verify with a contrast tool)
| Token | Hex | Use | Approx. contrast |
|---|---|---|---|
| `--bg` | `#0B0F14` | app background | — |
| `--surface-1` | `#121821` | cards, tables | — |
| `--surface-2` | `#1A2230` | hover, header | — |
| `--border` | `#2A3444` | dividers (non-text, ≥3:1 not required for decorative) | — |
| `--text-primary` | `#E6EDF3` | primary text | ≈15:1 |
| `--text-secondary` | `#9AA7B4` | labels | ≈7.8:1 |
| `--text-muted` | `#7D8A99` | stale/dimmed values (replaces opacity; keeps AA) | ≈5.3:1 |
| `--positive` | `#3FB950` | profit, healthy, filled | ≈7.4:1 |
| `--negative` | `#F85149` | loss, rejected, down | ≈5.8:1 |
| `--warning` | `#D29922` | stale, degraded, 70% DD | ≈7.4:1 |
| `--info` | `#58A6FF` | info, paper sim pill, links | ≈7.6:1 |
| `--focus-ring` | `#58A6FF` | 2px outline + 2px offset | ≥3:1 vs adjacent |
| `--demo-badge-bg` / `--demo-badge-fg` | `#F2C94C` / `#1A1300` | DEMO MODE ONLY badge | ≈12:1 (fg on bg) |
| `--kill-bg` / `--kill-fg` | `#B62324` / `#FFFFFF` | kill switch button, halted banner | ≈6.4:1 |
| `--kill-bg-hover` | `#D1242F` | hover (white text ≈5.2:1) | — |
| `--chart-backtest` | `#A371F7` (dashed) | backtest overlay | ≈5.6:1 |

There is no light theme in Phase 6 (open decision D-6). Red/green deficiency: P&L also always carries a sign (`+`/`−`) and ▲/▼. Charts use shape and dash patterns in addition to hue.

### 7.2 Typography & spacing
- UI text: `Inter` (system-ui fallback); 12/13/14 (base)/16/20/24 px; weights 400/500/600.
- **Numbers**: `JetBrains Mono` with `font-variant-numeric: tabular-nums slashed-zero` for prices, lots, money, percentages, timestamps, ids and hashes. Numeric columns are right-aligned.
- Timestamps display as `YYYY-MM-DD HH:MM:SS.mmm UTC` (tooltip shows age). Countdowns use `mm:ss`.
- 4px spacing grid. Radius 4px for controls, 6px for cards. Density toggle: comfortable (row 36px) or compact (row 28px). Minimum target size 24×24px (WCAG 2.2 2.5.8); safety controls are ≥44×32px.
- Fonts are self-hosted (no third-party font CDN; see CSP §9).

### 7.3 Status semantics — never colour-only
Every status = **icon + text label + colour** (+ `aria-label` where the icon stands alone in dense tables).
| Domain | Values → icon/label |
|---|---|
| Health | ● HEALTHY · ◐ DEGRADED · ✕ DOWN · ? UNKNOWN |
| Freshness | ● LIVE · ⏱ STALE ‹age› · ⛔ REJECTED (bad data) · ⧗ CLOSED (market closed) |
| Verdict | ✓ APPROVED · ✕ REJECTED · ✓ PASS · ✕ FAIL |
| Kill switch | ■ ARMED · ⏸ HALT_NEW_ENTRIES · ⏹ EMERGENCY_FLATTEN · 🔒 LOCKED_OUT · ? UNKNOWN |
| Orders | 10 states per §4.5 |
| Alerts | ℹ INFO · ⚠ WARNING · ⛔ CRITICAL |

---

## 8. Accessibility & Responsiveness

Target: **WCAG 2.2 AA**.

### 8.1 Keyboard map
| Keys | Action | Notes |
|---|---|---|
| `Tab` / `Shift+Tab` | standard order: skip link → header (badge, pill, LEDs, Kill Switch, user) → nav → content | Skip link "Skip to main content" is first |
| `g` then `o/m/i/r/p/a/s` | navigate to route | Two-key sequences. Disable/remap in settings (WCAG 2.1.4). Ignored while typing in inputs |
| `/` | focus page search/filter | same |
| `?` | shortcuts help dialog | same |
| `Ctrl+Shift+K` | **open** Kill Switch dialog (never submits) | operator only |
| `Esc` | close drawer/dialog (except the unconfirmed failure modal, §6.2) | — |
| `↑/↓`, `Enter` | move/open rows in grids (roving tabindex) | `Enter` on row → Inspector |
| `[` / `]` | previous/next timeframe on chart | when chart focused |
| — | **No shortcut exists for Re-arm, HITL Approve or Manual Close** | by design |

### 8.2 Focus management
- Radix `Dialog`/`AlertDialog` traps focus and restores it to the trigger on close. Initial focus: Trip dialog → Halt button; Re-arm → Gate 1 heading; Manual close → Cancel; failure modal → heading then Retry.
- Inspector drawer is non-modal on ≥1440px (focus moves into the drawer, `Esc` returns) and modal (trapped) below 1440px.
- Route change moves focus to the page `<h1>` and announces the title via the polite live region.

### 8.3 Live regions
- `#a11y-assertive` (`aria-live="assertive"`, `role="alert"`): kill switch state changes ("Trading halted: HALT_NEW_ENTRIES, reason …"), trip failure, CRITICAL alerts, safety-invariant violations, entering degraded mode.
- `#a11y-polite`: WARNING alerts, reconnect success, HITL outcomes, route titles.
- **Ticks are never announced.** Price cells have no live region. Throttle: at most 1 polite announcement per 2s, and duplicates are collapsed.
- Canvas charts get `role="img"` with a summary `aria-label` (symbol, timeframe, last closed bar time) plus a "Show data table" toggle that renders an accessible `<table>`.
- `prefers-reduced-motion`: no price flashes, no animated gauges.

### 8.4 Breakpoints
| Width | Mode | Behaviour |
|---|---|---|
| ≥1440px | Desktop wide | 3-column grids, non-modal inspector |
| 1280–1439px | Desktop | 2–3 columns |
| 1024–1279px | Desktop compact (min operator width) | 2 columns, nav rail collapsed by default |
| 768–1023px | **Tablet read-only** | Single column. All mutating controls (trip, re-arm, HITL, close, ack) hidden and replaced by note "Operator actions require desktop (≥1024px)". Header keeps DEMO badge, pill, clock, LEDs and kill switch **state** chip (see D-2) |
| <768px | Unsupported | Full-page notice "Use a desktop or tablet". Still shows DEMO badge + kill switch state (read-only) |

Read-only mode is decided by viewport width **and** `pointer: coarse` media queries, re-evaluated on resize. Server RBAC still applies.

---

## 9. Frontend Security Requirements
| # | Requirement |
|---|---|
| S-1 | Auth uses only **`HttpOnly; Secure; SameSite=Strict`** cookies (`__Host-access_token` with `Path=/`, `__Host-refresh_token` with `Path=/api/v1/auth`) set by FastAPI. Prefer local TLS (`mkcert`) on `127.0.0.1` even in Phase 1 so `Secure` is always enforced; any temporary plain-HTTP localhost exception must gate strictly on `env == "local_dev" && host == "127.0.0.1" && scheme == "http"` (D-7). |
| S-2 | **No tokens, tickets, passwords or PII in `localStorage`, `sessionStorage`, IndexedDB, URLs, query strings, logs or error reports.** WS ticket is sent exclusively in the first WS frame (never in `Sec-WebSocket-Protocol`, URL, or storage; GAP-34). |
| S-3 | CSRF: every mutating request (including `/auth/ws-ticket`, `/auth/refresh`, `/auth/logout`, `/auth/reauth`) carries a server-issued `X-CSRF-Token` header held **in memory only** (never in storage), in addition to `SameSite=Strict` (GAP-31). |
| S-4 | CSP (served by backend/static host): `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; worker-src 'self'; connect-src 'self' ws://127.0.0.1:<port> (or wss://127.0.0.1:<port> with local TLS per D-7, and wss in remote phases); frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'`. `'unsafe-inline'` is forbidden in `script-src` and `style-src` (verify Lightweight Charts/ECharts/Radix compatibility during Phase 6 setup). Plus `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy` minimal. |
| S-5 | WS server enforces an exact **Origin allowlist** (e.g. `http://127.0.0.1:5173` dev, `http://127.0.0.1:<port>` prod build) and exact port pinning. The frontend never connects to configurable arbitrary hosts; the API base is same-origin. |
| S-6 | **No secrets in the bundle.** Only `VITE_`-prefixed vars reach the client, and they are **non-secret by policy** (`VITE_APP_VERSION`, `VITE_BUILD_SHA`). CI runs gitleaks on `dist/` plus a grep guard against `password|secret|token|api_key|MT5_` patterns in built assets. |
| S-7 | Phase 1–6 default: dashboard bound to **`127.0.0.1` only**. A remote/LAN deployment requires TLS 1.3 + MFA and a Security Auditor sign-off (§9.1 T6). |
| S-8 | Exports carry the `DEMO_DATA` header/column watermark plus a CSV-injection guard (§4.5). Screenshots and prints: `@media print` adds a "DEMO DATA — NOT REAL MONEY" footer. |
| S-9 | Rendering: no `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `eval`, or `new Function` (enforced by CI ESLint rule). Audit/LLM/news text is rendered as plain text. Links from data are not auto-linked. |
| S-10 | Dependencies: lockfile committed, `npm audit` / `npm ci` in CI, SHA-pinned actions. Production source maps are **never served** (`build.sourcemap: false`, D-8). |
| S-11 | Client telemetry or error reporting stays on-host (POST to the same-origin API, GAP-36). No third-party analytics. |
| S-12 | FastAPI masks `account_login` **server-side** before serialization (`account_login_masked`, e.g. `****1234`). The UI never receives or displays the full broker login, never displays credentials, and has no credential input other than the operator password (login/re-auth). |

---

## 10. Testing Requirements
Tooling: **Vitest + React Testing Library + MSW** (unit/integration), **Playwright** (E2E against MSW-backed build and, once Phase 6 exists, a real FastAPI with `paper_sim`), `axe-core` (via `@axe-core/playwright`) for a11y. Per AGENTS.md: no claim of passing tests without executed evidence. The Independent Tester writes and runs the E2E suite.

**Required scenarios (minimum):**
| ID | Scenario |
|---|---|
| T-01 | DEMO badge present on every route, login, 404, error boundary, degraded mode and <768px notice |
| T-02 | No element/text matching `/live trading|enable live|go live/i` as a control; bundle grep finds no `live` ExecutionMode literal |
| T-03 | Execution pill renders all 4 variants. Unknown `execution_mode` → blocking error screen, kill switch still usable |
| T-04 | `live_trading_enabled !== false` → safety-invariant screen |
| T-05 | Kill switch label correct for all 4 states + unknown. Viewer sees a non-interactive chip |
| T-06 | Trip with flatten OFF (default) sends `HALT_NEW_ENTRIES`. Checked sends `EMERGENCY_FLATTEN`. Checkbox unchecked on every open |
| T-07 | Trip: no optimistic state. Header changes only after server confirmation |
| T-08 | Trip failure (network/5xx/timeout 3s) → failure modal with CLI fallback text referencing `scripts/kill_switch.py`. Modal persists until server shows non-ARMED |
| T-09 | Trip works while WS is disconnected (degraded mode) via REST |
| T-10 | Trip double-click → single request. Same Idempotency-Key on 401-refresh retry |
| T-11 | Re-arm Gate 2 unreachable while any pre-flight fails, including `OS_SENTINEL_CLEARED=false`. A check flipping during Gate 2 returns to Gate 1 |
| T-12 | Re-arm: phrase mismatch (case, whitespace) blocks. Enter in any field does not submit. Button not default-focused. Re-auth required and expiry honoured |
| T-13 | No UI path renders transitions outside §7.3 (e.g. no "resume" from `EMERGENCY_FLATTEN`) |
| T-14 | HITL countdown uses server-corrected time. Approve disabled at <3s, when degraded, when not ARMED, and for viewer. Expired card has no buttons. Response containing any `token` field fails schema validation |
| T-15 | Manual close: only on OPEN positions, operator only, confirm dialog default focus Cancel. `UNKNOWN_RECONCILING` hides retry |
| T-16 | All 10 OrderStatus badges render icon+label. Unknown status renders "Unrecognised" |
| T-17 | Stale: tick age >5s in ACTIVE regime and >15s in OFFPEAK → STALE badge and dimming. Chart STALE FEED overlay |
| T-18 | WS disconnect >15s → degraded banner, actions disabled, polling engaged. Reconnect → kill switch refetched first, then other snapshots |
| T-19 | Sequence gap (seq skips) → resync invalidation. Out-of-order older snapshot ignored |
| T-20 | WS ticket requested per attempt. Ticket never appears in URL, storage or console (spy on `WebSocket` constructor URL and Storage APIs) |
| T-21 | Decimal: `"1.10"`, `"0.1"`+`"0.2"`-type cases display exactly. ESLint rule fails on `parseFloat` of DecimalString (lint test fixture) |
| T-22 | Empty states: 0 trades → analytics strict empty state with no chart canvas rendered. `null` vs `"0.00"` distinguished. Insufficient Data (N/200) overlay |
| T-23 | Production build excludes MSW and fixtures (bundle analysis assertion) |
| T-24 | Risk policy screen contains zero `input/select/textarea` elements. No route or form posts to `/orders` or `PUT /risk/policy` (MSW unhandled-request = test failure) |
| T-25 | Export contains `DEMO_DATA` header + column. Formula-injection cells are escaped. Money strings are unaltered |
| T-26 | Keyboard: full operation of trip/re-arm by keyboard only. Shortcuts disabled while typing and togglable. Focus restored after dialogs |
| T-27 | aria-live: kill switch change announced assertively once. Ticks never announced |
| T-28 | axe: zero serious/critical violations on all 7 routes × {loading, empty, populated, degraded}. Contrast tokens verified |
| T-29 | Tablet (800px) hides all mutating controls. <768px notice still shows DEMO + kill switch state |
| T-30 | Inspector `?inspect=` deep link opens and validates UUID. Invalid → toast, no request |
| T-31 | RBAC: viewer receives 403 on forced mutation (MSW) → UI shows "Operator role required". Server 403 is never swallowed |
| T-32 | XSS: audit payload/news text containing `<script>` renders inert |
| T-33 | Not-yet-implemented endpoint (404/501) → "not yet implemented (Phase n)" state, not a generic crash |

Coverage gate proposal: ≥85% lines repo-wide, ≥95% lines / ≥90% branches on `safety/`, `lib/decimal.ts`, `ws/` (mirrors §8.4).

---

## 11. API Contract Gap List (for Chief Architect resolution)
| ID | Gap | Needed by |
|---|---|---|
| GAP-01 | `GET /api/v1/auth/me` (user, role, session expiry) and `POST /api/v1/auth/login` / `POST /api/v1/auth/refresh` response shapes + CSRF token rotation semantics not defined | Shell, RBAC |
| GAP-02 | WS envelope undefined: `seq` semantics, `hello` with current seq, `resync_required`, heartbeat frame, client subscribe protocol, which §3.3 topics each channel carries | Data layer |
| GAP-03 | Server time reference (`server_time_utc` header or field) and **step-up re-auth endpoint** (e.g. `POST /api/v1/auth/reauth`, validity window) for re-arm | Clock, Re-arm |
| GAP-04 | `POST /api/v1/auth/logout` not defined | Shell |
| GAP-05 | `GET kill-switch` response fields (`trigger_source`, `reason`, `updated_by`, `sentinel_present`, flatten progress) + kill switch history endpoint over `kill_switch_events` | Header, /system |
| GAP-06 | Re-arm pre-flight endpoint (e.g. `GET /api/v1/safety/kill-switch/preflight`) with per-check results | Re-arm Gate 1 |
| GAP-07 | Trip request body (`target_state`, `flatten`, `reason`, cancel-pending semantics), Idempotency-Key support, response; exact `scripts/kill_switch.py` CLI arguments | Trip flow |
| GAP-08 | `HALT_NEW_ENTRIES → ARMED` "Human Explicit Resume": same 2-gate `/rearm` or lighter? (UI assumes full 2-gate). Can an operator trip directly to `LOCKED_OUT`? (UI assumes no) | §6 |
| GAP-09 | Health must expose `execution_mode`, `demo_verified`, `runtime_llm_enabled`, 6-point demo checks, `margin_mode`, `live_trading_enabled` | Pill, /system, /intelligence |
| GAP-10 | Current session/blackout state endpoint (active sessions, stale regime, active/next blackout incl. rollover/Friday cutoff); `economic_events` lacks a display `title` | Header clock |
| GAP-11 | Tick payload `is_stale`, `stale_threshold_ms`; `market.data.rejected` delivery to WS market | Markets |
| GAP-12 | Portfolio: `account_ccy`, `floating_pnl`, `daily_pnl` (server-computed) absent from `portfolio_snapshots` | Overview |
| GAP-13 | `GET /risk/status` shape (pair/currency/cluster exposure, leverage); source of `rho_60d` (not in schema); rejection-code aggregation endpoint | /risk |
| GAP-14 | `SignalTrace` shape for `GET /signals/{correlation_id}`; `rule_checks_json` schema (gate, observed, limit, math); proposal/evaluation stage events on WS dashboard (token ids/hashes are strictly excluded per Security P1-4) | Inspector, /intelligence |
| GAP-15 | No ML predictions table in the 22-table schema; `analysis.fundamental.updated` not routed to Dashboard | /intelligence |
| GAP-16 | HITL: no table for pending approvals/decisions (proposal TTL, decided_by, outcome); approval WS events; response shape | HITL |
| GAP-17 | Alerts: no `alerts` table (severity, ack_by, ack_at) in §5; alert WS topic not in §3.3 | Alerts |
| GAP-18 | Audit query params/pagination; chain verification status endpoint | /system |
| GAP-19 | Cursor pagination & filter contract for verdicts/orders/history; server-side vs client-side export | Tables |
| GAP-20 | Manual close: full vs partial, allowed kill-switch states, step-up required?, idempotency, response | /positions |
| GAP-21 | Analytics metric definitions; no backtest-runs table in §5; ML quality (OOS vs live hit-rate) source | /analytics |
| GAP-22 | Candles params (`limit`, `to`, include forming bar); indicator overlay series endpoint (snapshots store only point values) | Charts |
| GAP-23 | S/R zones storage (JSONB in `technical_snapshots`?) and delivery | Charts |
| GAP-24 | Price display digits (`price_digits`) not in `instruments` | Formatting |
| GAP-25 | `telemetry/llm/{summary,budget-status}` response shapes incl. breaker state | /intelligence |
| GAP-26 | Health component list, per-component heartbeat, NTP skew, reconciliation status/last run | /system, LEDs |
| GAP-27 | Standard error envelope (`code`, `message`, `request_id`; RFC 7807?) and 401/403/409/422/429 semantics | All |
| GAP-28 | Automation mode (`DEMO_SEMI_AUTO`/`DEMO_AUTO`) not exposed (not in `system_control`) | Overview |
| GAP-29 | Serialization rules: decimals as JSON strings, timestamp format with ms+Z, currency field on every money value | All |
| GAP-30 | §9.1 T6 mentions an `admin` role; §3.5 defines only viewer/operator. UI behaviour for admin? | RBAC |
| GAP-31 | CSRF mechanism for cookie-authenticated mutations | Security |
| GAP-32 | Whether/how `account_login` is exposed (masked) to the UI | /system |
| GAP-33 | Order status-transition history (no `order_status_events`; derive from `audit_log`?) | Order lifecycle |
| GAP-34 | WS ticket transport locked to first-frame auth (`{type:"auth", ticket}`) with 3-5s server timeout + channel scoping of tickets | WS |
| GAP-35 | Auth level for kill switch trip when the session is near expiry (allow with refresh; never require step-up for a risk-reducing trip?) | Trip |
| GAP-36 | Same-origin client telemetry endpoint (e.g. `POST /api/v1/telemetry/client`) with strict schema validation, rate limiting, and no-secret/no-PII logging | /system, §9 S-11 |

---

## 12. Open Risks & Decisions

### 12.1 Decisions requested
| ID | Decision | Recommendation |
|---|---|---|
| D-1 | HALT→ARMED resume friction (GAP-08) | Full 2-gate, same as LOCKED_OUT |
| D-2 | Tablet read-only vs allowing **Trip** on tablet | Keep strict read-only (approved). Note that Phase 1 is 127.0.0.1-only, so tablets cannot connect anyway; revisit for remote phases |
| D-3 | Typed-phrase paste blocking | Do **not** block paste (WCAG / assistive tech). Friction comes from Gate 1, note, re-auth and explicit click |
| D-4 | Trip reason: required free text vs preset select | Preset select pre-filled (low friction) + optional note |
| D-5 | Decimal library (`decimal.js-light` vs `big.js`) | `big.js` (small, sufficient for comparisons) |
| D-6 | Light theme / high-contrast theme | Defer; add a forced-colors (Windows High Contrast) pass in Phase 6 |
| D-7 | `Secure` cookies on plain-HTTP localhost | Local TLS (`mkcert`) even in Phase 1 (recommended by Security Auditor), or strict `local_dev + 127.0.0.1` gate |
| D-8 | Prod source maps | Locked: Not served (`build.sourcemap: false`) |

### 12.2 Risks
| ID | Risk | Mitigation |
|---|---|---|
| R-1 | Backend contract not built; 35 gaps → churn | Generated OpenAPI types + zod validation; contract tests (§8.1 layer 3) before UI build |
| R-2 | UI showing safe state that is not real (optimistic or stale kill switch) | No optimistic updates; poll + WS; unknown treated as not-ARMED; header pending state |
| R-3 | Kill switch unreachable (API down) | Failure modal with CLI + OS sentinel fallback; documented runbook; T-08 |
| R-4 | Fabricated-looking data from fixtures leaking into prod | Bundle exclusion test T-23; FIXTURE watermark in dev builds |
| R-5 | Float precision errors in money display | String formatting + lint ban + T-21 |
| R-6 | Browser clock drift corrupting countdowns and stale detection | Server-offset clock; offset warning >2s |
| R-7 | rAF coalescing hides staleness when tab hidden | Hidden-tab 1s flush; stale evaluated on timer, not on message |
| R-8 | Multiple tabs → multiple WS connections and duplicate actions | Server idempotency keys; per-tab tickets; optional BroadcastChannel leader election (Phase 6 nice-to-have) |
| R-9 | Canvas charts inaccessible | Data-table alternative + summaries |
| R-10 | Operator mistakes backtest for demo results | Dashed/hatched style, "BACKTEST (simulated)" legend, separate ML vs profitability cards |
| R-11 | Session expiry during incident blocks trip | GAP-35; silent refresh; CLI fallback |
| R-12 | Alert fatigue during incidents | Severity filter, de-duplication by `code`+`correlation_id`, live-region throttling |

*End of specification.*
