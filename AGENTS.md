# AI Trading System - Global Instructions

## Objective
Build an autonomous multi-agent Forex trading platform
using Python and MetaTrader 5.

## Technology Stack
- Python: Trading engine
- MetaTrader 5: Broker integration
- PostgreSQL: Database
- FastAPI: Backend
- React: Dashboard
- Antigravity: Agent orchestration

## Engineering Rules
1. Use modular, maintainable code.
2. Use type hints and documentation.
3. Write automated tests.
4. Never claim tests passed without running them.
5. Require independent code reviews.
6. Never hardcode credentials.
7. Log important system events.

## Trading Safety
1. Demo trading only during development.
2. AI agents cannot authorize their own trades.
3. All orders must pass the deterministic risk engine.
4. Enforce position and drawdown limits.
5. Every trade must have validated risk parameters.
6. Include an emergency kill switch.
7. Reject stale or invalid market data.
8. Never expose broker credentials to AI agents.
9. Never enable live trading without explicit human approval.

## Agent Responsibilities
- Orchestrator: Coordinates the entire workflow.
- Chief Architect: Designs system architecture.
- Coder: Implements approved tasks.
- Supervisor: Reviews completed work.
- Independent Tester: Verifies implementations.
- Security Auditor: Reviews security.
- Market Researcher: Studies Forex markets.
- UI Designer: Designs the dashboard.
- Token Manager: Controls AI usage costs.

## Development Policy
Build incrementally.
Require architecture approval before major implementation.
Require independent testing and security reviews.
Document decisions and unresolved risks.
