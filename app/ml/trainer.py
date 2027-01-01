"""End-to-end chronological ML training pipeline with purged walk-forward CV."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import numpy as np

from app.domain.analysis import ModelMetadataDTO
from app.domain.market import CandleEvent
from app.ml.classifier import DeterministicSoftmaxClassifier
from app.ml.features import FeatureExtractor
from app.ml.labeling import build_directional_labels
from app.ml.registry import ModelArtifact, ModelRegistry, compute_artifact_sha256
from app.ml.scaler import StandardFeatureScaler
from app.ml.validation import WalkForwardReport, WalkForwardValidator


@dataclass(frozen=True)
class TrainingResult:
    """Output bundle from a single chronological training run."""

    artifact: ModelArtifact
    walk_forward: WalkForwardReport
    artifact_path: Path | None
    samples_used: int


class MLTrainingPipeline:
    """Trains, validates (walk-forward), and registers pure-NumPy directional classifiers."""

    def __init__(
        self,
        *,
        feature_extractor: FeatureExtractor | None = None,
        horizon_bars: int = 4,
        threshold_bps: float = 8.0,
        n_splits: int = 3,
        embargo_bars: int = 1,
        l2_reg: float = 0.01,
        max_iter: int = 400,
    ) -> None:
        self._extractor = feature_extractor or FeatureExtractor()
        self._horizon = horizon_bars
        self._threshold_bps = threshold_bps
        self._n_splits = n_splits
        self._embargo = embargo_bars
        self._l2_reg = l2_reg
        self._max_iter = max_iter

    def train(
        self,
        bars: list[CandleEvent],
        *,
        model_name: str,
        model_version: str,
        registry: ModelRegistry | None = None,
        save_path: Path | None = None,
        drift_zscore_threshold: float = 3.5,
    ) -> TrainingResult:
        completed = [b for b in bars if b.is_complete]
        fm = self._extractor.extract(completed)
        if fm.matrix.shape[0] <= self._horizon:
            raise ValueError("Insufficient completed bars for feature extraction and labeling")

        closes = np.asarray([float(b.close) for b in completed], dtype=np.float64)
        labels = build_directional_labels(
            closes, horizon=self._horizon, threshold_bps=self._threshold_bps
        )
        aligned_x = fm.matrix[: labels.shape[0]]
        aligned_ts = fm.timestamps[: labels.shape[0]]

        valid_mask = np.all(np.isfinite(aligned_x), axis=1)
        x_clean = aligned_x[valid_mask]
        y_clean = labels[valid_mask]
        ts_clean = [ts for ts, ok in zip(aligned_ts, valid_mask.tolist(), strict=True) if ok]

        if x_clean.shape[0] < 80:
            raise ValueError(
                f"Insufficient warm-up-free training rows: got {x_clean.shape[0]}, need >= 80"
            )

        min_train = max(30, x_clean.shape[0] // 2)
        wf = WalkForwardValidator(
            n_splits=self._n_splits,
            purge_bars=self._horizon,
            embargo_bars=self._embargo,
            min_train_size=min_train,
        )
        report = wf.evaluate(x_clean, y_clean, l2_reg=self._l2_reg, max_iter=self._max_iter)

        scaler = StandardFeatureScaler()
        x_scaled = scaler.fit_transform(x_clean)
        classifier = DeterministicSoftmaxClassifier(l2_reg=self._l2_reg, max_iter=self._max_iter)
        classifier.fit(x_scaled, y_clean)

        draft_meta = ModelMetadataDTO(
            model_name=model_name,
            model_version=model_version,
            algorithm="l2_softmax_numpy",
            feature_names=list(fm.feature_names),
            train_start_utc=ts_clean[0],
            train_end_utc=ts_clean[-1],
            label_horizon_bars=self._horizon,
            label_threshold_bps=Decimal(str(self._threshold_bps)),
            oos_accuracy=Decimal(f"{min(1.0, max(0.0, report.mean_accuracy)):.6f}"),
            oos_macro_f1=Decimal(f"{min(1.0, max(0.0, report.mean_macro_f1)):.6f}"),
            oos_log_loss=Decimal(f"{max(0.0, report.mean_log_loss):.6f}"),
            artifact_sha256="0" * 64,
            status="CANDIDATE",
        )
        draft = ModelArtifact(
            metadata=draft_meta,
            scaler=scaler,
            classifier=classifier,
            feature_names=fm.feature_names,
            drift_zscore_threshold=drift_zscore_threshold,
        )
        payload = draft.to_payload()
        digest = compute_artifact_sha256(payload["core"])
        verified = ModelArtifact(
            metadata=draft_meta.model_copy(update={"artifact_sha256": digest}),
            scaler=scaler,
            classifier=classifier,
            feature_names=fm.feature_names,
            drift_zscore_threshold=drift_zscore_threshold,
        )

        artifact_path: Path | None = None
        if registry is not None:
            artifact_path, _ = registry.save(verified, path=save_path)
            verified = ModelArtifact(
                metadata=verified.metadata,
                scaler=scaler,
                classifier=classifier,
                feature_names=fm.feature_names,
                drift_zscore_threshold=drift_zscore_threshold,
            )

        return TrainingResult(
            artifact=verified,
            walk_forward=report,
            artifact_path=artifact_path,
            samples_used=int(x_clean.shape[0]),
        )
