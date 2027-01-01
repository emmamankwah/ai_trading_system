"""Tests verifying committed demo model JSON passes SHA-256 verification and rejects tamper."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.ml.registry import ModelIntegrityError, ModelRegistry


def test_committed_eurusd_model_artifact_loads_with_valid_sha256() -> None:
    reg = ModelRegistry(Path("data/models"))
    artifact = reg.load_verified(Path("data/models/eurusd_m15_dir__v1.0.0.json"))
    assert artifact.metadata.model_name == "eurusd_m15_dir"
    assert artifact.metadata.artifact_sha256 == (
        "02a798415a093f423b759c7b19f76da9e56c9a899bccac6ad19a826cdacaee87"
    )


def test_tampered_model_json_raises_integrity_error(tmp_path: Path) -> None:
    src = Path("data/models/eurusd_m15_dir__v1.0.0.json")
    data = json.loads(src.read_text(encoding="utf-8"))
    data["core"]["oos_accuracy"] = "0.9999"
    dst = tmp_path / src.name
    dst.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ModelIntegrityError):
        ModelRegistry(tmp_path).load_verified(dst)
