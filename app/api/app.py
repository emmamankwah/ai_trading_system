"""FastAPI application factory with security headers, strict Origin allowlist, and error handler."""

from __future__ import annotations

import asyncio
import base64
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncEngine

from app.analysis.service import TechnicalAnalysisService
from app.api.auth import AuthService, UserRecord, hash_password
from app.api.mailer import OtpMailer, create_otp_mailer
from app.api.routes_auth import router as auth_router
from app.api.routes_intelligence import router as intelligence_router
from app.api.routes_market import router as market_router
from app.api.routes_reports import router as reports_router
from app.api.routes_safety import router as safety_router
from app.api.routes_system import router as system_router
from app.api.routes_trading import router as trading_router
from app.api.ws import WsConnectionHub
from app.api.ws import router as ws_router
from app.core.config import ApiControlSettings
from app.core.event_bus import AsyncIOEventBus
from app.db.audit import AuditLogProtocol, InMemoryAuditLog
from app.db.audit_repo import PersistentAuditLog
from app.db.auth_repo import PostgresAuthRepository
from app.db.base import create_engine_and_session
from app.db.trading_repo import PersistentTradingRepository, TradingRepository
from app.domain.api_models import ApiErrorResponse
from app.domain.enums import ExecutionMode, KillSwitchState, OrderStatus, Role, Timeframe
from app.execution.adapter import ExecutionAdapter
from app.execution.mt5_adapter import MT5DemoAdapter
from app.execution.order_manager import OrderManager
from app.execution.paper_sim import PaperSimulatorAdapter
from app.execution.pipeline import AIEngineCoordinator
from app.execution.position_monitor import PaperPositionMonitor
from app.execution.report_store import TradeReportStore
from app.market_data.calendar import EconomicCalendarGuard
from app.market_data.calendar_feed import CalendarFeedWorker
from app.market_data.mt5_feed import MT5MarketFeedWorker
from app.market_data.store import MarketDataStore
from app.monitoring.alerts import AlertManager
from app.monitoring.reconciliation import ReconciliationService
from app.portfolio.manager import PortfolioManager
from app.risk.engine import DeterministicRiskEngine
from app.risk.kill_switch import KillSwitchController, PreflightContext
from app.risk.policy import load_risk_policy


