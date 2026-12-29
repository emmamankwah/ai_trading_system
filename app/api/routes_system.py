"""System health and immutable audit trail routes."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Query, Request

from app.db.audit import InMemoryAuditLog
from app.domain.api_models import (
    AuditEventsPageResponse,
    ComponentHealthDTO,
    ReconciliationStatusDTO,
    SystemHealthResponse,
)
from app.domain.enums import HealthLevel
from app.risk.kill_switch import KillSwitchController

router = APIRouter(prefix="/api/v1", tags=["system"])


@router.get("/system/health", response_model=SystemHealthResponse)
def system_health(request: Request) -> SystemHealthResponse:
    settings = request.app.state.settings
    ks: KillSwitchController = request.app.state.kill_switch
    audit: InMemoryAuditLog = request.app.state.audit_log
    chain_ok, _ = audit.verify_chain()
    now = datetime.now(UTC)

    return SystemHealthResponse(
        execution_mode=settings.execution_mode,
        demo_verified=False,
        live_trading_enabled=False,
        runtime_llm_enabled=False,
        leds={
            "mt5": HealthLevel.UNKNOWN,
            "feed": HealthLevel.UNKNOWN,
            "db": HealthLevel.HEALTHY if chain_ok else HealthLevel.DOWN,
            "risk": HealthLevel.HEALTHY if ks.effective_state else HealthLevel.UNKNOWN,
        },
        components=[
            ComponentHealthDTO(
                id="api",
                label="FastAPI Control Plane",
                level=HealthLevel.HEALTHY,
                last_heartbeat_utc=now,
                detail="127.0.0.1 loopback",
            ),
            ComponentHealthDTO(
                id="kill_switch",
                label="Emergency Kill Switch",
                level=HealthLevel.HEALTHY,
                last_heartbeat_utc=now,
                detail=f"state={ks.effective_state.value}",
            ),
            ComponentHealthDTO(
                id="mt5_gateway",
                label="MT5 Demo Gateway",
                level=HealthLevel.UNKNOWN,
                last_heartbeat_utc=None,
                detail="Deferred to Phase 4",
            ),
        ],
        ntp_skew_ms=0,
        account_login_masked=None,
        margin_mode=None,
        reconciliation=ReconciliationStatusDTO(status="NEVER"),
    )


@router.get("/audit/events", response_model=AuditEventsPageResponse)
def list_audit_events(
    request: Request,
    correlation_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> AuditEventsPageResponse:
    audit: InMemoryAuditLog = request.app.state.audit_log
    items = audit.list_events(correlation_id=correlation_id, limit=limit)
    return AuditEventsPageResponse(items=items, next_cursor=None)
