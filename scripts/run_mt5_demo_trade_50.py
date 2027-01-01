"""CLI for real-market MetaTrader 5 Demo (`demo_mt5`) preflight and $50-risk execution."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

from app.domain.enums import Timeframe
from app.execution.live_demo_trade_runner import (
    LiveMT5DemoConfig,
    LiveMT5DemoTradeRunner,
    load_signing_key_from_b64,
    read_local_env_kv,
    summarize_preflight,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run read-only preflight or HITL-approved $50 DEMO trade on live MT5."
    )
    parser.add_argument("--symbol", default="EURUSD")
    parser.add_argument("--timeframe", default="M15", choices=["M1", "M5", "M15", "H1", "H4", "D1"])
    parser.add_argument("--risk-usd", default="50.00")
    parser.add_argument("--risk-env", type=Path, default=Path(".env.risk.local"))
    parser.add_argument("--model-dir", type=Path, default=Path("data/models"))
    parser.add_argument(
        "--output-json", type=Path, default=Path("data/reports/mt5_demo_trade_telemetry.json")
    )
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--close-after-seconds", type=int, default=None)
    parser.add_argument("--max-tick-age-seconds", type=int, default=15)
    args = parser.parse_args()

    kv = read_local_env_kv(args.risk_env)
    ipc_token = kv.get("MT5_IPC_AUTH_TOKEN", "")
    priv_b64 = kv.get("RISK_SIGNING_PRIVATE_KEY_B64", "")
    gateway_url = kv.get("MT5_GATEWAY_URL", "http://127.0.0.1:8787")
    if not ipc_token or not priv_b64:
        print(
            "BLOCKED: Run `python -m scripts.provision_mt5_ipc_keys` first to configure "
            f"{args.risk_env}.",
            file=sys.stderr,
        )
        return 2

    cfg = LiveMT5DemoConfig(
        gateway_url=gateway_url,
        symbol=args.symbol.upper(),
        timeframe=Timeframe(args.timeframe),
        max_risk_usd=Decimal(args.risk_usd),
        close_after_seconds=args.close_after_seconds,
        max_tick_age_seconds=args.max_tick_age_seconds,
    )
    runner = LiveMT5DemoTradeRunner(
        config=cfg,
        ipc_auth_token=ipc_token,
        signing_key=load_signing_key_from_b64(priv_b64),
    )
    preflight_only = args.preflight_only or not args.approve
    with tempfile.TemporaryDirectory() as td:
        res = runner.run(
            sentinel_path=Path(td) / "KILL_SWITCH.LOCK",
            model_dir=args.model_dir,
            output_json_path=args.output_json,
            preflight_only=preflight_only,
            approved_by_human=bool(args.approve),
        )
    print(json.dumps({"preflight": summarize_preflight(res.preflight)}, indent=2))
    print(
        f"executed={res.executed} order_id={res.order_id} status={res.order_status} "
        f"retcode={res.broker_retcode} position_ticket={res.broker_position_ticket} "
        f"fill_price={res.fill_price} reconciled={res.reconciled} closed={res.closed} "
        f"notes={res.notes}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
