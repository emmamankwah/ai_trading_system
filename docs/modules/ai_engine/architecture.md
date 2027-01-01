# AI Engine Module Architecture (Trust Zone 2 — DEMO / PAPER ONLY)

## Overview

The AI Engine converts validated, **completed** Bid OHLCV candles (`is_complete=True`) and point-in-time economic calendar events into structured, explainable, auditable trade proposals without ever touching broker credentials, `MetaTrader5`, or bypassing the deterministic Risk Engine.

## Pipeline Stages

```text
market.candle.closed
  -> TechnicalAnalysisService (app/analysis/service.py)
  -> analysis.technical.completed
  -> AIEngineCoordinator (app/execution/pipeline.py)
       ├── TechnicalAnalysisAgent (app/agents/technical_agent.py)
       ├── DeterministicFundamentalAgent (app/agents/fundamental_agent.py)
       ├── MLAdvisoryAgent -> MLInferenceService (app/ml/predictor.py)
       ├── StateSummaryBuilder + Tier0TemplateExplainer ($0)
       ├── HybridStrategyGenerator (strat_hybrid_v1, NO lot_size)
       └── DeterministicStrategyEvaluator (eval_regime_rr_v1 != strategy_id)
            ├── DEMO SEMI-AUTO: PendingApprovalQueue -> Operator HITL -> re-run Risk Engine
            └── DEMO AUTO: DeterministicRiskEngine (Gates 0–9) -> 5s Ed25519 Token -> OrderManager
```

## Pure-NumPy ML & Anti-Leakage Controls (`app/ml/`)

- **Zero `pickle` / `joblib`**: Models serialize strictly to canonical JSON verified by SHA-256 (`ModelRegistry`). Unsafe extensions (`.pkl`, `.pickle`, `.joblib`, `.pt`) are hard-rejected.
- **Strictly Causal Features**: `FeatureExtractor` uses backward-looking windows only (`ema`, `rsi`, `macd`, `atr`, `bollinger_bands`, returns, body/volume ratios).
- **Horizon Truncation & Purged Walk-Forward CV**: `build_directional_labels()` truncates the last `horizon` bars; `WalkForwardValidator` enforces `purge_bars >= horizon` and `embargo_bars >= 1`, fitting `StandardFeatureScaler` inside each training fold.
- **Drift Fail-Closed**: `FeatureDriftMonitor` flags covariate shift and forces `NEUTRAL` fallback (`status="drifted"`).

## Runtime LLM Governance (`app/agents/`)

- `RUNTIME_LLM_ENABLED=false` across Phases 1–4 (`$0` spend).
- `LLMGateway` fails closed on every invocation when disabled or when `LlmCircuitBreaker` trips.
- `Tier0TemplateExplainer` provides deterministic human-readable rationales at zero token cost.
- Telemetry exposed read-only at `GET /api/v1/telemetry/llm/budget-status` and `GET /api/v1/telemetry/llm/summary`.

## Security & No-Self-Approval Invariants

- `import-linter` forbids `app.ml`, `app.strategies`, and `app.agents` from importing `app.execution`, `app.api`, `services`, or `MetaTrader5`.
- `TradeProposal` has no `lot_size` or `volume_lots` field.
- Operator HITL approval (`POST /api/v1/safety/approvals/{proposal_id}/decision`) always re-runs `DeterministicRiskEngine.evaluate()` against live tick/blackout/portfolio state to mint a fresh `<= 5s` Ed25519 token.
- Manual position close (`POST /api/v1/trades/open/{position_id}/close`) is strictly risk-reducing close-only. Zero `POST /api/v1/orders` route exists.
