"""Fail-closed MLInferenceService emitting immutable MLPredictionDTO."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Protocol

import numpy as np

from app.domain.analysis import MLPredictionDTO
from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.ml.features import FeatureExtractor
from app.ml.labeling import LABEL_BEARISH, LABEL_BULLISH, LABEL_NEUTRAL, LABEL_TO_NAME
from app.ml.registry import ModelArtifact


class _DriftReportLike(Protocol):
    @property
    def drifted(self) -> bool: ...


class _DriftMonitorLike(Protocol):
    def check(
        self, standardized_row: np.ndarray[Any, np.dtype[np.float64]]
    ) -> _DriftReportLike: ...


class MLInferenceService:
    """Produces directional ML predictions; fails closed to NEUTRAL when unavailable/drifted."""

    def __init__(
        self,
        *,
        artifact: ModelArtifact | None = None,
        feature_extractor: FeatureExtractor | None = None,
        drift_monitor: _DriftMonitorLike | None = None,
        min_confidence: Decimal = Decimal("0.55"),
    ) -> None:
        self._artifact = artifact
        self._extractor = feature_extractor or FeatureExtractor()
        self._drift_monitor = drift_monitor
        self._min_confidence = min_confidence

    @property
    def artifact(self) -> ModelArtifact | None:
        return self._artifact

    def set_artifact(self, artifact: ModelArtifact | None) -> None:
        self._artifact = artifact

    def predict(
        self,
        symbol: str,
        timeframe: Timeframe,
        bars: list[CandleEvent],
        *,
        now_utc: datetime | None = None,
    ) -> MLPredictionDTO:
        ts = (now_utc or datetime.now(UTC)).astimezone(UTC)
        if self._artifact is None:
            return MLPredictionDTO(
                symbol=symbol,
                timeframe=timeframe,
                model_name="none",
                model_version="unavailable",
                predicted_class="NEUTRAL",
                probabilities={
                    "BEARISH": Decimal("0"),
                    "NEUTRAL": Decimal("1"),
                    "BULLISH": Decimal("0"),
                },
                confidence=Decimal("0"),
                feature_count=0,
                drift_detected=False,
                status="model_unavailable",
                predicted_at_utc=ts,
            )

        meta = self._artifact.metadata
        completed = [b for b in bars if b.is_complete]
        if len(completed) < self._extractor.min_bars_required:
            return MLPredictionDTO(
                symbol=symbol,
                timeframe=timeframe,
                model_name=meta.model_name,
                model_version=meta.model_version,
                predicted_class="NEUTRAL",
                probabilities={
                    "BEARISH": Decimal("0"),
                    "NEUTRAL": Decimal("1"),
                    "BULLISH": Decimal("0"),
                },
                confidence=Decimal("0"),
                feature_count=len(self._artifact.feature_names),
                drift_detected=False,
                status="insufficient_data",
                predicted_at_utc=ts,
            )

        fm = self._extractor.extract(completed)
        last_row = fm.matrix[-1:]
        if last_row.shape[0] == 0 or not np.all(np.isfinite(last_row)):
            return MLPredictionDTO(
                symbol=symbol,
                timeframe=timeframe,
                model_name=meta.model_name,
                model_version=meta.model_version,
                predicted_class="NEUTRAL",
                probabilities={
                    "BEARISH": Decimal("0"),
                    "NEUTRAL": Decimal("1"),
                    "BULLISH": Decimal("0"),
                },
                confidence=Decimal("0"),
                feature_count=int(fm.matrix.shape[1]),
                drift_detected=False,
                status="insufficient_data",
                predicted_at_utc=ts,
            )

        standardized = self._artifact.scaler.transform(last_row)
        if self._drift_monitor is not None:
            drift_report = self._drift_monitor.check(standardized[0])
            if drift_report.drifted:
                return MLPredictionDTO(
                    symbol=symbol,
                    timeframe=timeframe,
                    model_name=meta.model_name,
                    model_version=meta.model_version,
                    predicted_class="NEUTRAL",
                    probabilities={
                        "BEARISH": Decimal("0"),
                        "NEUTRAL": Decimal("1"),
                        "BULLISH": Decimal("0"),
                    },
                    confidence=Decimal("0"),
                    feature_count=int(standardized.shape[1]),
                    drift_detected=True,
                    status="drifted",
                    predicted_at_utc=ts,
                )

        probs = self._artifact.classifier.predict_proba(standardized)[0]
        idx = int(np.argmax(probs))
        confidence = Decimal(f"{float(probs[idx]):.6f}")
        predicted_class = LABEL_TO_NAME.get(idx, "NEUTRAL")
        if confidence < self._min_confidence:
            predicted_class = "NEUTRAL"

        return MLPredictionDTO(
            symbol=symbol,
            timeframe=timeframe,
            model_name=meta.model_name,
            model_version=meta.model_version,
            predicted_class=predicted_class,
            probabilities={
                "BEARISH": Decimal(f"{float(probs[LABEL_BEARISH]):.6f}"),
                "NEUTRAL": Decimal(f"{float(probs[LABEL_NEUTRAL]):.6f}"),
                "BULLISH": Decimal(f"{float(probs[LABEL_BULLISH]):.6f}"),
            },
            confidence=confidence,
            feature_count=int(standardized.shape[1]),
            drift_detected=False,
            status="ok",
            predicted_at_utc=ts,
        )
