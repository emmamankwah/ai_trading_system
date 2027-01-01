"""Unit tests for MLTrainingPipeline end-to-end training and artifact save/load."""

from __future__ import annotations

from pathlib import Path

import pytest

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
