"""Safe JSON + SHA-256 verified ML model artifact registry (zero pickle/joblib)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from app.domain.analysis import ModelMetadataDTO
from app.ml.classifier import DeterministicSoftmaxClassifier
from app.ml.scaler import StandardFeatureScaler

_FORBIDDEN_SUFFIXES = frozenset({".pkl", ".pickle", ".joblib", ".dill", ".pt", ".pth"})


class ModelIntegrityError(RuntimeError):
    """Raised when a model artifact is tampered, unsafe, or fails SHA-256 verification."""


def _canonical_json(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def compute_artifact_sha256(core_payload: dict[str, Any]) -> str:
    """Compute SHA-256 digest over the canonical JSON core model payload."""
    return hashlib.sha256(_canonical_json(core_payload)).hexdigest()


@dataclass(frozen=True)
class ModelArtifact:
    """Verified in-memory pure-NumPy model bundle."""

    metadata: ModelMetadataDTO
    scaler: StandardFeatureScaler
    classifier: DeterministicSoftmaxClassifier
    feature_names: tuple[str, ...]
    drift_zscore_threshold: float = 3.5

    def to_payload(self) -> dict[str, Any]:
        core: dict[str, Any] = {
            "model_name": self.metadata.model_name,
            "model_version": self.metadata.model_version,
            "algorithm": self.metadata.algorithm,
            "feature_names": list(self.feature_names),
            "train_start_utc": self.metadata.train_start_utc.isoformat(),
            "train_end_utc": self.metadata.train_end_utc.isoformat(),
            "label_horizon_bars": self.metadata.label_horizon_bars,
            "label_threshold_bps": str(self.metadata.label_threshold_bps),
            "oos_accuracy": str(self.metadata.oos_accuracy),
            "oos_macro_f1": str(self.metadata.oos_macro_f1),
            "oos_log_loss": str(self.metadata.oos_log_loss),
            "scaler": self.scaler.to_dict(),
            "classifier": self.classifier.to_dict(),
            "drift_zscore_threshold": float(self.drift_zscore_threshold),
        }
        digest = compute_artifact_sha256(core)
        return {
            "core": core,
            "artifact_sha256": digest,
            "status": self.metadata.status,
        }


def _check_safe_path(path: Path) -> None:
    suffix = path.suffix.lower()
    if suffix in _FORBIDDEN_SUFFIXES:
        raise ModelIntegrityError(
            f"Refusing unsafe serialized model format {suffix!r}; use JSON + SHA-256 only"
        )
    if suffix != ".json":
        raise ModelIntegrityError(f"Model artifact must be a .json file, got {suffix!r}")


class ModelRegistry:
    """Directory-backed registry enforcing SHA-256 integrity checks on every load."""

    def __init__(self, root_dir: Path | None = None) -> None:
        self._root_dir = root_dir
        self._artifacts: dict[tuple[str, str], ModelArtifact] = {}
        self._active_key: dict[str, tuple[str, str]] = {}

    def save(self, artifact: ModelArtifact, path: Path | None = None) -> tuple[Path | None, str]:
        """Serialize artifact to canonical JSON with SHA-256 verification digest."""
        payload = artifact.to_payload()
        digest = str(payload["artifact_sha256"])
        verified_meta = artifact.metadata.model_copy(update={"artifact_sha256": digest})
        verified = ModelArtifact(
            metadata=verified_meta,
            scaler=artifact.scaler,
            classifier=artifact.classifier,
            feature_names=artifact.feature_names,
            drift_zscore_threshold=artifact.drift_zscore_threshold,
        )
        key = (verified_meta.model_name, verified_meta.model_version)
        self._artifacts[key] = verified

        target = path
        if target is None and self._root_dir is not None:
            target = (
                self._root_dir / f"{verified_meta.model_name}__{verified_meta.model_version}.json"
            )
        if target is not None:
            _check_safe_path(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return target, digest

    def load_verified(self, path: Path) -> ModelArtifact:
        """Load and cryptographically verify a JSON model artifact."""
        _check_safe_path(path)
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelIntegrityError(f"Failed to read model artifact {path}: {exc}") from exc

        if not isinstance(raw, dict) or "core" not in raw or "artifact_sha256" not in raw:
            raise ModelIntegrityError("Malformed model artifact envelope")

        core = raw["core"]
        expected_sha = str(raw["artifact_sha256"])
        if not isinstance(core, dict):
            raise ModelIntegrityError("Model artifact core must be a JSON object")

        actual_sha = compute_artifact_sha256(core)
        if actual_sha != expected_sha:
            raise ModelIntegrityError(
                f"SHA-256 mismatch for {path.name}: expected {expected_sha}, got {actual_sha}"
            )

        status_raw = str(raw.get("status", "CANDIDATE"))
        status: Literal["CANDIDATE", "APPROVED_DEMO", "RETIRED"]
        if status_raw == "APPROVED_DEMO":
            status = "APPROVED_DEMO"
        elif status_raw == "RETIRED":
            status = "RETIRED"
        else:
            status = "CANDIDATE"

        try:
            feature_names = tuple(str(name) for name in core["feature_names"])
            scaler = StandardFeatureScaler.from_dict(core["scaler"])
            classifier = DeterministicSoftmaxClassifier.from_dict(core["classifier"])
            metadata = ModelMetadataDTO(
                model_name=str(core["model_name"]),
                model_version=str(core["model_version"]),
                algorithm=str(core.get("algorithm", "l2_softmax_numpy")),
                feature_names=list(feature_names),
                train_start_utc=datetime.fromisoformat(str(core["train_start_utc"])),
                train_end_utc=datetime.fromisoformat(str(core["train_end_utc"])),
                label_horizon_bars=int(core["label_horizon_bars"]),
                label_threshold_bps=Decimal(str(core["label_threshold_bps"])),
                oos_accuracy=Decimal(str(core["oos_accuracy"])),
                oos_macro_f1=Decimal(str(core["oos_macro_f1"])),
                oos_log_loss=Decimal(str(core["oos_log_loss"])),
                artifact_sha256=actual_sha,
                status=status,
            )
        except (KeyError, ValueError, TypeError) as exc:
            raise ModelIntegrityError(f"Invalid model artifact fields: {exc}") from exc

        artifact = ModelArtifact(
            metadata=metadata,
            scaler=scaler,
            classifier=classifier,
            feature_names=feature_names,
            drift_zscore_threshold=float(core.get("drift_zscore_threshold", 3.5)),
        )
        key = (metadata.model_name, metadata.model_version)
        self._artifacts[key] = artifact
        if status == "APPROVED_DEMO":
            self._active_key[metadata.model_name] = key
        return artifact

    def promote_to_demo(self, model_name: str, model_version: str) -> ModelArtifact:
        key = (model_name, model_version)
        artifact = self._artifacts.get(key)
        if artifact is None:
            raise KeyError(f"Model {model_name}:{model_version} not registered")
        promoted = ModelArtifact(
            metadata=artifact.metadata.model_copy(update={"status": "APPROVED_DEMO"}),
            scaler=artifact.scaler,
            classifier=artifact.classifier,
            feature_names=artifact.feature_names,
            drift_zscore_threshold=artifact.drift_zscore_threshold,
        )
        self._artifacts[key] = promoted
        self._active_key[model_name] = key
        return promoted

    def retire(self, model_name: str, model_version: str) -> ModelArtifact:
        key = (model_name, model_version)
        artifact = self._artifacts.get(key)
        if artifact is None:
            raise KeyError(f"Model {model_name}:{model_version} not registered")
        retired = ModelArtifact(
            metadata=artifact.metadata.model_copy(update={"status": "RETIRED"}),
            scaler=artifact.scaler,
            classifier=artifact.classifier,
            feature_names=artifact.feature_names,
            drift_zscore_threshold=artifact.drift_zscore_threshold,
        )
        self._artifacts[key] = retired
        if self._active_key.get(model_name) == key:
            del self._active_key[model_name]
        return retired

    def get_active(self, model_name: str) -> ModelArtifact | None:
        key = self._active_key.get(model_name)
        if key is None:
            return None
        return self._artifacts.get(key)
