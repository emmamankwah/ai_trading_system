"""Deterministic Zone 1 Data Quality & Stale Rejection Gate (Mission 001 §6.3)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from app.domain.market import DataValidationResult, TickEvent


class DataQualityValidator:
    """Validates quote ticks for structural sanity, freshness, monotonicity, and flash spikes."""

    def __init__(self, *, future_skew_tolerance_sec: float = 5.0) -> None:
        self._future_skew_sec = future_skew_tolerance_sec
        self._last_ts: dict[str, datetime] = {}
        self._last_mid: dict[str, Decimal] = {}
        self._pending_spike: dict[str, tuple[Decimal, datetime]] = {}

    def validate_tick(
        self,
        tick: TickEvent,
        *,
        now_utc: datetime,
        max_age_seconds: int = 5,
        median_spread: Decimal | None = None,
        atr_m1: Decimal | None = None,
    ) -> DataValidationResult:
        """Validate a single incoming tick. Returns reject/quarantine reason on failure."""
        if not tick.bid.is_finite() or not tick.ask.is_finite():
            return DataValidationResult(is_valid=False, reject_reason="NON_FINITE_PRICE")
        if tick.bid <= 0 or tick.ask <= 0:
            return DataValidationResult(is_valid=False, reject_reason="INVALID_PRICE")
        if tick.ask < tick.bid:
            return DataValidationResult(is_valid=False, reject_reason="CROSSED_QUOTE")
        if tick.ts_utc.tzinfo is None:
            return DataValidationResult(is_valid=False, reject_reason="NAIVE_TIMESTAMP")

        ts = tick.ts_utc.astimezone(UTC)
        now = now_utc.astimezone(UTC)

        if (ts - now).total_seconds() > self._future_skew_sec:
            return DataValidationResult(is_valid=False, reject_reason="FUTURE_TIMESTAMP")
        if (now - ts).total_seconds() > max_age_seconds:
            return DataValidationResult(is_valid=False, reject_reason="STALE_TICK")

        prev_ts = self._last_ts.get(tick.symbol)
        if prev_ts is not None and ts <= prev_ts:
            return DataValidationResult(is_valid=False, reject_reason="NON_MONOTONIC_TIMESTAMP")

        mid = (tick.bid + tick.ask) / Decimal("2")
        prev_mid = self._last_mid.get(tick.symbol)
        if prev_mid is not None and (median_spread is not None or atr_m1 is not None):
            spread_thr = (median_spread or Decimal("0")) * Decimal("10")
            atr_thr = (atr_m1 or Decimal("0")) * Decimal("3")
            threshold = max(spread_thr, atr_thr)
            if threshold > 0 and abs(mid - prev_mid) > threshold:
                pending = self._pending_spike.get(tick.symbol)
                if pending is not None and (ts - pending[1]).total_seconds() <= 1.0:
                    # Confirmed by 2nd tick within 1s -> accept
                    self._pending_spike.pop(tick.symbol, None)
                else:
                    self._pending_spike[tick.symbol] = (mid, ts)
                    return DataValidationResult(
                        is_valid=False,
                        quarantined=True,
                        reject_reason="ANOMALOUS_PRICE_SPIKE",
                    )

        self._last_ts[tick.symbol] = ts
        self._last_mid[tick.symbol] = mid
        return DataValidationResult(is_valid=True)
