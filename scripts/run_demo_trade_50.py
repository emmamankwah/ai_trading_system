"""CLI executing one verified $50-risk DEMO / PAPER trade end-to-end and saving telemetry."""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from app.db import open_persistent_stores
from app.execution.demo_trade_runner import DemoTradeRunner, DemoTradeScenarioConfig


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute verified $50-risk demo trade.")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("data/reports/first_trade_telemetry.json"),
    )
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=Path("data/models"),
    )
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as td, open_persistent_stores() as (audit_log, trading_repo):
        runner = DemoTradeRunner(DemoTradeScenarioConfig())
        report = runner.run(
            sentinel_path=Path(td) / "KILL_SWITCH.LOCK",
            model_dir=args.model_dir,
            output_json_path=args.output_json,
            audit_log=audit_log,
            trading_repo=trading_repo,
        )
    print(
        f"Executed DEMO trade {report.symbol} {report.side.value} {report.volume_lots} lots | "
        f"risk_budget=${report.risk_audit.risk_budget_usd} | "
        f"gross=${report.gross_pnl_usd} | costs=${report.total_costs_usd} | "
        f"net=${report.net_pnl_usd} ({report.outcome}, {report.r_multiple}R) | "
        f"audit_verified={report.audit_chain_verified} | saved={args.output_json}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
