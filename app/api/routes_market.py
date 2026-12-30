"""Read-only market data, technical analysis, session, and calendar REST routes (Phase 2)."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.analysis.snapshot import build_technical_snapshot
from app.domain.analysis import TechnicalSnapshotDTO
from app.domain.enums import Timeframe
from app.domain.market import (
    CandleEvent,
    EconomicEventDTO,
    InstrumentDTO,
    SessionStateDTO,
    TickEvent,
)
from app.market_data.calendar import EconomicCalendarGuard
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
def get_session_state() -> SessionStateDTO:
    cal = SessionCalendar()
    return cal.evaluate(datetime.now(UTC))


@router.get("/calendar/events", response_model=list[EconomicEventDTO])
def list_calendar_events(request: Request) -> list[EconomicEventDTO]:
    guard: EconomicCalendarGuard = request.app.state.calendar_guard
    return guard.list_events(as_of_utc=datetime.now(UTC), enforce_point_in_time=True)
