"""Security tests verifying ModelRegistry SHA-256 tamper rejection and pickle ban."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest

from app.domain.analysis import ModelMetadataDTO
from app.ml.classifier import DeterministicSoftmaxClassifier
from app.ml.registry import ModelArtifact, ModelIntegrityError, ModelRegistry
from app.ml.scaler import StandardFeatureScaler


def _sample_artifact() -> ModelArtifact:
    x = np.array([[-1.0, 0.0], [0.0, 0.0], [1.0, 0.0]], dtype=np.float64)
    y = np.array([0, 1, 2], dtype=np.int64)
    scaler = StandardFeatureScaler().fit(x)
    clf = DeterministicSoftmaxClassifier(max_iter=50).fit(scaler.transform(x), y)
    now = datetime.now(UTC)
    meta = ModelMetadataDTO(
        model_name="eurusd_m15",
        model_version="v1",
        feature_names=["f1", "f2"],
        train_start_utc=now - timedelta(days=10),
        train_end_utc=now,
        label_horizon_bars=4,
        label_threshold_bps=Decimal("8"),
        oos_accuracy=Decimal("0.60"),
        oos_macro_f1=Decimal("0.58"),
        oos_log_loss=Decimal("0.90"),
        artifact_sha256="0" * 64,
    )
    return ModelArtifact(
        metadata=meta, scaler=scaler, classifier=clf, feature_names=("f1", "f2")
    )


@pytest.mark.security
@pytest.mark.parametrize("suffix", [".pkl", ".pickle", ".joblib", ".pt"])
def test_registry_bans_unsafe_model_formats(tmp_path: Path, suffix: str) -> None:
    registry = ModelRegistry(tmp_path)
    artifact = _sample_artifact()
    with pytest.raises(ModelIntegrityError):
        registry.save(artifact, path=tmp_path / f"model{suffix}")
    bad = tmp_path / f"evil{suffix}"
    bad.write_bytes(b"malicious")
    with pytest.raises(ModelIntegrityError):
        registry.load_verified(bad)


@pytest.mark.security
def test_registry_detects_tampered_sha256(tmp_path: Path) -> None:
    registry = ModelRegistry(tmp_path)
    saved_path, _digest = registry.save(_sample_artifact())
    assert saved_path is not None

    loaded = registry.load_verified(saved_path)
    assert loaded.metadata.model_name == "eurusd_m15"

    data = json.loads(saved_path.read_text(encoding="utf-8"))
    data["core"]["classifier"]["bias"][0] = 999.0
    saved_path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(ModelIntegrityError, match="SHA-256 mismatch"):
        registry.load_verified(saved_path)
