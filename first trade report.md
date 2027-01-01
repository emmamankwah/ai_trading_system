# First Trade Report — $50.00-Risk DEMO / PAPER Trade

> **Data Classification:** `DEMO_DATA` (`paper_sim` execution mode — zero live capital, `live_trading_enabled = false`)
> **Telemetry Source:** [`data/reports/first_trade_telemetry.json`](data/reports/first_trade_telemetry.json)
> **Report Generated:** Based on verified execution telemetry (`2027-01-01T03:23:32.367047Z`) and full-application Stage 4 verification.

---

## 1. Executive Summary & Profit / Loss Breakdown

This report documents the first complete end-to-end automated Forex trade executed through every trust zone of the AI Trading System: Market Data → Technical/Fundamental/ML Analysis → Hybrid Decision Fusion → Independent Strategy Evaluation → Human-in-the-Loop (HITL) Approval → Deterministic Risk Engine (Gates 0–8) → 5-Second Ed25519 Signed Approval Token → Paper Execution Adapter → SHA-256 Hash-Chained Audit Log.

| Metric | Value |
|--------|-------|
| **Outcome** | **PROFIT** (`take_profit`) |
| **Instrument / Timeframe** | `EURUSD` / `M15` |
| **Direction / Volume** | **BUY `0.30` standard lots** (30,000 EUR notional) |
| **Risk Budget (Target Max Loss)** | **`$50.00`** (`0.5%` of `$10,000.00` account equity) |
| **Entry Price (Ask)** | `1.10809` (`bid = 1.10801`, spread `0.8` pips) |
| **Exit Price (Take Profit Hit)** | `1.11107` |
| **Stop Loss (SL)** | `1.10659` (`15.0` pips risk) |
| **Take Profit (TP)** | `1.11109` (`30.0` pips target; `2.00R` gross R:R) |
| **Opened At (UTC)** | `2026-10-05T14:00:00Z` (Monday London/NY overlap) |
| **Closed At (UTC)** | `2026-10-05T17:00:00Z` |
| **Hold Duration** | `10,800` seconds (**3 hours 0 minutes**) |
| **Gross Profit** | **`+$89.40`** |
| **Total Transaction Costs** | **`-$5.10`** |
| **Net Profit** | **`+$84.30`** |
| **Realized R-Multiple** | **`+1.69R`** (`$84.30 / $50.00` risk budget) |
| **Account Balance Before** | `$10,000.00` |
| **Account Balance After** | **`$10,084.30`** (`+0.84%` account return) |

### Itemized Transaction Costs

| Cost Component | Amount (USD) | Notes |
|----------------|--------------|-------|
| Spread Cost | `$2.40` | `0.8 pips × $10.00/pip/std lot × 0.30 lots` |
| Slippage Cost | `$0.60` | `0.2 pips × $10.00/pip/std lot × 0.30 lots` |
| Commission (Round-Trip) | `$2.10` | `$7.00/std lot × 0.30 lots` |
| Overnight Swap | `$0.00` | Intraday trade (closed same session, 0 nights held) |
| **Total Costs** | **`$5.10`** | Exact Decimal check: `$89.40 − $5.10 = $84.30` |

> **Loss Check:** Total realized loss on the trade was **`$0.00`** (trade closed profitably via `take_profit`). Had price reversed and hit Stop Loss (`1.10659`), deterministic `ROUND_FLOOR` sizing capped the maximum planned loss (including slippage and round-trip commission) strictly at or below **`$50.00`** (`0.30 × $159.00 = $47.70` estimated loss per standard lot basis, strictly `< $50.00`).

---

## 2. Market Trend & Technical Indicators (at Entry)

- **Bars Analyzed:** `360` completed `M15` Bid OHLC bars (`EURUSD`)
- **Primary Trend:** **`bullish`**
- **Trend Strength:** **`strong`**
- **Volatility Class:** **`normal`**
- **Composite Market Condition:** **`strong_bullish`**
- **Entry Quote:** Bid `1.10801` / Ask `1.10809` (`0.8` pips spread — well inside the `2.0` pip limit)
- **Active S/R Zones Returned:** `0` (`sr_zones: []`)

### Indicator Snapshot

