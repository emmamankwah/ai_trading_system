"""Deterministic Support & Resistance shaded-zone analyzer (Phase 2).

Follows docs/modules/analysis/support_resistance.md:
- Consumes validated completed OHLC candles only (zero look-ahead bias).
- Emits shaded price zones (`zone_low`, `zone_high`, `touches`, `strength`, `timeframe`).
"""

from __future__ import annotations

from decimal import Decimal

import pandas as pd

from app.analysis.validation import validate_ohlc
from app.domain.analysis import SupportResistanceZone
from app.domain.enums import Timeframe


class SupportResistanceAnalyzer:
    """Clusters confirmed fractal swing highs/lows into shaded S/R price zones."""

    def __init__(
        self,
        *,
        pivot_window: int = 3,
        zone_tolerance_pct: float = 0.0015,
        min_touches: int = 2,
    ) -> None:
        if pivot_window < 1:
            raise ValueError("pivot_window must be >= 1")
        if zone_tolerance_pct <= 0:
            raise ValueError("zone_tolerance_pct must be > 0")
        if min_touches < 1:
            raise ValueError("min_touches must be >= 1")
        self._pivot_window = pivot_window
        self._tolerance_pct = zone_tolerance_pct
        self._min_touches = min_touches

    def analyze(self, df: pd.DataFrame, timeframe: Timeframe) -> list[SupportResistanceZone]:
        """Identify shaded support and resistance zones from completed OHLC bars."""
        clean = validate_ohlc(df)
        w = self._pivot_window
        n = len(clean)
        if n < (2 * w + 1):
            return []

        highs = clean["high"].to_numpy(dtype=float)
        lows = clean["low"].to_numpy(dtype=float)

        resistance_pivots: list[float] = []
        support_pivots: list[float] = []

        # Strict confirmation window: pivot at i uses bars [i-w .. i+w] strictly within `clean`.
        for i in range(w, n - w):
            window_highs = highs[i - w : i + w + 1]
            window_lows = lows[i - w : i + w + 1]
            if highs[i] == window_highs.max() and (window_highs == highs[i]).sum() == 1:
                resistance_pivots.append(float(highs[i]))
            if lows[i] == window_lows.min() and (window_lows == lows[i]).sum() == 1:
                support_pivots.append(float(lows[i]))

        zones: list[SupportResistanceZone] = []
        zones.extend(self._cluster(support_pivots, "support", timeframe))
        zones.extend(self._cluster(resistance_pivots, "resistance", timeframe))
        zones.sort(key=lambda z: z.strength, reverse=True)
        return zones

    def _cluster(
        self,
        pivots: list[float],
        zone_type: str,
        timeframe: Timeframe,
    ) -> list[SupportResistanceZone]:
        if not pivots:
            return []
        sorted_p = sorted(pivots)
        clusters: list[list[float]] = [[sorted_p[0]]]
        for price in sorted_p[1:]:
            anchor = clusters[-1][0]
            if anchor > 0 and abs(price - anchor) / anchor <= self._tolerance_pct:
                clusters[-1].append(price)
            else:
                clusters.append([price])

        zones: list[SupportResistanceZone] = []
        typed_zone: str = "support" if zone_type == "support" else "resistance"
        for cluster in clusters:
            touches = len(cluster)
            if touches < self._min_touches:
                continue
            low = min(cluster)
            high = max(cluster)
            pad = ((low + high) / 2.0) * (self._tolerance_pct * 0.25)
            z_low = Decimal(f"{max(0.0, low - pad):.8f}")
            z_high = Decimal(f"{high + pad:.8f}")
            strength = min(1.0, touches / 5.0)
            zones.append(
                SupportResistanceZone(
                    zone_low=z_low,
                    zone_high=z_high,
                    zone_type=typed_zone,  # type: ignore[arg-type]
                    touches=touches,
                    strength=round(strength, 4),
                    timeframe=timeframe,
                )
            )
        return zones
