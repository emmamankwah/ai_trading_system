"""Read-only AI Engine intelligence, signal inspection, and LLM telemetry routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.domain.api_models import IntelligenceStatusDTO, LlmBudgetStatusDTO, LlmUsageSummaryDTO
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


@router.get("/intelligence/status", response_model=IntelligenceStatusDTO)
def get_intelligence_status(request: Request) -> IntelligenceStatusDTO:
    coord: AIEngineCoordinator = request.app.state.ai_coordinator
    art = coord.ml_agent.inference_service.artifact
    ml_status = "ok" if art is not None else "model_unavailable"
    return IntelligenceStatusDTO(
        runtime_llm_enabled=False,
        automation_mode=coord.automation_mode,
        active_strategies=[coord.strategy_generator.strategy_id],
        evaluator_id=coord.strategy_evaluator.evaluator_id,
        ml_model_name=art.metadata.model_name if art is not None else None,
        ml_model_version=art.metadata.model_version if art is not None else None,
        ml_status=ml_status,  # type: ignore[arg-type]
        signals_count=coord.signals.count,
        pending_approvals_count=len(coord.approvals.list_active()),
    )


@router.get("/telemetry/llm/budget-status", response_model=LlmBudgetStatusDTO)
def get_llm_budget_status(request: Request) -> LlmBudgetStatusDTO:
    coord: AIEngineCoordinator = request.app.state.ai_coordinator
    return coord.llm_gateway.budget_status()


@router.get("/telemetry/llm/summary", response_model=LlmUsageSummaryDTO)
def get_llm_usage_summary(request: Request) -> LlmUsageSummaryDTO:
    coord: AIEngineCoordinator = request.app.state.ai_coordinator
    return coord.llm_gateway.usage_summary(
        tier0_template_explanations=coord.explainer.generated_count
    )