| Indicator | Value at Entry | Interpretation |
|-----------|----------------|----------------|
| `EMA(20)` | `1.10690` | Fast trend above EMA(50) and EMA(200) |
| `EMA(50)` | `1.10549` | Intermediate uptrend slope rising |
| `EMA(200)` | `1.09833` | Price trading well above long-term baseline |
| `RSI(14)` | `93.04` | Extreme upward momentum (**overbought > 70 warning**) |
| `MACD Histogram` | `+0.000002` | Slightly positive bullish momentum |
| `ATR(14)` | `0.00062` | ~`6.2` pips average true range (`normal` volatility) |
| `Bollinger Lower` | `1.10635` | Lower volatility envelope |
| `Bollinger Middle` | `1.10704` | 20-period SMA centerline |
| `Bollinger Upper` | `1.10773` | Entry quote broke slightly above upper band |

### Technical Checklist (`4 / 5` Passed)

| Check | Status | Detail |
|-------|--------|--------|
| `ema_20_above_50` | **PASS** | EMA 20 (`1.10690`) above EMA 50 (`1.10549`) |
| `close_above_ema_200` | **PASS** | Close above EMA 200 (`1.09833`) |
| `rsi_neutral_zone` | **FAIL** | `RSI(14)` within 30–70 (`93.0` — overbought caution flagged) |
| `macd_bullish_hist` | **PASS** | MACD histogram positive (`+0.000002`) |
| `volatility_tradable` | **PASS** | Volatility regime tradable (`normal`) |

---

## 3. How the AI Engine Made Its Decision

The AI Engine operates in **Trust Zone 2 (Advisory Only)**. It **cannot** choose lot sizes, bypass the Risk Engine, or submit orders directly to any broker. Every runtime LLM call is locked off (`RUNTIME_LLM_ENABLED = false`, **`$0.00`** runtime LLM spend).

### Step-by-Step Decision Trace

1. **Technical Analysis Agent (`TA`)**
   - Bias: **`BULLISH`**
   - Confidence: **`0.8600`** (`86.0%`)
   - Basis: Aligned EMA stack (`20 > 50 > 200`), positive MACD histogram, normal volatility, strong bullish condition.

2. **Machine Learning Agent (`ML`)**
   - Model Artifact: `eurusd_m15_dir` version **`v1.0.0`** (pure-NumPy L2-regularized softmax classifier — zero `pickle`/`joblib`)
   - Verified Artifact SHA-256: `02a798415a093f423b759c7b19f76da9e56c9a899bccac6ad19a826cdacaee87`
   - Feature Count: `12` causal backward-looking OHLCV features
   - Feature Drift Check: **`drift_detected = false`** (`status = "ok"`)
   - Predicted Class: **`BULLISH`**
   - Confidence: **`0.990639`** (`99.06%`)
   - Full Probability Distribution:
     - `BULLISH`: **`0.990639`** (`99.06%`)
     - `BEARISH`: `0.004965` (`0.50%`)
     - `NEUTRAL`: `0.004396` (`0.44%`)

3. **Fundamental Analysis Agent (`FA`)**
   - Generator: `DETERMINISTIC` (zero external LLM calls)
   - Sentiment Label: **`NEUTRAL`**
   - Bias Score: **`+0.1000`**
   - News Blackout Active: **`false`** (`blocking_event_title = null`)
   - Catalyst Observed: `EUR Eurozone Services PMI (Final): 52.4 vs 51.6`

4. **Hybrid Decision Fusion**
   - Fused Action: **`BUY`**
   - Fused Confidence: **`0.7852`** (`78.52%`)
   - Fusion Reasons: `TA=BULLISH(0.86)`, `ML=BULLISH(0.99)`, `FA=NEUTRAL(0.10)`

5. **Tier-0 Deterministic Explanation (`$0.00` Cost)**
   - Tier: `TIER_0_TEMPLATE` (`estimated_cost_usd = 0`)
   - Summary: *"BUY EURUSD M15 (confidence=0.79) — TA trend=bullish, ML=BULLISH, FA=NEUTRAL."*
   - Recorded Factors:
     - `technical=ok trend=bullish (strong)`
     - `checklist=4/5`
     - `volatility=normal`
     - `ml=BULLISH (ok, conf=0.99)`
     - `fundamental=NEUTRAL (bias=0.10, blackout=False)`
     - `TA=BULLISH(0.86)`, `ML=BULLISH(0.99)`, `FA=NEUTRAL(0.10)`

6. **Independent Strategy Evaluation (No Self-Approval)**
   - Strategy Generator ID: `strat_hybrid_v1`
   - Independent Evaluator ID: **`eval_regime_rr_v1`** (`evaluator_id != strategy_id` verified)
   - Evaluator Verdict: **`PASS`**
   - Expected Net R:R (after estimated costs): **`1.7273`** (exceeds `1.50` minimum)

