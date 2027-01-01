"""HybridDecisionEngine fusing TA, ML, and Fundamental assessments into BUY/SELL/HOLD."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.agents.technical_agent import TechnicalSignalView
from app.domain.analysis import FundamentalAssessmentDTO, MLPredictionDTO
from app.domain.strategy import HybridDecisionAction

DirectionalBias = Literal["BULLISH", "BEARISH", "NEUTRAL"]


@dataclass(frozen=True)
class HybridDecisionResult:
    """Fused signal output with explicit reason codes explaining HOLD or trade direction."""

    action: HybridDecisionAction
    confidence: Decimal
    reasons: tuple[str, ...]


class HybridDecisionEngine:
    """Deterministic fusion engine combining TA + optional ML + Fundamental context."""

    def __init__(
        self,
        *,
        min_confidence: Decimal = Decimal("0.55"),
        weight_ta: Decimal = Decimal("0.55"),
        weight_ml: Decimal = Decimal("0.30"),
        weight_fa: Decimal = Decimal("0.15"),
    ) -> None:
        self._min_conf = min_confidence
        self._w_ta = weight_ta
        self._w_ml = weight_ml
        self._w_fa = weight_fa

    def decide(
        self,
        *,
        technical: TechnicalSignalView,
        ml_prediction: MLPredictionDTO | None = None,
        fundamental: FundamentalAssessmentDTO | None = None,
    ) -> HybridDecisionResult:
        if technical.status != "ok":
            return HybridDecisionResult(
                action="HOLD", confidence=Decimal("0"), reasons=("TECHNICAL_INSUFFICIENT_DATA",)
            )
        if not technical.volatility_tradable:
            return HybridDecisionResult(
                action="HOLD", confidence=Decimal("0"), reasons=("VOLATILITY_NOT_TRADABLE",)
            )
        if fundamental is not None and fundamental.news_blackout_active:
            return HybridDecisionResult(
                action="HOLD", confidence=Decimal("0"), reasons=("NEWS_BLACKOUT_ACTIVE",)
            )
        if technical.bias == "NEUTRAL":
            return HybridDecisionResult(
                action="HOLD", confidence=Decimal("0"), reasons=("TECHNICAL_NEUTRAL",)
            )

        # Strong opposing ML signal vetoes trade entry (fail-closed)
        if (
            ml_prediction is not None
            and ml_prediction.status == "ok"
            and ml_prediction.predicted_class != "NEUTRAL"
            and ml_prediction.predicted_class != technical.bias
            and ml_prediction.confidence >= Decimal("0.60")
        ):
            return HybridDecisionResult(
                action="HOLD",
                confidence=Decimal("0"),
                reasons=("TA_ML_CONFLICT",),
            )

        ta_dir = Decimal("1") if technical.bias == "BULLISH" else Decimal("-1")
        weighted_score = ta_dir * technical.confidence * self._w_ta
        active_weight = self._w_ta
        reasons: list[str] = [f"TA={technical.bias}({technical.confidence:.2f})"]

        if ml_prediction is not None and ml_prediction.status == "ok":
            if ml_prediction.predicted_class == "BULLISH":
                ml_dir = Decimal("1")
            elif ml_prediction.predicted_class == "BEARISH":
                ml_dir = Decimal("-1")
            else:
                ml_dir = Decimal("0")
            weighted_score += ml_dir * ml_prediction.confidence * self._w_ml
            active_weight += self._w_ml
            reasons.append(f"ML={ml_prediction.predicted_class}({ml_prediction.confidence:.2f})")
        else:
            reasons.append("ML=UNAVAILABLE_TA_ONLY")

        if fundamental is not None:
            weighted_score += fundamental.bias_score * self._w_fa
            active_weight += self._w_fa
            reasons.append(f"FA={fundamental.sentiment_label}({fundamental.bias_score:.2f})")

        normalized = weighted_score / active_weight if active_weight > 0 else Decimal("0")
        confidence = min(Decimal("0.99"), abs(normalized)).quantize(Decimal("0.0001"))

        if confidence < self._min_conf:
            reasons.append(f"BELOW_MIN_CONFIDENCE({confidence:.2f}<{self._min_conf:.2f})")
            return HybridDecisionResult(
                action="HOLD", confidence=confidence, reasons=tuple(reasons)
            )

        action: HybridDecisionAction = "BUY" if normalized > 0 else "SELL"
        return HybridDecisionResult(action=action, confidence=confidence, reasons=tuple(reasons))
