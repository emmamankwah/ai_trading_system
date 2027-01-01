"""Unit tests for MLTrainingPipeline end-to-end training and artifact save/load."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.enums import Timeframe
from app.ml.drift import FeatureDriftMonitor
from app.ml.predictor import MLInferenceService
from app.ml.registry import ModelRegistry
from app.ml.trainer import MLTrainingPipeline
from tests.ml.test_features import make_synthetic_candles


@pytest.mark.unit
def test_training_pipeline_trains_validates_and_saves_verified_artifact(tmp_path: Path) -> None:
    bars = make_synthetic_candles(340, trend_per_bar=0.00018, amp=0.0008)
    registry = ModelRegistry(tmp_path)
    pipeline = MLTrainingPipeline(horizon_bars=4, threshold_bps=5.0, n_splits=3, max_iter=150)

    result = pipeline.train(
        bars, model_name="eurusd_m15_dir", model_version="v1.0.0", registry=registry
    )
    assert result.artifact_path is not None
    assert result.samples_used >= 100
    assert len(result.walk_forward.folds) == 3

    reloaded = registry.load_verified(result.artifact_path)
    assert reloaded.metadata.artifact_sha256 == result.artifact.metadata.artifact_sha256
    promoted = registry.promote_to_demo("eurusd_m15_dir", "v1.0.0")
    assert promoted.metadata.status == "APPROVED_DEMO"


@pytest.mark.unit
def test_inference_service_fails_closed_when_unavailable_or_short() -> None:
    svc_empty = MLInferenceService(artifact=None)
    pred_none = svc_empty.predict("EURUSD", Timeframe.M15, make_synthetic_candles(220))
    assert pred_none.status == "model_unavailable"
    assert pred_none.predicted_class == "NEUTRAL"

    bars = make_synthetic_candles(320, trend_per_bar=0.00018, amp=0.0008)
    result = MLTrainingPipeline(horizon_bars=4, threshold_bps=5.0, n_splits=3, max_iter=100).train(
        bars, model_name="eurusd_m15_dir", model_version="v1.0.1"
    )
    svc = MLInferenceService(
        artifact=result.artifact, drift_monitor=FeatureDriftMonitor(z_threshold=3.5)
    )
    pred_short = svc.predict("EURUSD", Timeframe.M15, bars[:50])
    assert pred_short.status == "insufficient_data"
    assert pred_short.predicted_class == "NEUTRAL"

    pred_ok = svc.predict("EURUSD", Timeframe.M15, bars)
    assert pred_ok.status in {"ok", "drifted"}
    assert sum(pred_ok.probabilities.values()) > 0
