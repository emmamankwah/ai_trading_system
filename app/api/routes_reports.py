"""Read-only demo trade execution report routes (`/api/v1/trades/reports/*`)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.domain.trade_report import TradeExecutionReportDTO
from app.execution.report_store import TradeReportStore

router = APIRouter(prefix="/api/v1/trades", tags=["reports"])


@router.get("/reports", response_model=dict[str, object])
def list_trade_reports(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    store: TradeReportStore = request.app.state.trade_report_store
    items = [r.model_dump(mode="json") for r in store.list_recent(limit=limit)]
    return {"items": items, "next_cursor": None}


@router.get("/reports/latest", response_model=TradeExecutionReportDTO)
def get_latest_trade_report(request: Request) -> TradeExecutionReportDTO:
    store: TradeReportStore = request.app.state.trade_report_store
    rep = store.latest()
    if rep is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No demo trade reports recorded yet"
        )
    return rep


@router.get("/reports/{correlation_id}", response_model=TradeExecutionReportDTO)
def get_trade_report_by_correlation(
    correlation_id: UUID, request: Request
) -> TradeExecutionReportDTO:
    store: TradeReportStore = request.app.state.trade_report_store
    rep = store.get(correlation_id)
    if rep is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trade report for correlation_id={correlation_id} not found",
        )
    return rep
