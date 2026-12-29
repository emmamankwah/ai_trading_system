"""FastAPI application factory with security headers, strict Origin allowlist, and error handler."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.auth import AuthService, UserRecord, hash_password
from app.api.routes_auth import router as auth_router
from app.api.routes_market import router as market_router
from app.api.routes_safety import router as safety_router
from app.api.routes_system import router as system_router
from app.api.routes_trading import router as trading_router
from app.api.ws import WsConnectionHub
from app.api.ws import router as ws_router
from app.core.config import ApiControlSettings
from app.core.event_bus import AsyncIOEventBus
from app.db.audit import InMemoryAuditLog
from app.domain.api_models import ApiErrorResponse
from app.domain.enums import KillSwitchState, Role
from app.execution.paper_sim import PaperSimulatorAdapter
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.store import MarketDataStore
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController
from app.risk.policy import load_risk_policy


def create_app(
    settings: ApiControlSettings | None = None,
    auth_service: AuthService | None = None,
    kill_switch: KillSwitchController | None = None,
    audit_log: InMemoryAuditLog | None = None,
) -> FastAPI:
    """Create the Mission 001 FastAPI control-plane application."""
    cfg = settings or ApiControlSettings()
    audit = audit_log or InMemoryAuditLog()
    ks = kill_switch or KillSwitchController(
        sentinel_path=cfg.kill_switch_sentinel_path,
        audit_log=audit,
        initial_state=KillSwitchState.LOCKED_OUT,
    )
    auth = auth_service or AuthService()
    if cfg.operator_password_hash is not None:
        auth.register_user(
            UserRecord(
                user_id="usr_operator",
                username=cfg.operator_username,
                role=Role.OPERATOR,
                password_hash=cfg.operator_password_hash.get_secret_value(),
            )
        )
    if cfg.viewer_password_hash is not None:
        auth.register_user(
            UserRecord(
                user_id="usr_viewer",
                username=cfg.viewer_username,
                role=Role.VIEWER,
                password_hash=cfg.viewer_password_hash.get_secret_value(),
            )
        )

    docs_url = "/docs" if cfg.app_env == "local_dev" else None
    redoc_url = "/redoc" if cfg.app_env == "local_dev" else None
    app = FastAPI(
        title="AI Forex Control Plane (DEMO ONLY)",
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
    )
    app.state.settings = cfg
    app.state.audit_log = audit
    app.state.kill_switch = ks
    app.state.auth_service = auth
    app.state.ws_hub = WsConnectionHub()
    app.state.event_bus = AsyncIOEventBus()
    app.state.market_store = MarketDataStore()
    app.state.calendar_guard = EconomicCalendarGuard()
    risk_policy = load_risk_policy()
    risk_engine = DeterministicRiskEngine(
        policy=risk_policy,
        kill_switch=ks,
        execution_mode=cfg.execution_mode,
    )
    app.state.risk_engine = risk_engine
    app.state.paper_sim = PaperSimulatorAdapter(
        public_key=risk_engine.public_key,
        kill_switch=ks,
    )
    app.state.portfolio_manager = PortfolioManager(execution_mode=cfg.execution_mode)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-CSRF-Token", "Idempotency-Key"],
    )

    @app.middleware("http")
    async def security_headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        err = ApiErrorResponse(
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail),
            request_id=str(uuid4()),
        )
        return JSONResponse(status_code=exc.status_code, content=err.model_dump())

    # Forbidden endpoints (ZERO POST /api/v1/orders, ZERO PUT /api/v1/risk/policy).
    app.include_router(auth_router)
    app.include_router(market_router)
    app.include_router(trading_router)
    app.include_router(system_router)
    app.include_router(safety_router)
    app.include_router(ws_router)

    return app


def create_dev_demo_user_hash(password: str) -> str:
    """Helper for local tests and CLI provisioning (never hardcode passwords)."""
    return hash_password(password)
