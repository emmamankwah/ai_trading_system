"""Unit test validating config/agents.yaml keeps runtime LLMs OFF and weights normalized."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import yaml  # type: ignore[import-untyped]


def test_agents_yaml_locks_llm_disabled_and_sums_fusion_weights() -> None:
    raw = yaml.safe_load(Path("config/agents.yaml").read_text(encoding="utf-8"))
    assert raw["runtime_llm_enabled"] is False
    assert raw["strategy"]["primary_strategy_id"] != raw["strategy"]["evaluator_id"]
    weights = raw["ml"]["weights"]
    total = Decimal(weights["technical"]) + Decimal(weights["ml"]) + Decimal(weights["fundamental"])
    assert total == Decimal("1.00")
    assert Decimal(raw["llm_budget"]["daily_usd_cap"]) == Decimal("0.00")
    assert raw["llm_budget"]["daily_token_cap"] == 0
