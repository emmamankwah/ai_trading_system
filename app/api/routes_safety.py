"""Safety & Kill Switch control routes (4-state fail-closed + RBAC + step-up reauth)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.api.auth import AuthService, SessionRecord, require_operator
from app.api.ws import WsConnectionHub
from app.domain.enums import KillSwitchState
from app.domain.events import InvalidTransitionError, SafetyInvariantError
from app.domain.risk import (
    KillSwitchRearmRequest,
    KillSwitchStatusDTO,
    KillSwitchTripRequest,
    RearmPreflightDTO,
)
from app.domain.strategy import HitlApprovalDTO, HitlDecisionRequest, HitlDecisionResponseDTO
from app.execution.order_manager import OrderManager
from app.execution.pipeline import AIEngineCoordinator
from app.market_data.store import MarketDataStore
from app.risk.kill_switch import KillSwitchController

router = APIRouter(prefix="/api/v1/safety", tags=["safety"])


@router.get("/kill-switch", response_model=KillSwitchStatusDTO)
def get_kill_switch(request: Request) -> KillSwitchStatusDTO:
    ks: KillSwitchController = request.app.state.kill_switch
    return ks.status()


@router.get("/kill-switch/preflight", response_model=RearmPreflightDTO)
def get_rearm_preflight(request: Request) -> RearmPreflightDTO:
    ks: KillSwitchController = request.app.state.kill_switch
    return ks.evaluate_preflight()


@router.post("/kill-switch/trip", response_model=KillSwitchStatusDTO)
async def trip_kill_switch(
    body: KillSwitchTripRequest,
    request: Request,
    session: SessionRecord = Depends(require_operator),  # noqa: B008
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> KillSwitchStatusDTO:
    ks: KillSwitchController = request.app.state.kill_switch
    hub: WsConnectionHub = request.app.state.ws_hub
    try:
        updated = ks.trip(
            target_state=body.target_state,
            actor_id=session.user.username,
            trigger_source="operator_api",
            reason=body.reason,
            idempotency_key=idempotency_key,
        )
    except (SafetyInvariantError, InvalidTransitionError) as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await hub.broadcast("dashboard", "system.killswitch.changed", updated.model_dump(mode="json"))
    if updated.state == KillSwitchState.EMERGENCY_FLATTEN:
        om: OrderManager | None = getattr(request.app.state, "order_manager", None)
        store: MarketDataStore | None = getattr(request.app.state, "market_store", None)
        if om is not None and store is not None:
            prices = {t.symbol: (t.bid, t.ask) for t in store.list_prices()}
            contracts = {i.symbol: i.contract_size for i in store.list_instruments()}
            om.emergency_flatten_all(
                prices_by_symbol=prices,
                contract_sizes=contracts,
                actor_id=session.user.username,
            )
    return updated


@router.post("/kill-switch/rearm", response_model=KillSwitchStatusDTO)
async def rearm_kill_switch(
    body: KillSwitchRearmRequest,
    request: Request,
    session: SessionRecord = Depends(require_operator),  # noqa: B008
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> KillSwitchStatusDTO:
    auth_service: AuthService = request.app.state.auth_service
    if not await auth_service.aconsume_stepup_reauth(session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Fresh single-use step-up re-authentication required (/api/v1/auth/reauth)",
        )
    ks: KillSwitchController = request.app.state.kill_switch
    hub: WsConnectionHub = request.app.state.ws_hub
    try:
        updated = ks.rearm(
            actor_id=session.user.username,
            note=body.note,
            phrase=body.phrase,
            idempotency_key=idempotency_key,
        )
    except (SafetyInvariantError, InvalidTransitionError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    await hub.broadcast("dashboard", "system.killswitch.changed", updated.model_dump(mode="json"))
    return updated


@router.get("/approvals", response_model=list[HitlApprovalDTO])
def list_pending_approvals(request: Request) -> list[HitlApprovalDTO]:
    coord: AIEngineCoordinator = request.app.state.ai_coordinator
    return coord.approvals.list_active()


@router.post("/approvals/{proposal_id}/decision", response_model=HitlDecisionResponseDTO)
async def decide_pending_approval(
    proposal_id: UUID,
    body: HitlDecisionRequest,
    request: Request,
    session: SessionRecord = Depends(require_operator),  # noqa: B008
) -> HitlDecisionResponseDTO:
    coord: AIEngineCoordinator = request.app.state.ai_coordinator
    hub: WsConnectionHub = request.app.state.ws_hub
    result = await coord.resolve_hitl_decision(
        proposal_id=proposal_id,
        decision=body.decision,
        actor_id=session.user.username,
        reason=body.reason,
    )
    await hub.broadcast("dashboard", "safety.approval.resolved", result.model_dump(mode="json"))
    return result
