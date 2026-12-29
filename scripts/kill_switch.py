"""Out-of-band Emergency Kill Switch sentinel CLI (independent of FastAPI).

Usage:
    python scripts/kill_switch.py --trip
    python scripts/kill_switch.py --status
"""

from __future__ import annotations

import argparse
import os
from datetime import UTC, datetime
from pathlib import Path

DEFAULT_SENTINEL = Path(
    os.environ.get("KILL_SWITCH_SENTINEL_PATH", r"C:\ProgramData\ai_forex\KILL_SWITCH.LOCK")
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Out-of-band AI Forex Kill Switch CLI")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--trip", action="store_true", help="Write OS sentinel lockfile")
    group.add_argument("--status", action="store_true", help="Check OS sentinel status")
    parser.add_argument("--path", type=Path, default=DEFAULT_SENTINEL)
    args = parser.parse_args()

    sentinel: Path = args.path
    if args.trip:
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_text(f"TRIPPED_AT_UTC={datetime.now(UTC).isoformat()}\n", encoding="utf-8")
        print(f"LOCKED_OUT: Sentinel written to {sentinel}")
        return 0

    if sentinel.exists():
        print(f"LOCKED_OUT: Sentinel present at {sentinel}")
        return 2
    print(f"CLEAR: No sentinel at {sentinel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
