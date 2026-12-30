"""Read-only market data, technical analysis, session, and calendar REST routes (Phase 2)."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.analysis.snapshot import build_technical_snapshot
from app.domain.analysis import TechnicalSnapshotDTO
from app.domain.enums import Timeframe
from app.domain.market import (
    ActiveBlackoutDTO,
    CandleEvent,
    EconomicEventDTO,
    InstrumentDTO,
    NextBlackoutDTO,
    SessionStateDTO,
    TickEvent,
)
from app.market_data.calendar import EconomicCalendarGuard, compute_blackout_window
from app.market_data.sessions import SessionCalendar
from app.market_data.store import MarketDataStore

router = APIRouter(prefix="/api/v1", tags=["market"])

_SYMBOL_RE = re.compile(r"^[A-Z]{6}$")


@router.get("/market/pairs", response_model=list[InstrumentDTO])
def list_pairs(request: Request) -> list[InstrumentDTO]:
    store: MarketDataStore = request.app.state.market_store
    return store.list_instruments()


@router.get("/market/prices", response_model=list[TickEvent])
def list_prices(request: Request) -> list[TickEvent]:
    store: MarketDataStore = request.app.state.market_store
    return store.list_prices()


@router.get("/market/candles", response_model=list[CandleEvent])
def list_candles(
    request: Request,
    symbol: str = Query(...),
    timeframe: Timeframe = Query(default=Timeframe.M15),  # noqa: B008
    limit: int = Query(default=300, ge=1, le=1000),
) -> list[CandleEvent]:
    if not _SYMBOL_RE.match(symbol):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Symbol must be canonical 6-letter uppercase ISO format (e.g. EURUSD)",
        )
    store: MarketDataStore = request.app.state.market_store
    return store.get_candles(symbol, timeframe, limit=limit)


@router.get("/market/analysis/{symbol}", response_model=TechnicalSnapshotDTO)
def get_analysis(
    symbol: str,
    request: Request,
    timeframe: Timeframe = Query(default=Timeframe.M15),  # noqa: B008
) -> TechnicalSnapshotDTO:
    if not _SYMBOL_RE.match(symbol):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Symbol must be canonical 6-letter uppercase ISO format (e.g. EURUSD)",
        )
    store: MarketDataStore = request.app.state.market_store
    bars = store.get_candles(symbol, timeframe, limit=500)
    return build_technical_snapshot(symbol, timeframe, bars)


@router.get("/market/session", response_model=SessionStateDTO)
def get_session_state(request: Request) -> SessionStateDTO:
    now = datetime.now(UTC)
    cal = SessionCalendar()
    state = cal.evaluate(now)

    store: MarketDataStore = request.app.state.market_store
    currencies = {
        ccy
        for inst in store.list_instruments()
        if inst.is_active
        for ccy in (inst.base_ccy, inst.quote_ccy)
    } or {"EUR", "GBP", "USD", "JPY"}
    guard: EconomicCalendarGuard = request.app.state.calendar_guard

    active_blackout = state.active_blackout
    if active_blackout is None:
        ev = guard.is_blackout_active_any(currencies, now)
        if ev is not None:
            end = ev.blackout_end_utc or compute_blackout_window(ev)[1]
            active_blackout = ActiveBlackoutDTO(
                kind="NEWS",
                label=f"NEWS ({ev.currency}): {ev.title}",
                ends_at_utc=end,
            )

    next_blackout: NextBlackoutDTO | None = None
    upcoming = guard.next_blackout(currencies, now)
    if upcoming is not None:
        start = upcoming.blackout_start_utc or compute_blackout_window(upcoming)[0]
        next_blackout = NextBlackoutDTO(
            kind="NEWS",
            label=f"{upcoming.currency}: {upcoming.title}",
            starts_at_utc=start,
        )

    return state.model_copy(
        update={"active_blackout": active_blackout, "next_blackout": next_blackout}
    )


@router.get("/calendar/events", response_model=list[EconomicEventDTO])
def list_calendar_events(request: Request) -> list[EconomicEventDTO]:
    guard: EconomicCalendarGuard = request.app.state.calendar_guard
    return guard.list_events(as_of_utc=datetime.now(UTC), enforce_point_in_time=True)
