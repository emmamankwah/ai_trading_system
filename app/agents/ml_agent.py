"""MLAdvisoryAgent wrapping MLInferenceService with graceful NEUTRAL fallback."""

from __future__ import annotations

from datetime import UTC, datetime

from app.domain.analysis import MLPredictionDTO
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.ml.predictor import MLInferenceService


class MLAdvisoryAgent:
    """Advisory Trust Zone 2 wrapper producing directional ML predictions."""

    def __init__(self, inference_service: MLInferenceService | None = None) -> None:
        self._inference = inference_service or MLInferenceService(artifact=None)

    @property
    def inference_service(self) -> MLInferenceService:
        return self._inference

    def assess(
        self,
        symbol: str,
        timeframe: Timeframe,
        bars: list[CandleEvent],
        *,
        now_utc: datetime | None = None,
    ) -> MLPredictionDTO:
        ts = (now_utc or datetime.now(UTC)).astimezone(UTC)
        return self._inference.predict(symbol, timeframe, bars, now_utc=ts)
