"""Read-only Phase 3 routes: portfolio, risk policy/verdicts, trades, and analytics.

Forbidden endpoints intentionally absent:
- NO `POST /api/v1/orders`
- NO `PUT /api/v1/risk/policy`
"""

from __future__ import annotations

from fastapi import APIRouter, Query, Request

from app.backtesting.runner import BacktestRunner
from app.execution.paper_sim import PaperSimulatorAdapter
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine

router = APIRouter(prefix="/api/v1", tags=["trading"])


@router.get("/portfolio")
def get_portfolio(request: Request) -> dict[str, object]:
    pm: PortfolioManager = request.app.state.portfolio_manager
    return pm.snapshot().model_dump(mode="json")


@router.get("/risk/policy")
def get_risk_policy(request: Request) -> dict[str, object]:
    re: DeterministicRiskEngine = request.app.state.risk_engine
    return re.policy.to_view_dto().model_dump(mode="json")


@router.get("/risk/verdicts")
def list_risk_verdicts(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    re: DeterministicRiskEngine = request.app.state.risk_engine
    items = [d.model_dump(mode="json") for d in re.list_decisions(limit=limit)]
    return {"items": items, "next_cursor": None}


@router.get("/trades/open")
def list_open_positions(request: Request) -> list[dict[str, object]]:
    pm: PortfolioManager = request.app.state.portfolio_manager
    return [p.model_dump(mode="json") for p in pm.list_open_positions()]


@router.get("/trades/orders")
def list_orders(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    sim: PaperSimulatorAdapter = request.app.state.paper_sim
    items = [o.model_dump(mode="json") for o in sim.list_orders(limit=limit)]
    return {"items": items, "next_cursor": None}


@router.get("/trades/history")
def list_closed_trades(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    pm: PortfolioManager = request.app.state.portfolio_manager
    items = [t.model_dump(mode="json") for t in pm.list_closed_trades(limit=limit)]
    return {"items": items, "next_cursor": None}


@router.get("/analytics/performance")
def get_performance(request: Request) -> dict[str, object]:
    pm: PortfolioManager = request.app.state.portfolio_manager
    trades = pm.list_closed_trades(limit=10_000)
    summary = BacktestRunner.summarize(trades)
    return {
        "trades_count": summary.trades_count,
        "net_pnl": str(summary.net_pnl),
        "win_rate_pct": str(summary.win_rate_pct),
        "profit_factor": str(summary.profit_factor) if summary.profit_factor is not None else None,
    }
