"""Markdown report renderer turning TradeExecutionReportDTO into a human-readable dossier."""

from __future__ import annotations

from app.domain.trade_report import TradeExecutionReportDTO


class TradeReportMarkdownRenderer:
    """Renders structured Markdown sections matching Mission 001 reporting standards."""

    @staticmethod
    def render(report: TradeExecutionReportDTO) -> str:
        mc = report.market_context
        ai = report.ai_trace
        rk = report.risk_audit
        ml = ai.ml_prediction
        fa = ai.fundamental_assessment

        checklist_lines = "\n".join(
            f"| `{item.key}` | {'PASS' if item.passed else 'FAIL'} | {item.label} |"
            for item in mc.checklist
        )
        gate_lines = "\n".join(
            f"| Gate {g.gate} | {g.rule} | {'PASS' if g.passed else 'FAIL'} | "
            f"{g.observed or '-'} | {g.limit or '-'} |"
            for g in rk.rule_checks
        )
        sr_lines = (
            "\n".join(
                f"| `{z.zone_type}` | {z.zone_low} – {z.zone_high} | {z.touches} | "
                f"{z.strength:.2f} | {z.timeframe.value} |"
                for z in mc.sr_zones
            )
            or "| none | - | - | - | - |"
        )
        ml_line = (
            f"{ml.predicted_class} (status=`{ml.status}`, confidence=`{ml.confidence}`, "
            f"model=`{ml.model_name}:{ml.model_version}`)"
            if ml is not None
            else "model_unavailable (TA-only fallback)"
        )
        fa_line = (
            f"{fa.sentiment_label} (bias=`{fa.bias_score}`, blackout=`{fa.news_blackout_active}`)"
            f" — {fa.rationale}"
            if fa is not None
            else "NEUTRAL"
        )
        explanation_summary = ai.explanation.summary if ai.explanation is not None else "n/a"

        return f"""# First Trade Report (DEMO / PAPER ONLY — `$50.00` Risk Budget)

> **Execution Posture**: `DEMO_DATA` (`{report.execution_mode.value}`) — **NO REAL MONEY**.
> All orders passed the independent `StrategyEvaluator`, Operator HITL Approval,
> `DeterministicRiskEngine` Gates 0–9, and single-use 5-second Ed25519 `RiskApprovalToken`.

## 1. Executive Trade Summary

| Metric | Value |
|---|---|
| Report ID | `{report.report_id}` |
| Correlation ID | `{report.correlation_id}` |
| Order ID / Position ID | `{report.order_id}` / `{report.position_id}` |
| Instrument / Timeframe | **`{report.symbol}`** (`{report.timeframe.value}`) |
| Direction | **`{report.side.value}`** |
| Risk Budget (`0.5%` of `$10,000`) | **`${rk.risk_budget_usd}`** |
| Approved Position Size | **`{report.volume_lots}` lots** |
| Entry Price / Exit Price | `{report.entry_price}` → `{report.exit_price}` |
| Stop Loss / Take Profit | `{report.stop_loss}` / `{report.take_profit}` |
| Exit Reason | `{report.close_reason}` |
| Hold Duration | `{report.hold_duration_seconds}` seconds (`{report.hold_duration_seconds // 60}`m) |
| **Gross P&L** | **`${report.gross_pnl_usd}`** |
| Spread / Slippage / Commission / Swap | `${report.spread_cost_usd}` / `${report.slippage_cost_usd}` / `${report.commission_usd}` / `${report.swap_usd}` |
| Total Transaction Costs | `${report.total_costs_usd}` |
| **Net Profit / (Loss)** | **`${report.net_pnl_usd}`** (**`{report.outcome}`**, `{report.r_multiple}R`) |
| Balance Before → After | `${report.balance_before_usd}` → **`${report.balance_after_usd}`** |
| Audit Chain Integrity | `{'VERIFIED' if report.audit_chain_verified else 'FAILED'}` (`{report.audit_last_record_hash[:16]}…`) |

## 2. Market Trend & Technical Snapshot

- **Completed Bars Analyzed**: `{mc.bars_analyzed}`
- **Trend Direction & Strength**: **`{mc.trend}`** (`{mc.trend_strength}`)
- **Volatility Regime**: `{mc.volatility_class}`
- **Market Condition**: `{mc.market_condition}`
- **Entry Quote**: Bid `{mc.bid_at_entry}` / Ask `{mc.ask_at_entry}` (Spread `{mc.spread_pips_at_entry}` pips)
- **Indicators**: EMA20=`{mc.ema_20}`, EMA50=`{mc.ema_50}`, EMA200=`{mc.ema_200}`, RSI(14)=`{mc.rsi_14}`, MACD Hist=`{mc.macd_histogram}`, ATR(14)=`{mc.atr_14}`, BB=[`{mc.bb_lower}`, `{mc.bb_middle}`, `{mc.bb_upper}`]

### Technical Checklist

| Key | Status | Detail |
|---|---|---|
{checklist_lines}

### Support / Resistance Zones

| Type | Zone | Touches | Strength | TF |
|---|---|---|---|---|
{sr_lines}

## 3. How the AI Engine Made Its Decision

- **Strategy Generator**: `{ai.strategy_id}` (unsigned proposal, zero `lot_size` field)
- **Independent Evaluator**: `{ai.evaluator_id}` → **`{ai.evaluator_verdict}`** (expected net R:R `{ai.expected_net_rr}`)
- **Technical Agent**: `{ai.technical_bias}` (confidence `{ai.technical_confidence}`)
- **ML Inference (Pure-NumPy)**: {ml_line}
- **ML Artifact SHA-256**: `{ai.ml_model_sha256 or 'n/a'}`
- **Fundamental Agent**: {fa_line}
- **Fusion Decision**: **`{ai.fusion_action}`** (confidence `{ai.fusion_confidence}`, reasons: `{', '.join(ai.fusion_reasons)}`)
- **Tier-0 Explanation (`$0.00` LLM spend)**: {explanation_summary}
- **HITL Operator Sign-Off**: `{ai.hitl_operator}` → `{ai.hitl_decision}`

## 4. Risk Engine Gates 0–9 & `$50.00` Sizing Proof

- **Policy Version**: `{rk.policy_version_id}`
- **Kill Switch State at Entry**: `{rk.kill_switch_state_at_entry}`
- **Ed25519 Approval Token**: `{rk.approval_token_id}` (TTL `<= {rk.token_ttl_seconds}s`)
- **SL / TP Distance**: `{rk.sl_pips}` pips / `{rk.tp_pips}` pips
- **Pip Value per Std Lot**: `${rk.pip_value_per_std_lot}` | **Loss per Std Lot**: `${rk.loss_per_std_lot_usd}`
- **Effective Leverage**: `{rk.effective_leverage}x` (limit `<= 5.0x`)

| Gate | Rule | Status | Observed | Limit |
|---|---|---|---|---|
{gate_lines}
"""