7. **Human-in-the-Loop (HITL) Operator Review**
   - Operator: `operator`
   - Decision: **`APPROVE`** (triggers fresh live evaluation inside the Deterministic Risk Engine)

---

## 4. Deterministic Risk Governance & Audit Chain

### Sizing & Token Governance

| Parameter | Value |
|-----------|-------|
| Policy Version | `policy_v1_demo_default` |
| Target Risk Budget | **`$50.00`** (`0.5%` of equity) |
| Pip Value per Standard Lot | `$10.0000` |
| Estimated Loss per Standard Lot (SL + slip + comm) | `$159.00` |
| Approved Volume (`ROUND_FLOOR`) | **`0.30` lots** |
| Effective Leverage | `3.10x` |
| Kill Switch State at Entry | **`ARMED`** |
| Ed25519 Approval Token ID | `9401102f-f216-46ed-a81f-59ba8c5c0097` |
| Approval Token TTL | **`5` seconds** (`<= 5s` single-use bound) |

### Risk Engine Gates 0–8 Results

| Gate | Rule | Status | Observed | Limit |
|------|------|--------|----------|-------|
| G0 | Kill Switch | **PASS** | `ARMED` | `ARMED` |
| G1 | Proposal & Eval Integrity | **PASS** | `PASS` | `PASS & independent` |
| G2 | Data Freshness | **PASS** | `0.0s` | `<=5.0s` |
| G3 | Spread & Blackouts | **PASS** | `0.8` | `2.0` |
| G4 | SL/TP & R:R | **PASS** | `2.00R / 15.0p` | `>=1.5R` |
| G5 | Drawdown Breakers | **PASS** | `0%` | `<2.0%` |
| G6 | Position Sizing | **PASS** | `0.30` | `>=0.01` |
| G7 | Open Positions & Exposure | **PASS** | `0` | `<3` |
| G8 | Rate Limits & Cooldown | **PASS** | `0/m 0/h 0/d` | `within limits` |

### Immutable Audit Identifiers & Chain Verification

| Identifier | Value |
|------------|-------|
| `report_id` | `c50e03ff-c019-4f1c-b4b1-bfc4419ca9d1` |
| `correlation_id` | `1ec68e6d-e257-4063-b3e7-acd96b4f65e2` |
| `order_id` | `9894c415-3680-429a-be40-9aa0b288e5a6` |
| `position_id` | `fd6814ab-18d7-46b6-b55d-87db492292f1` |
| `audit_chain_verified` | **`true`** |
| `audit_last_record_hash` | `302cb6e5042212be4f3e9763158e78a40518f3263989d4b637f81d172bb5b944` |

---

## 5. Full Application Verification Matrix (Stage 4)

All automated quality, architecture, security, backend, and frontend gates passed prior to publishing this report (details in [`docs/testing/full_app_verification.md`](docs/testing/full_app_verification.md)):

| Verification Gate | Result |
|-------------------|--------|
| `ruff check app services tests scripts` | **All checks passed!** |
| `mypy app services` | **Success: no issues found in 121 source files** |
| `lint-imports` | **6 kept, 0 broken** (144 files, 815 dependencies) |
| `bandit -r app services -ll -q` | **Clean (0 findings)** |
| `pytest -q` | **432 passed, 4 warnings** (67.18s) |
| Frontend `Vitest` (`npm test -- --run`) | **49 passed (49) test files, 83 passed (83) tests** (2 edited files re-verified `2/2 passed` after TS fixes) |
| Frontend Build (`tsc -b && vite build`) | **Built cleanly in 9.04s** (1,976 modules; `dist/assets/index-3hffvF6A.js` 831.55 kB / gzip 252.01 kB) |

---

## 6. Key Observations & Next Safety Reminders

- **Overbought Momentum Caution:** The technical checklist flagged `RSI(14) = 93.04` (above `70`). Although the trade hit full take profit (`+1.69R` net) on strong bullish trend continuation, future live-demo tuning should track win rates on high-RSI entries during out-of-sample walk-forward evaluation.
- **Demo-Only Discipline:** This trade ran strictly on synthetic/paper simulation (`paper_sim`, `DEMO_DATA`). Live trading remains permanently disabled (`live_trading_enabled = false`) pending explicit human ratification and extended demo MT5 forward testing.
- **Zero Runtime LLM Spend:** All analysis, explanation (`TIER_0_TEMPLATE`), strategy evaluation, and risk enforcement executed deterministically at **`$0.00`** runtime LLM cost.
