"""Train and SHA-256 verify per-symbol ML artifacts directly from live MT5 gateway bars.

Never overwrites `v1.0.0` synthetic fixtures — saves real-broker calibrated artifacts
under `--version v2.0.0` by default.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx

from app.domain.enums import Timeframe
from app.domain.market import CandleEvent
from app.ml.registry import ModelRegistry
from app.ml.trainer import MLTrainingPipeline, TrainingResult


def train_from_gateway_bars(
    *,
    symbol: str,
    timeframe: Timeframe,
    raw_rows: list[dict[str, Any]],
    version: str = "v2.0.0",
    output_dir: Path = Path("data/models"),
    horizon_bars: int = 4,
    threshold_bps: float = 5.0,
    n_splits: int = 3,
) -> TrainingResult:
    """Convert raw gateway `/v1/market/rates` rows to completed candles and train safely."""
    bars = [
        CandleEvent(
            symbol=symbol.upper(),
            timeframe=timeframe,
            open_time_utc=datetime.fromisoformat(str(row["open_time_utc"])).astimezone(UTC),
            open=Decimal(str(row["open"])),
            high=Decimal(str(row["high"])),
            low=Decimal(str(row["low"])),
            close=Decimal(str(row["close"])),
            tick_volume=int(row.get("tick_volume", 0)),
            spread_open_pts=(
                int(row["spread_pts"]) if row.get("spread_pts") is not None else None
            ),
            spread_max_pts=(
                int(row["spread_pts"]) if row.get("spread_pts") is not None else None
            ),
            spread_close_pts=(
                int(row["spread_pts"]) if row.get("spread_pts") is not None else None
            ),
            spread_quality="mt5_min_only",
            is_complete=True,
        )
        for row in raw_rows
    ]
    if len(bars) < 250:
        raise ValueError(f"Insufficient completed bars for {symbol}: got {len(bars)}, need >= 250")
    registry = ModelRegistry(output_dir)
    model_name = f"{symbol.lower()}_{timeframe.value.lower()}_dir"
    result = MLTrainingPipeline(
        horizon_bars=horizon_bars, threshold_bps=threshold_bps, n_splits=n_splits
    ).train(
        bars,
        model_name=model_name,
        model_version=version,
        registry=registry,
    )
    if result.artifact_path is not None:
        registry.load_verified(result.artifact_path)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Train SHA-256 verified ML models from live MT5 gateway bars."
    )
    parser.add_argument("--gateway-url", default="http://127.0.0.1:8787")
    parser.add_argument("--symbols", default="EURUSD,GBPUSD,USDJPY")
    parser.add_argument("--timeframe", default="M15", choices=["M1", "M5", "M15", "H1", "H4", "D1"])
    parser.add_argument("--bars", type=int, default=1000)
    parser.add_argument("--version", default="v2.0.0")
    parser.add_argument("--output-dir", type=Path, default=Path("data/models"))
    args = parser.parse_args()

    tf = Timeframe(args.timeframe)
    symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
    base_url = args.gateway_url.rstrip("/")

    with httpx.Client(timeout=15.0) as client:
        for sym in symbols:
            resp = client.get(
                f"{base_url}/v1/market/rates",
                params={"symbol": sym, "timeframe": tf.value, "count": args.bars},
            )
            resp.raise_for_status()
            rows = resp.json()
            result = train_from_gateway_bars(
                symbol=sym,
                timeframe=tf,
                raw_rows=rows,
                version=args.version,
                output_dir=args.output_dir,
            )
            meta = result.artifact.metadata
            print(
                f"Trained {meta.model_name}:{meta.model_version} "
                f"bars={len(rows)} samples={result.samples_used} "
                f"oos_acc={meta.oos_accuracy} oos_f1={meta.oos_macro_f1} "
                f"sha256={meta.artifact_sha256[:16]}... path={result.artifact_path}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
