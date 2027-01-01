"""TechnicalAnalysisAgent advisory wrapper converting TechnicalSnapshotDTO to signal view."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.domain.analysis import TechnicalSnapshotDTO

DirectionalBias = Literal["BULLISH", "BEARISH", "NEUTRAL"]


@dataclass(frozen=True)
class TechnicalSignalView:
    """Compact directional view emitted by TechnicalAnalysisAgent."""

    symbol: str
    status: Literal["ok", "insufficient_data"]
    bias: DirectionalBias
    confidence: Decimal
    checklist_passed: int
    checklist_total: int
    volatility_tradable: bool
    trend: str | None
    trend_strength: str | None


class TechnicalAnalysisAgent:
    """Deterministic Trust Zone 2 wrapper interpreting technical snapshots."""

    def assess(self, snapshot: TechnicalSnapshotDTO) -> TechnicalSignalView:
        total = len(snapshot.checklist)
        passed = sum(1 for item in snapshot.checklist if item.passed is True)
        if snapshot.status != "ok":
            return TechnicalSignalView(
                symbol=snapshot.symbol,
                status="insufficient_data",
                bias="NEUTRAL",
                confidence=Decimal("0"),
                checklist_passed=passed,
                checklist_total=total,
                volatility_tradable=False,
                trend=snapshot.trend,
                trend_strength=snapshot.trend_strength,
            )

        trend_raw = (snapshot.trend or "").lower()
        strength_raw = (snapshot.trend_strength or "").lower()
        vol_raw = (snapshot.volatility_class or "").lower()
        vol_tradable = vol_raw in {"low", "normal", "moderate", "medium"}

        bias: DirectionalBias = "NEUTRAL"
        if "bull" in trend_raw:
            bias = "BULLISH"
        elif "bear" in trend_raw:
            bias = "BEARISH"

        ratio = (Decimal(passed) / Decimal(total)) if total > 0 else Decimal("0.5")
        if bias == "BULLISH":
            base_conf = Decimal("0.40") + ratio * Decimal("0.45")
        elif bias == "BEARISH":
            # Bearish setups pass fewer bullish-oriented checklist flags
            inv_ratio = Decimal("1") - ratio
            base_conf = Decimal("0.40") + inv_ratio * Decimal("0.45")
        else:
            base_conf = Decimal("0.30")

        if strength_raw == "strong":
            base_conf = min(Decimal("0.95"), base_conf + Decimal("0.10"))
        if not vol_tradable:
            base_conf = min(base_conf, Decimal("0.35"))

        return TechnicalSignalView(
            symbol=snapshot.symbol,
            status="ok",
            bias=bias,
            confidence=base_conf.quantize(Decimal("0.0001")),
            checklist_passed=passed,
            checklist_total=total,
            volatility_tradable=vol_tradable,
            trend=snapshot.trend,
            trend_strength=snapshot.trend_strength,
        )
