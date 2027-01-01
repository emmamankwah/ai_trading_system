"""System health and immutable audit trail routes."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.auth import SessionRecord, require_operator
from app.api.ws import WsConnectionHub
from app.db.audit import InMemoryAuditLog
from app.domain.api_models import (
    AlertItemDTO,
    AuditEventsPageResponse,
    ComponentHealthDTO,
    ReconciliationStatusDTO,
    SystemHealthResponse,
)
from app.domain.enums import HealthLevel, KillSwitchState
from app.market_data.calendar_feed import CalendarFeedWorker
from app.market_data.mt5_feed import MT5MarketFeedWorker
from app.market_data.sessions import SessionCalendar
from app.market_data.store import MarketDataStore
from app.monitoring.alerts import AlertManager
from app.monitoring.reconciliation import ReconciliationService
from app.risk.kill_switch import KillSwitchController

router = APIRouter(prefix="/api/v1", tags=["system"])


def _risk_led_for(state: KillSwitchState) -> HealthLevel:
    if state == KillSwitchState.ARMED:
        return HealthLevel.HEALTHY
    if state == KillSwitchState.EMERGENCY_FLATTEN:
        return HealthLevel.DOWN
    return HealthLevel.DEGRADED


@router.get("/system/health", response_model=SystemHealthResponse)
def system_health(request: Request) -> SystemHealthResponse:
    settings = request.app.state.settings
    ks: KillSwitchController = request.app.state.kill_switch
    audit: InMemoryAuditLog = request.app.state.audit_log
    market_store: MarketDataStore = request.app.state.market_store
    feed_worker: MT5MarketFeedWorker | None = getattr(
        request.app.state, "market_feed_worker", None
    )
    cal_worker: CalendarFeedWorker | None = getattr(
        request.app.state, "calendar_feed_worker", None
    )

    chain_ok, _ = audit.verify_chain()
    now = datetime.now(UTC)

    # 1. MT5 Gateway LED & 6-point Demo verification
    demo_verified = False
    demo_verification: list[dict[str, object]] | None = None
    account_login_masked: str | None = None
    margin_mode: str | None = None
    mt5_hb: datetime | None = None
    if feed_worker is None:
        mt5_led = HealthLevel.UNKNOWN
        mt5_detail = "MT5 feed disabled (API_MT5_MARKET_FEED_ENABLED=false)"
    else:
        snap = feed_worker.health_snapshot()
        demo_verification = snap.demo_checks
        account_login_masked = snap.account_login_masked
        margin_mode = snap.margin_mode
        mt5_hb = snap.last_gateway_ok_utc
        hb_age = (now - mt5_hb).total_seconds() if mt5_hb is not None else None
        if snap.gateway_reachable and snap.demo_verified and hb_age is not None and hb_age <= 30.0:
            mt5_led = HealthLevel.HEALTHY
            demo_verified = True
            mt5_detail = f"DEMO verified ({snap.account_login_masked or 'masked'})"
        elif snap.demo_verified and hb_age is not None and hb_age <= 90.0:
            mt5_led = HealthLevel.DEGRADED
            demo_verified = True
            mt5_detail = f"Gateway heartbeat stale ({hb_age:.0f}s)"
        elif snap.last_error:
            mt5_led = HealthLevel.DOWN
            demo_verified = False
            mt5_detail = snap.last_error
        else:
            mt5_led = HealthLevel.DEGRADED
            demo_verified = False
            mt5_detail = "Awaiting gateway health check"

    # 2. Market Data Feed LED (freshness vs session-aware threshold)
    ticks = market_store.list_prices()
    latest_tick_ts = max((t.ts_utc.astimezone(UTC) for t in ticks), default=None)
    stale_limit = SessionCalendar().stale_threshold_seconds(now) * 3
    if latest_tick_ts is not None:
        tick_age = (now - latest_tick_ts).total_seconds()
        if tick_age <= stale_limit:
            feed_led = HealthLevel.HEALTHY
            feed_detail = f"{len(ticks)} active pair(s), latest {tick_age:.1f}s ago"
        else:
            feed_led = HealthLevel.DEGRADED
            feed_detail = f"{len(ticks)} pair(s), latest tick {tick_age:.0f}s ago"
    elif feed_worker is not None:
        snap = feed_worker.health_snapshot()
        if snap.backfilled_bars > 0:
            feed_led = HealthLevel.DEGRADED
            feed_detail = f"{snap.backfilled_bars} bars backfilled; awaiting ticks"
        elif snap.last_error:
            feed_led = HealthLevel.DOWN
            feed_detail = snap.last_error
        else:
            feed_led = HealthLevel.DEGRADED
            feed_detail = "Feed worker starting"
    else:
        feed_led = HealthLevel.UNKNOWN
        feed_detail = "Market feed disabled"

    # 3. DB / Audit Chain LED & Risk LED
    db_led = HealthLevel.HEALTHY if chain_ok else HealthLevel.DOWN
    risk_led = _risk_led_for(ks.effective_state)

    # 4. Calendar Feed Component
    if cal_worker is None:
        cal_led = HealthLevel.UNKNOWN
        cal_hb: datetime | None = None
        cal_detail = "Calendar feed disabled"
    else:
        csnap = cal_worker.health_snapshot()
        cal_hb = csnap.last_refresh_utc
        if csnap.last_refresh_utc is not None and not csnap.last_error:
            cal_led = HealthLevel.HEALTHY
            cal_detail = f"{csnap.events_count} event(s) loaded"
        elif csnap.last_refresh_utc is not None and csnap.last_error:
            cal_led = HealthLevel.DEGRADED
            cal_detail = csnap.last_error
        elif csnap.last_error:
            cal_led = HealthLevel.DOWN
            cal_detail = csnap.last_error
        else:
            cal_led = HealthLevel.DEGRADED
            cal_detail = "Awaiting first calendar fetch"

    return SystemHealthResponse(
        execution_mode=settings.execution_mode,
        demo_verified=demo_verified,
        live_trading_enabled=False,
        runtime_llm_enabled=False,
        leds={
            "mt5": mt5_led,
            "feed": feed_led,
            "db": db_led,
            "risk": risk_led,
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
                level=risk_led,
                last_heartbeat_utc=now,
                detail=f"state={ks.effective_state.value}",
            ),
            ComponentHealthDTO(
                id="risk_engine",
                label="Deterministic Risk Engine",
                level=risk_led,
                last_heartbeat_utc=now,
                detail="Gates 0-9 active (zero-LLM)",
            ),
            ComponentHealthDTO(
                id="mt5_gateway",
                label="MT5 Demo Gateway",
                level=mt5_led,
                last_heartbeat_utc=mt5_hb,
                detail=mt5_detail,
            ),
            ComponentHealthDTO(
                id="market_feed",
                label="Market Data Feed",
                level=feed_led,
                last_heartbeat_utc=latest_tick_ts,
                detail=feed_detail,
            ),
            ComponentHealthDTO(
                id="calendar_feed",
                label="Economic Calendar Feed",
                level=cal_led,
                last_heartbeat_utc=cal_hb,
                detail=cal_detail,
            ),
        ],
        ntp_skew_ms=0,
        demo_verification=demo_verification,
        account_login_masked=account_login_masked,
        margin_mode=margin_mode,
        reconciliation=_build_reconciliation_dto(request),
    )


def _build_reconciliation_dto(request: Request) -> ReconciliationStatusDTO:
    rec: ReconciliationService | None = getattr(request.app.state, "reconciliation_service", None)
    if rec is None or rec.last_outcome is None:
        return ReconciliationStatusDTO(status="NEVER")
    out = rec.last_outcome
    return ReconciliationStatusDTO(
        last_run_utc=out.checked_at_utc,
        status="OK" if out.matched else "MISMATCH",
    )


@router.get("/alerts", response_model=list[AlertItemDTO])
def list_alerts(
    request: Request,
    limit: int = Query(default=25, ge=1, le=200),
) -> list[AlertItemDTO]:
    alerts: AlertManager | None = getattr(request.app.state, "alert_manager", None)
    if alerts is None:
        return []
    return alerts.list_alerts(limit=limit)


@router.post("/alerts/{alert_id}/ack", response_model=AlertItemDTO)
async def ack_alert(
    alert_id: str,
    request: Request,
    session: SessionRecord = Depends(require_operator),  # noqa: B008
) -> AlertItemDTO:
    alerts: AlertManager | None = getattr(request.app.state, "alert_manager", None)
    if alerts is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Alert {alert_id} not found"
        )
    updated = alerts.acknowledge(alert_id, actor_id=session.user.username)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"Alert {alert_id} not found"
        )
    hub: WsConnectionHub = request.app.state.ws_hub
    await hub.broadcast("dashboard", "alert.updated", updated.model_dump(mode="json"))
    return updated


@router.get("/audit/events", response_model=AuditEventsPageResponse)
def list_audit_events(
    request: Request,
    correlation_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> AuditEventsPageResponse:
    audit: InMemoryAuditLog = request.app.state.audit_log
    items = audit.list_events(correlation_id=correlation_id, limit=limit)
    return AuditEventsPageResponse(items=items, next_cursor=None)
