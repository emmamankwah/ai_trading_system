# Demo Trade Execution (`$50.00` Risk Budget) & MT5 IPC Bridge

## Overview

`scripts/run_demo_trade_50.py` runs `DemoTradeRunner` end-to-end across every trust zone in `DEMO / PAPER ONLY` mode (`paper_sim`):

1. Trains and SHA-256 verifies a pure-NumPy directional softmax classifier (`data/models/eurusd_m15_dir__v1.0.0.json`).
2. Evaluates point-in-time technical indicators, economic calendar surprise/blackout, ML probabilities, and drift check.
3. Fuses signals via `HybridDecisionEngine`, generates an unsigned `TradeProposal` (no `lot_size`), and passes independent `DeterministicStrategyEvaluator` (`evaluator_id != strategy_id`).
4. Operator explicitly re-arms the 4-state `KillSwitchController` (`"RE-ARM DEMO TRADING"`) and approves HITL.
5. `DeterministicRiskEngine` validates Gates 0–9 with exact `$50.00` (`0.5%` of `$10,000`) `Decimal` risk budget and signs a single-use 5-second Ed25519 `RiskApprovalToken`.
6. `OrderManager` -> `PaperSimulatorAdapter` executes and closes the position, writing itemized costs, P&L, and SHA-256 audit chain status to `data/reports/first_trade_telemetry.json`.

## Isolated Windows MT5 Gateway Execution IPC

Execution routes on `services/mt5_gateway` (`/v1/orders/execute`, `/v1/positions/{ticket}/close`, `/v1/account`) remain **unregistered** unless both:
- `MT5_EXECUTION_ENABLED=true`
- `MT5_IPC_AUTH_TOKEN` and `MT5_RISK_VERIFY_PUBLIC_KEY_B64` are explicitly configured.

`MT5DemoAdapter` enforces strict loopback URLs and maps timeouts/transport errors strictly to `OrderStatus.UNKNOWN_RECONCILING` with zero blind retries.
