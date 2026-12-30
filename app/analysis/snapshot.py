"""Deterministic TechnicalSnapshotDTO builder from completed OHLC candles."""

from __future__ import annotations

import math

import pandas as pd

from app.analysis.indicators import ema, macd, rsi
from app.analysis.market_conditions import MarketConditionsAnalyzer
from app.analysis.support_resistance import SupportResistanceAnalyzer
from app.domain.analysis import TechnicalChecklistItem, TechnicalSnapshotDTO
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent


def _candles_to_df(bars: list[CandleEvent]) -> pd.DataFrame:
    rows = [
        {
            "open": float(b.open),
            "high": float(b.high),
            "low": float(b.low),
            "close": float(b.close),
            "volume": b.tick_volume,
        }
        for b in bars
        if b.is_complete
    ]
    return pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"])


def _is_finite(val: float | None) -> bool:
    return val is not None and math.isfinite(val)


def build_technical_snapshot(
    symbol: str,
    timeframe: Timeframe,
    bars: list[CandleEvent],
    *,
    bars_required: int = 200,
    analyzer_version: str = "phase2-v1",
) -> TechnicalSnapshotDTO:
    """Compute trend, volatility, market condition, checklist, and S/R zones.

    Uses strictly completed Bid OHLC candles (`is_complete=True`).
    Fails closed with `status="insufficient_data"` when fewer than `bars_required` bars exist.
    """
    completed = [b for b in bars if b.is_complete]
    if len(completed) < bars_required:
        return TechnicalSnapshotDTO(
            symbol=symbol,
            timeframe=timeframe,
            status="insufficient_data",
            bars_available=len(completed),
            bars_required=bars_required,
            analyzer_version=analyzer_version,
            candle_open_time_utc=completed[-1].open_time_utc if completed else None,
        )

    df = _candles_to_df(completed)
    mc = MarketConditionsAnalyzer().analyze(df)
    sr_zones = SupportResistanceAnalyzer().analyze(df, timeframe)[:8]

    close = df["close"]
    last_close = float(close.iloc[-1])
    ema20_last = float(ema(close, 20).iloc[-1])
    ema50_last = float(ema(close, 50).iloc[-1])
    ema200_last = float(ema(close, 200).iloc[-1])
    rsi_last = float(rsi(close, 14).iloc[-1])
    macd_hist_last = float(macd(close)["histogram"].iloc[-1])

    trend = str(mc.get("market_direction")) if mc.get("market_direction") is not None else None
    trend_strength = (
        str(mc.get("trend_strength")) if mc.get("trend_strength") is not None else None
    )
    vol_class = str(mc.get("volatility")) if mc.get("volatility") is not None else None
    condition = (
        str(mc.get("market_condition")) if mc.get("market_condition") is not None else None
    )

    checklist = [
        TechnicalChecklistItem(
            key="ema_20_above_50",
            passed=(ema20_last > ema50_last)
            if _is_finite(ema20_last) and _is_finite(ema50_last)
            else None,
            label="EMA 20 above EMA 50",
        ),
        TechnicalChecklistItem(
            key="close_above_ema_200",
            passed=(last_close > ema200_last)
            if _is_finite(last_close) and _is_finite(ema200_last)
            else None,
            label="Close above EMA 200",
        ),
        TechnicalChecklistItem(
            key="rsi_neutral_zone",
            passed=(30.0 <= rsi_last <= 70.0) if _is_finite(rsi_last) else None,
            label=f"RSI(14) within 30–70 ({rsi_last:.1f})" if _is_finite(rsi_last) else "RSI(14)",
        ),
        TechnicalChecklistItem(
            key="macd_bullish_hist",
            passed=(macd_hist_last > 0.0) if _is_finite(macd_hist_last) else None,
            label="MACD histogram positive",
        ),
        TechnicalChecklistItem(
            key="volatility_tradable",
            passed=(vol_class in {"low", "normal", "moderate", "medium"})
            if vol_class is not None
            else None,
            label=f"Volatility regime tradable ({vol_class or 'unknown'})",
        ),
    ]

    return TechnicalSnapshotDTO(
        symbol=symbol,
        timeframe=timeframe,
        status="ok",
        bars_available=len(completed),
        bars_required=bars_required,
        analyzer_version=analyzer_version,
        candle_open_time_utc=completed[-1].open_time_utc,
        trend=trend,
        trend_strength=trend_strength,
        volatility_class=vol_class,
        market_condition=condition,
        checklist=checklist,
        sr_zones=sr_zones,
    )
