"""Read-only AI Engine intelligence, signal inspection, and LLM telemetry routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.domain.strategy import HybridSignalDTO
from app.execution.pipeline import AIEngineCoordinator

router = APIRouter(prefix="/api/v1", tags=["intelligence"])


@router.get("/signals", response_model=dict[str, object])
def list_signals(
    request: Request,
    symbol: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, object]:
    coord: AIEngineCoordinator = request.app.state.ai_coordinator
    items = [
        s.model_dump(mode="json")
        for s in coord.signals.list_recent(symbol=symbol, action=action, limit=limit)
    ]
    return {"items": items, "next_cursor": None}


@router.get("/signals/{correlation_id}", response_model=HybridSignalDTO)
def get_signal_detail(correlation_id: UUID, request: Request) -> HybridSignalDTO:
    coord: AIEngineCoordinator = request.app.state.ai_coordinator
    sig = coord.signals.get(correlation_id)
    if sig is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Signal correlation_id={correlation_id} not found",
        )
    return sig
