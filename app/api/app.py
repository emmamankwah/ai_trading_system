"""FastAPI application factory with security headers, strict Origin allowlist, and error handler."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sqlalchemy.ext.asyncio import AsyncEngine

from app.api.auth import AuthService, UserRecord, hash_password
from app.api.mailer import OtpMailer, create_otp_mailer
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
from app.db.auth_repo import PostgresAuthRepository
from app.db.base import create_engine_and_session
from app.domain.api_models import ApiErrorResponse
from app.domain.enums import KillSwitchState, Role
from app.execution.paper_sim import PaperSimulatorAdapter
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.calendar_feed import CalendarFeedWorker
from app.market_data.mt5_feed import MT5MarketFeedWorker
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
    otp_mailer: OtpMailer | None = None,
) -> FastAPI:
    """Create the Mission 001 FastAPI control-plane application."""
    cfg = settings or ApiControlSettings()
    audit = audit_log or InMemoryAuditLog()
    ks = kill_switch or KillSwitchController(
        sentinel_path=cfg.kill_switch_sentinel_path,
        audit_log=audit,
        initial_state=KillSwitchState.LOCKED_OUT,
    )
    db_engine: AsyncEngine | None = None
    if auth_service is not None:
        auth = auth_service
    elif cfg.database_url is not None:
        db_engine, session_maker = create_engine_and_session(cfg.database_url.get_secret_value())
        auth = AuthService(repo=PostgresAuthRepository(session_maker))
    else:
        auth = AuthService()

    mailer = otp_mailer or create_otp_mailer(cfg)
    seed_users: list[UserRecord] = []
    if cfg.operator_password_hash is not None:
        seed_users.append(
            UserRecord(
                user_id="usr_operator",
                username=cfg.operator_username,
                role=Role.OPERATOR,
                password_hash=cfg.operator_password_hash.get_secret_value(),
            )
        )
    if cfg.viewer_password_hash is not None:
        seed_users.append(
            UserRecord(
                user_id="usr_viewer",
                username=cfg.viewer_username,
                role=Role.VIEWER,
                password_hash=cfg.viewer_password_hash.get_secret_value(),
            )
        )
    if db_engine is None:
        for seed_user in seed_users:
            auth.register_user(seed_user)

    docs_url = "/docs" if cfg.app_env == "local_dev" else None
    redoc_url = "/redoc" if cfg.app_env == "local_dev" else None
    ws_hub = WsConnectionHub()
    market_store = MarketDataStore()
    calendar_guard = EconomicCalendarGuard()
    feed_worker: MT5MarketFeedWorker | None = None
    if cfg.mt5_market_feed_enabled:
        feed_worker = MT5MarketFeedWorker(
            gateway_url=cfg.mt5_gateway_url,
            market_store=market_store,
            ws_hub=ws_hub,
            poll_interval_seconds=cfg.mt5_poll_interval_seconds,
            backfill_bars=cfg.mt5_backfill_bars,
        )

    calendar_worker: CalendarFeedWorker | None = None
    if cfg.calendar_feed_enabled:
        allowed_currencies = {
            ccy
            for inst in market_store.list_instruments()
            if inst.is_active
            for ccy in (inst.base_ccy, inst.quote_ccy)
        } or {"EUR", "GBP", "USD", "JPY"}
        calendar_worker = CalendarFeedWorker(
            feed_url=cfg.calendar_feed_url,
            calendar_guard=calendar_guard,
            ws_hub=ws_hub,
            allowed_currencies=allowed_currencies,
            poll_interval_seconds=cfg.calendar_poll_interval_seconds,
        )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if db_engine is not None:
            for seed_user in seed_users:
                await auth.aregister_user(seed_user)
        tasks: list[asyncio.Task[None]] = []
        if feed_worker is not None:
            tasks.append(asyncio.create_task(feed_worker.run(), name="mt5-market-feed"))
        if calendar_worker is not None:
            tasks.append(asyncio.create_task(calendar_worker.run(), name="calendar-feed"))
        try:
            yield
        finally:
            if feed_worker is not None:
                feed_worker.stop()
            if calendar_worker is not None:
                calendar_worker.stop()
            for task in tasks:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            if db_engine is not None:
                await db_engine.dispose()

    app = FastAPI(
        title="AI Forex Control Plane (DEMO ONLY)",
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.audit_log = audit
    app.state.kill_switch = ks
    app.state.auth_service = auth
    app.state.otp_mailer = mailer
    app.state.ws_hub = ws_hub
    app.state.event_bus = AsyncIOEventBus()
    app.state.market_store = market_store
    app.state.market_feed_worker = feed_worker
    app.state.calendar_guard = calendar_guard
    app.state.calendar_feed_worker = calendar_worker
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
