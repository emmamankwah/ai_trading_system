"""CLI script to train, walk-forward validate, and SHA-256 verify a demo ML model artifact."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.ml.registry import ModelRegistry
from app.ml.trainer import MLTrainingPipeline


def _synthetic_demo_bars(symbol: str, count: int) -> list[CandleEvent]:
    start = datetime(2026, 6, 1, 0, 0, tzinfo=UTC)
    bars: list[CandleEvent] = []
    for i in range(count):
        wave = Decimal(str(round(0.0006 * ((i % 16) - 8) / 8.0, 5)))
        mid = Decimal("1.08000") + Decimal(i) * Decimal("0.00008") + wave
        bars.append(
            CandleEvent(
                symbol=symbol,
                timeframe=Timeframe.M15,
                open_time_utc=start + timedelta(minutes=15 * i),
                open=mid - Decimal("0.00008"),
                high=mid + Decimal("0.00022"),
                low=mid - Decimal("0.00022"),
                close=mid + Decimal("0.00008"),
                tick_volume=100 + (i % 40) * 3,
                is_complete=True,
            )
        )
    return bars


def main() -> int:
    parser = argparse.ArgumentParser(description="Train a SHA-256 verified demo ML artifact.")
    parser.add_argument("--symbol", default="EURUSD")
    parser.add_argument("--version", default="v1.0.0")
    parser.add_argument("--bars", type=int, default=400)
    parser.add_argument("--output-dir", type=Path, default=Path("models/trained_models"))
    args = parser.parse_args()

    bars = _synthetic_demo_bars(args.symbol.upper(), args.bars)
    registry = ModelRegistry(args.output_dir)
    result = MLTrainingPipeline(horizon_bars=4, threshold_bps=5.0, n_splits=3).train(
        bars,
        model_name=f"{args.symbol.lower()}_m15_dir",
        model_version=args.version,
        registry=registry,
    )
    if result.artifact_path is not None:
        registry.load_verified(result.artifact_path)
    print(
        f"Trained & verified {result.artifact.metadata.model_name}:{args.version} "
        f"(sha256={result.artifact.metadata.artifact_sha256[:16]}..., "
        f"oos_acc={result.artifact.metadata.oos_accuracy}, "
        f"samples={result.samples_used}, path={result.artifact_path})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
