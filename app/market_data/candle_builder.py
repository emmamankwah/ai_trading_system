"""Tick-to-candle Bid OHLC aggregator with spread capture and completed-bar invariant."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.domain.enums import Timeframe
from app.domain.market import CandleEvent, TickEvent

_TIMEFRAME_SECONDS: dict[Timeframe, int] = {
    Timeframe.M1: 60,
    Timeframe.M5: 300,
    Timeframe.M15: 900,
    Timeframe.H1: 3600,
    Timeframe.H4: 14400,
    Timeframe.D1: 86400,
}


def floor_candle_time(ts_utc: datetime, timeframe: Timeframe) -> datetime:
    """Align a UTC timestamp down to the opening boundary of `timeframe`."""
    secs = _TIMEFRAME_SECONDS[timeframe]
    epoch = int(ts_utc.astimezone(UTC).timestamp())
    aligned = epoch - (epoch % secs)
    return datetime.fromtimestamp(aligned, tz=UTC)


class _MutableBar:
    def __init__(
        self,
        symbol: str,
        timeframe: Timeframe,
        open_time: datetime,
        tick: TickEvent,
        pts: int,
    ) -> None:
        self.symbol = symbol
        self.timeframe = timeframe
        self.open_time = open_time
        self.open = tick.bid
        self.high = tick.bid
        self.low = tick.bid
        self.close = tick.bid
        self.tick_volume = 1
        self.spread_open_pts = pts
        self.spread_max_pts = pts
        self.spread_close_pts = pts

    def update(self, tick: TickEvent, pts: int) -> None:
        if tick.bid > self.high:
            self.high = tick.bid
        if tick.bid < self.low:
            self.low = tick.bid
        self.close = tick.bid
        self.tick_volume += 1
        if pts > self.spread_max_pts:
            self.spread_max_pts = pts
        self.spread_close_pts = pts

    def to_event(self, *, is_complete: bool) -> CandleEvent:
        return CandleEvent(
            symbol=self.symbol,
            timeframe=self.timeframe,
            open_time_utc=self.open_time,
            open=self.open,
            high=self.high,
            low=self.low,
            close=self.close,
            tick_volume=self.tick_volume,
            spread_open_pts=self.spread_open_pts,
            spread_max_pts=self.spread_max_pts,
            spread_close_pts=self.spread_close_pts,
            spread_quality="tick_agg",
            is_complete=is_complete,
        )


class CandleBuilder:
    """Builds Bid OHLC bars from valid ticks without forward-filling gaps."""

    def __init__(self, timeframe: Timeframe, point_size: Decimal = Decimal("0.00001")) -> None:
        self._timeframe = timeframe
        self._point_size = point_size
        self._forming: dict[str, _MutableBar] = {}

    def ingest_tick(self, tick: TickEvent) -> CandleEvent | None:
        """Ingest a valid tick. Returns a closed `CandleEvent` when a bar rolls over."""
        bucket = floor_candle_time(tick.ts_utc, self._timeframe)
        pts = int((tick.ask - tick.bid) / self._point_size)
        current = self._forming.get(tick.symbol)

        if current is None:
            self._forming[tick.symbol] = _MutableBar(
                tick.symbol, self._timeframe, bucket, tick, pts
            )
            return None

        if bucket == current.open_time:
            current.update(tick, pts)
            return None

        closed = current.to_event(is_complete=True)
        self._forming[tick.symbol] = _MutableBar(tick.symbol, self._timeframe, bucket, tick, pts)
        return closed

    def get_forming(self, symbol: str) -> CandleEvent | None:
        """Return the current unclosed forming bar (`is_complete=False`)."""
        bar = self._forming.get(symbol)
        return bar.to_event(is_complete=False) if bar is not None else None
