"""Read-only Phase 3 routes: portfolio, risk policy/verdicts, trades, and analytics.

Forbidden endpoints intentionally absent:
- NO `POST /api/v1/orders`
- NO `PUT /api/v1/risk/policy`
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.auth import SessionRecord, require_operator
from app.api.ws import WsConnectionHub
from app.backtesting.runner import BacktestRunner
from app.domain.enums import Side
from app.execution.order_manager import OrderManager
from app.market_data.store import MarketDataStore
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
    om: OrderManager = request.app.state.order_manager
    items = [o.model_dump(mode="json") for o in om.list_orders(limit=limit)]
    return {"items": items, "next_cursor": None}


@router.post("/trades/open/{position_id}/close")
async def close_open_position(
    position_id: UUID,
    request: Request,
    session: SessionRecord = Depends(require_operator),  # noqa: B008
) -> dict[str, object]:
    """Strictly risk-reducing close-only operator action (zero order-creation route)."""
    pm: PortfolioManager = request.app.state.portfolio_manager
    om: OrderManager = request.app.state.order_manager
    store: MarketDataStore = request.app.state.market_store
    hub: WsConnectionHub = request.app.state.ws_hub

    pos = next((p for p in pm.list_open_positions() if p.position_id == position_id), None)
    if pos is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Open position {position_id} not found",
        )
    tick = next((t for t in store.list_prices() if t.symbol == pos.symbol), None)
    inst = store.get_instrument(pos.symbol)
    exit_price = (
        (tick.bid if pos.side == Side.BUY else tick.ask) if tick is not None else pos.entry_price
    )
    contract_size = inst.contract_size if inst is not None else Decimal("100000")
    rate = (
        (Decimal("1") / exit_price)
        if pos.symbol.startswith("USD") and not pos.symbol.endswith("USD") and exit_price > 0
        else Decimal("1")
    )
    order, trade = om.close_position_by_id(
        position_id=position_id,
        exit_price=exit_price,
        contract_size=contract_size,
        reason="manual_close",
        actor_id=session.user.username,
        quote_to_account_rate=rate,
    )
    await hub.broadcast("dashboard", "execution.order.updated", order.model_dump(mode="json"))
    await hub.broadcast(
        "dashboard", "portfolio.snapshot.updated", pm.snapshot().model_dump(mode="json")
    )
    return {"order": order.model_dump(mode="json"), "trade": trade.model_dump(mode="json")}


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