def create_app(
    settings: ApiControlSettings | None = None,
    auth_service: AuthService | None = None,
    kill_switch: KillSwitchController | None = None,
    audit_log: AuditLogProtocol | None = None,
    otp_mailer: OtpMailer | None = None,
    trading_repo: TradingRepository | None = None,
) -> FastAPI:
    """Create the Mission 001 FastAPI control-plane application."""
    cfg = settings or ApiControlSettings()
    effective_db_url = cfg.effective_database_url()
    persistent_audit: PersistentAuditLog | None = None
    if audit_log is not None:
        audit: AuditLogProtocol = audit_log
    elif effective_db_url is not None:
        persistent_audit = PersistentAuditLog(effective_db_url.get_secret_value())
        audit = persistent_audit
    else:
        audit = InMemoryAuditLog()

    persistent_trading: PersistentTradingRepository | None = None
    if trading_repo is not None:
        resolved_trading_repo: TradingRepository | None = trading_repo
    elif effective_db_url is not None:
        persistent_trading = PersistentTradingRepository(effective_db_url.get_secret_value())
        resolved_trading_repo = persistent_trading
    else:
        resolved_trading_repo = None

    ks = kill_switch or KillSwitchController(
        sentinel_path=cfg.kill_switch_sentinel_path,
        audit_log=audit,
        initial_state=KillSwitchState.LOCKED_OUT,
    )
    db_engine: AsyncEngine | None = None
    if auth_service is not None:
        auth = auth_service
    elif effective_db_url is not None:
        db_engine, session_maker = create_engine_and_session(effective_db_url.get_secret_value())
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
    event_bus = AsyncIOEventBus()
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
            event_bus=event_bus,
            execution_mode=cfg.execution_mode,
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
            if persistent_trading is not None:
                persistent_trading.close()
            if persistent_audit is not None:
                persistent_audit.close()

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
    app.state.event_bus = event_bus
    app.state.market_store = market_store
    app.state.market_feed_worker = feed_worker
    app.state.calendar_guard = calendar_guard
    app.state.calendar_feed_worker = calendar_worker
    risk_policy = load_risk_policy()
    if persistent_trading is not None:
        persistent_trading.ensure_risk_policy(
            policy_version_id=risk_policy.policy_version_id,
            limits_json=risk_policy.model_dump(mode="json"),
            approved_by_human=risk_policy.approved_by_human,
            is_active=True,
        )
    signing_key: Ed25519PrivateKey | None = None
    if cfg.risk_signing_private_key_b64 is not None:
        raw_priv = base64.b64decode(cfg.risk_signing_private_key_b64.get_secret_value())
        signing_key = Ed25519PrivateKey.from_private_bytes(raw_priv)
    mt5_adapter: MT5DemoAdapter | None = None
    if cfg.execution_mode == ExecutionMode.DEMO_MT5 and cfg.mt5_ipc_auth_token is not None:
        mt5_adapter = MT5DemoAdapter(
            gateway_url=cfg.mt5_gateway_url,
            ipc_auth_token=cfg.mt5_ipc_auth_token.get_secret_value(),
            timeout_seconds=3.0,
        )
    account_login = cfg.mt5_account_login
    if not account_login and mt5_adapter is not None:
        try:
            acct = mt5_adapter.get_account()
            if acct.get("account_login") is not None:
                account_login = str(acct["account_login"])
        except Exception:
            account_login = None
    if not account_login:
        account_login = "DEMO_MT5" if cfg.execution_mode == ExecutionMode.DEMO_MT5 else "PAPER_SIM"
    risk_engine = DeterministicRiskEngine(
        policy=risk_policy,
        kill_switch=ks,
        execution_mode=cfg.execution_mode,
        signing_key=signing_key,
        account_login=account_login,
    )
    app.state.risk_engine = risk_engine
    paper_sim = PaperSimulatorAdapter(
        public_key=risk_engine.public_key,
        kill_switch=ks,
    )
    app.state.paper_sim = paper_sim
    exec_adapter: ExecutionAdapter = mt5_adapter if mt5_adapter is not None else paper_sim
    app.state.execution_adapter = exec_adapter
    portfolio_manager = PortfolioManager(execution_mode=cfg.execution_mode)
    app.state.portfolio_manager = portfolio_manager
    order_manager = OrderManager(
        adapter=exec_adapter,
        portfolio_manager=portfolio_manager,
        audit_log=audit,
        trading_repo=resolved_trading_repo,
        broker_account_id=account_login,
    )
    app.state.order_manager = order_manager
    app.state.trading_repo = resolved_trading_repo
    ta_service = TechnicalAnalysisService(
        market_store=market_store,
        event_bus=event_bus,
        timeframes=(Timeframe.M15, Timeframe.H1),
    )
    position_monitor = PaperPositionMonitor(
        market_store=market_store,
        portfolio_manager=portfolio_manager,
        order_manager=order_manager,
        event_bus=event_bus,
        on_sl_hit=risk_engine.record_sl_hit,
    )
    async def _notify_dashboard(event_type: str, payload: dict[str, object]) -> None:
        await ws_hub.broadcast("dashboard", event_type, payload)

    ai_coordinator = AIEngineCoordinator(
        market_store=market_store,
        event_bus=event_bus,
        risk_engine=risk_engine,
        order_manager=order_manager,
        portfolio_manager=portfolio_manager,
        kill_switch=ks,
        calendar_guard=calendar_guard,
        automation_mode=cfg.automation_mode,
        notify_dashboard=_notify_dashboard,
        trading_repo=resolved_trading_repo,
    )
    ta_service.register()
    position_monitor.register()
    ai_coordinator.register()
    app.state.ta_service = ta_service
    app.state.position_monitor = position_monitor
    app.state.ai_coordinator = ai_coordinator
    alert_manager = AlertManager()
    reconciliation_service = ReconciliationService()
    trade_report_store = TradeReportStore()
    for report_path in (
        Path("data/reports/first_trade_telemetry.json"),
        Path("data/reports/mt5_demo_trade_telemetry.json"),
    ):
        if report_path.exists():
            trade_report_store.load_json_file(report_path)
    app.state.alert_manager = alert_manager
    app.state.reconciliation_service = reconciliation_service
    app.state.trade_report_store = trade_report_store

    def _preflight_ctx() -> PreflightContext:
        pf = portfolio_manager.snapshot()
        dd_ok = (
            pf.daily_dd_pct < risk_policy.daily_dd_limit_pct
            and pf.weekly_dd_pct < risk_policy.weekly_dd_limit_pct
            and pf.max_dd_pct < risk_policy.max_dd_limit_pct
        )
        feed_snap = feed_worker.health_snapshot() if feed_worker is not None else None
        if feed_snap is not None and cfg.execution_mode == ExecutionMode.DEMO_MT5:
            feeds_fresh = (
                feed_snap.gateway_reachable
                and feed_snap.last_tick_utc is not None
                and (datetime.now(UTC) - feed_snap.last_tick_utc).total_seconds() <= 15.0
            )
        else:
            feeds_fresh = True
        unreconciled = sum(
            1
            for order in order_manager.list_orders(limit=200)
            if order.status == OrderStatus.UNKNOWN_RECONCILING
        )
        recon_out = reconciliation_service.last_outcome
        if recon_out is not None and not recon_out.matched:
            unreconciled += len(recon_out.unmapped_broker_tickets) + len(
                recon_out.missing_broker_tickets
            )
        return PreflightContext(
            execution_mode_label=cfg.execution_mode.value,
            mt5_demo_verified=(feed_snap.demo_verified if feed_snap is not None else None),
            feeds_fresh=feeds_fresh,
            drawdown_within_limits=dd_ok,
            unreconciled_orders_count=unreconciled,
            ntp_skew_ms=0,
        )

    ks.set_preflight_provider(_preflight_ctx)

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
    app.include_router(intelligence_router)
    app.include_router(market_router)
    app.include_router(reports_router)
    app.include_router(trading_router)
    app.include_router(system_router)
    app.include_router(safety_router)
    app.include_router(ws_router)

    return app


def create_dev_demo_user_hash(password: str) -> str:
    """Helper for local tests and CLI provisioning (never hardcode passwords)."""
    return hash_password(password)
