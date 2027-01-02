"""CLI for real-market MetaTrader 5 Demo (`demo_mt5`) preflight and $50-risk execution."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from decimal import Decimal
from pathlib import Path

import httpx

from app.db import open_persistent_stores
from app.domain.enums import Timeframe
from app.execution.live_demo_trade_runner import (
    LiveDemoExecutionResult,
    LiveMT5DemoConfig,
    LiveMT5DemoTradeRunner,
    load_signing_key_from_b64,
    read_local_env_kv,
    summarize_preflight,
)


def _blocked(reason: str, gateway_url: str, approve: bool) -> int:
    """Print a concise operator-facing BLOCKED message (no traceback) and return exit code 2."""
    print(f"BLOCKED: {reason}", file=sys.stderr)
    print(f"  Gateway URL: {gateway_url}", file=sys.stderr)
    print(
        "  Start the gateway in another shell with: "
        ".\\.venv\\Scripts\\python.exe -m scripts.run_mt5_gateway",
        file=sys.stderr,
    )
    if approve:
        print(
            "  WARNING: --approve was set. Check the MT5 terminal for open demo positions "
            "before retrying; do not assume no order was placed.",
            file=sys.stderr,
        )
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run read-only preflight or HITL-approved $50 DEMO trade on live MT5."
    )
    parser.add_argument("--symbol", default="EURUSD")
    parser.add_argument("--timeframe", default="M15", choices=["M1", "M5", "M15", "H1", "H4", "D1"])
    parser.add_argument("--risk-usd", default="50.00")
    parser.add_argument("--risk-env", type=Path, default=Path(".env.risk.local"))
    parser.add_argument("--model-dir", type=Path, default=Path("data/models"))
    parser.add_argument("--model-version", default="v2.0.0")
    parser.add_argument(
        "--output-json", type=Path, default=Path("data/reports/mt5_demo_trade_telemetry.json")
    )
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--wait-for-open", action="store_true")
    parser.add_argument("--poll-seconds", type=int, default=5)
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
        model_version=args.model_version,
        close_after_seconds=args.close_after_seconds,
        max_tick_age_seconds=args.max_tick_age_seconds,
    )
    runner = LiveMT5DemoTradeRunner(
        config=cfg,
        ipc_auth_token=ipc_token,
        signing_key=load_signing_key_from_b64(priv_b64),
    )
    preflight_only = args.preflight_only or not args.approve
    try:
        res = _execute(runner, cfg.symbol, args, preflight_only)
    except httpx.TimeoutException:
        return _blocked("MT5 Demo Gateway timed out.", gateway_url, args.approve)
    except httpx.TransportError as exc:
        return _blocked(
            f"MT5 Demo Gateway is unreachable ({type(exc).__name__}). Is it running?",
            gateway_url,
            args.approve,
        )
    except httpx.HTTPStatusError as exc:
        return _blocked(
            f"MT5 Demo Gateway rejected the request (HTTP {exc.response.status_code}). "
            "Check MT5_IPC_AUTH_TOKEN in .env.risk.local matches the gateway.",
            gateway_url,
            args.approve,
        )
    except RuntimeError as exc:
        return _blocked(str(exc), gateway_url, args.approve)
    print(json.dumps({"preflight": summarize_preflight(res.preflight)}, indent=2))
    print(
        f"executed={res.executed} order_id={res.order_id} status={res.order_status} "
        f"retcode={res.broker_retcode} position_ticket={res.broker_position_ticket} "
        f"fill_price={res.fill_price} reconciled={res.reconciled} closed={res.closed} "
        f"notes={res.notes}"
    )
    return 0


def _execute(
    runner: LiveMT5DemoTradeRunner,
    symbol: str,
    args: argparse.Namespace,
    preflight_only: bool,
) -> LiveDemoExecutionResult:
    with tempfile.TemporaryDirectory() as td, open_persistent_stores() as (audit_log, trading_repo):
        sentinel = Path(td) / "KILL_SWITCH.LOCK"
        if args.wait_for_open:
            while True:
                check = runner.run(
                    sentinel_path=sentinel,
                    model_dir=args.model_dir,
                    preflight_only=True,
                )
                if check.preflight.tick_valid:
                    break
                print(
                    f"Waiting for live ticks on {symbol}: {check.preflight.market_status} "
                    f"(retrying in {args.poll_seconds}s)",
                    flush=True,
                )
                time.sleep(max(1, args.poll_seconds))
        res = runner.run(
            sentinel_path=sentinel,
            model_dir=args.model_dir,
            output_json_path=args.output_json,
            preflight_only=preflight_only,
            approved_by_human=bool(args.approve),
            audit_log=audit_log if not preflight_only else None,
            trading_repo=trading_repo if not preflight_only else None,
        )
    return res


if __name__ == "__main__":
    raise SystemExit(main())
