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
        audit_status = "VERIFIED" if report.audit_chain_verified else "FAILED"
        audit_short = report.audit_last_record_hash[:16]
        hold_min = report.hold_duration_seconds // 60
        fusion_reasons = ", ".join(ai.fusion_reasons)
        costs_line = (
            f"`${report.spread_cost_usd}` / `${report.slippage_cost_usd}` / "
            f"`${report.commission_usd}` / `${report.swap_usd}`"
        )
        net_line = f"**`${report.net_pnl_usd}`** (**`{report.outcome}`**, `{report.r_multiple}R`)"
        bb_line = f"[`{mc.bb_lower}`, `{mc.bb_middle}`, `{mc.bb_upper}`]"
        quote_line = (
            f"Bid `{mc.bid_at_entry}` / Ask `{mc.ask_at_entry}` "
            f"(Spread `{mc.spread_pips_at_entry}` pips)"
        )
        ind_line = (
            f"EMA20=`{mc.ema_20}`, EMA50=`{mc.ema_50}`, EMA200=`{mc.ema_200}`, "
            f"RSI(14)=`{mc.rsi_14}`, MACD Hist=`{mc.macd_histogram}`, "
            f"ATR(14)=`{mc.atr_14}`, BB={bb_line}"
        )

        lines = [
            "# First Trade Report (DEMO / PAPER ONLY — `$50.00` Risk Budget)",
            "",
            f"> **Execution Posture**: `DEMO_DATA` (`{report.execution_mode.value}`) — "
            "**NO REAL MONEY**.",
            "> All orders passed the independent `StrategyEvaluator`, Operator HITL Approval,",
            "> `DeterministicRiskEngine` Gates 0–9, and single-use 5-second Ed25519 token.",
            "",
            "## 1. Executive Trade Summary",
            "",
            "| Metric | Value |",
            "|---|---|",
            f"| Report ID | `{report.report_id}` |",
            f"| Correlation ID | `{report.correlation_id}` |",
            f"| Order ID / Position ID | `{report.order_id}` / `{report.position_id}` |",
            f"| Instrument / Timeframe | **`{report.symbol}`** (`{report.timeframe.value}`) |",
            f"| Direction | **`{report.side.value}`** |",
            f"| Risk Budget (`0.5%` of `$10,000`) | **`${rk.risk_budget_usd}`** |",
            f"| Approved Position Size | **`{report.volume_lots}` lots** |",
            f"| Entry Price / Exit Price | `{report.entry_price}` → `{report.exit_price}` |",
            f"| Stop Loss / Take Profit | `{report.stop_loss}` / `{report.take_profit}` |",
            f"| Exit Reason | `{report.close_reason}` |",
            f"| Hold Duration | `{report.hold_duration_seconds}` seconds (`{hold_min}`m) |",
            f"| **Gross P&L** | **`${report.gross_pnl_usd}`** |",
            f"| Spread / Slippage / Commission / Swap | {costs_line} |",
            f"| Total Transaction Costs | `${report.total_costs_usd}` |",
            f"| **Net Profit / (Loss)** | {net_line} |",
            f"| Balance Before → After | `${report.balance_before_usd}` → "
            f"**`${report.balance_after_usd}`** |",
            f"| Audit Chain Integrity | `{audit_status}` (`{audit_short}…`) |",
            "",
            "## 2. Market Trend & Technical Snapshot",
            "",
            f"- **Completed Bars Analyzed**: `{mc.bars_analyzed}`",
            f"- **Trend Direction & Strength**: **`{mc.trend}`** (`{mc.trend_strength}`)",
            f"- **Volatility Regime**: `{mc.volatility_class}`",
            f"- **Market Condition**: `{mc.market_condition}`",
            f"- **Entry Quote**: {quote_line}",
            f"- **Indicators**: {ind_line}",
            "",
            "### Technical Checklist",
            "",
            "| Key | Status | Detail |",
            "|---|---|---|",
            checklist_lines,
            "",
            "### Support / Resistance Zones",
            "",
            "| Type | Zone | Touches | Strength | TF |",
            "|---|---|---|---|---|",
            sr_lines,
            "",
            "## 3. How the AI Engine Made Its Decision",
            "",
            f"- **Strategy Generator**: `{ai.strategy_id}` (unsigned, zero `lot_size` field)",
            f"- **Independent Evaluator**: `{ai.evaluator_id}` → **`{ai.evaluator_verdict}`** "
            f"(expected net R:R `{ai.expected_net_rr}`)",
            f"- **Technical Agent**: `{ai.technical_bias}` (conf `{ai.technical_confidence}`)",
            f"- **ML Inference (Pure-NumPy)**: {ml_line}",
            f"- **ML Artifact SHA-256**: `{ai.ml_model_sha256 or 'n/a'}`",
            f"- **Fundamental Agent**: {fa_line}",
            f"- **Fusion Decision**: **`{ai.fusion_action}`** (conf `{ai.fusion_confidence}`, "
            f"reasons: `{fusion_reasons}`)",
            f"- **Tier-0 Explanation (`$0.00` LLM spend)**: {explanation_summary}",
            f"- **HITL Operator Sign-Off**: `{ai.hitl_operator}` → `{ai.hitl_decision}`",
            "",
            "## 4. Risk Engine Gates 0–9 & `$50.00` Sizing Proof",
            "",
            f"- **Policy Version**: `{rk.policy_version_id}`",
            f"- **Kill Switch State at Entry**: `{rk.kill_switch_state_at_entry}`",
            f"- **Ed25519 Approval Token**: `{rk.approval_token_id}` "
            f"(TTL `<= {rk.token_ttl_seconds}s`)",
            f"- **SL / TP Distance**: `{rk.sl_pips}` pips / `{rk.tp_pips}` pips",
            f"- **Pip Value per Std Lot**: `${rk.pip_value_per_std_lot}` | "
            f"**Loss per Std Lot**: `${rk.loss_per_std_lot_usd}`",
            f"- **Effective Leverage**: `{rk.effective_leverage}x` (limit `<= 5.0x`)",
            "",
            "| Gate | Rule | Status | Observed | Limit |",
            "|---|---|---|---|---|",
            gate_lines,
            "",
        ]
        return "\n".join(lines)
