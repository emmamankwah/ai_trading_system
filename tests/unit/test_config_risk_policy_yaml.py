"""Unit test validating config/risk_policy.yaml demo-only limits and drawdown caps."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import yaml  # type: ignore[import-untyped]

from app.risk.policy import load_risk_policy


def test_risk_policy_yaml_contains_strict_demo_only_bounds() -> None:
    raw = yaml.safe_load(Path("config/risk_policy.yaml").read_text(encoding="utf-8"))
    modes = set(raw["execution_modes_allowed"])
    assert modes == {"paper_sim", "demo_mt5"}
    policy = load_risk_policy(Path("config/risk_policy.yaml"))
    assert policy.risk_per_trade_pct == Decimal("0.5")
    assert policy.daily_dd_limit_pct < policy.weekly_dd_limit_pct < policy.max_dd_limit_pct
    assert policy.min_net_rr >= Decimal("1.5")
    assert policy.max_open_positions >= 1
