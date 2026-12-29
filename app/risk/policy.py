"""Versioned deterministic RiskPolicy model loaded from `config/risk_policy.yaml`."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict, Field

from app.domain.portfolio import RiskPolicyViewDTO


class RiskPolicy(BaseModel):
    """Immutable deterministic risk limits enforced by Gates 0–9."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    policy_version_id: str = "policy_v1_demo_default"
    approved_by_human: str = "PENDING_HUMAN_RATIFICATION"
    effective_from_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))

    risk_per_trade_pct: Decimal = Decimal("0.5")
    max_pair_exposure_pct: Decimal = Decimal("1.0")
    max_currency_exposure_pct: Decimal = Decimal("1.5")
    max_correlated_cluster_pct: Decimal = Decimal("1.5")
    max_total_open_risk_pct: Decimal = Decimal("2.5")
    max_effective_leverage: Decimal = Decimal("5.0")
    margin_level_floor_pct: Decimal = Decimal("500.0")

    daily_dd_limit_pct: Decimal = Decimal("2.0")
    weekly_dd_limit_pct: Decimal = Decimal("4.0")
    max_dd_limit_pct: Decimal = Decimal("8.0")

    max_open_positions: int = 3
    min_net_rr: Decimal = Decimal("1.5")
    min_sl_pips: Decimal = Decimal("10.0")
    max_sl_pips: Decimal = Decimal("150.0")

    max_orders_per_min: int = 2
    max_orders_per_hour: int = 6
    max_orders_per_day: int = 12
    post_sl_symbol_cooldown_minutes: int = 30

    def to_view_dto(self) -> RiskPolicyViewDTO:
        return RiskPolicyViewDTO(
            policy_version_id=self.policy_version_id,
            approved_by_human=self.approved_by_human,
            effective_from_utc=self.effective_from_utc,
            limits=[
                {
                    "key": "risk_per_trade_pct",
                    "value": str(self.risk_per_trade_pct),
                    "unit": "%",
                    "label": "Max risk per trade",
                },
                {
                    "key": "max_pair_exposure_pct",
                    "value": str(self.max_pair_exposure_pct),
                    "unit": "%",
                    "label": "Max pair exposure",
                },
                {
                    "key": "max_currency_exposure_pct",
                    "value": str(self.max_currency_exposure_pct),
                    "unit": "%",
                    "label": "Max currency exposure",
                },
                {
                    "key": "max_total_open_risk_pct",
                    "value": str(self.max_total_open_risk_pct),
                    "unit": "%",
                    "label": "Max total open risk",
                },
                {
                    "key": "max_effective_leverage",
                    "value": str(self.max_effective_leverage),
                    "unit": "x",
                    "label": "Max effective leverage",
                },
                {
                    "key": "margin_level_floor_pct",
                    "value": str(self.margin_level_floor_pct),
                    "unit": "%",
                    "label": "Margin level floor",
                },
                {
                    "key": "min_net_rr",
                    "value": str(self.min_net_rr),
                    "unit": "R",
                    "label": "Min net R:R",
                },
                {
                    "key": "min_sl_pips",
                    "value": str(self.min_sl_pips),
                    "unit": "pips",
                    "label": "Min SL distance",
                },
                {
                    "key": "max_sl_pips",
                    "value": str(self.max_sl_pips),
                    "unit": "pips",
                    "label": "Max SL distance",
                },
            ],
            daily_dd_limit_pct=self.daily_dd_limit_pct,
            weekly_dd_limit_pct=self.weekly_dd_limit_pct,
            max_dd_limit_pct=self.max_dd_limit_pct,
            max_open_positions=self.max_open_positions,
        )


def load_risk_policy(path: Path = Path("config/risk_policy.yaml")) -> RiskPolicy:
    """Load non-secret RiskPolicy from YAML, falling back to safe defaults if absent."""
    if not path.exists():
        return RiskPolicy()
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    rl = raw.get("risk_limits", {})
    dd = raw.get("drawdown_breakers", {})
    pos = raw.get("position_and_rr", {})
    rate = raw.get("rate_limits", {})
    return RiskPolicy(
        policy_version_id=str(raw.get("policy_version_id", "policy_v1_demo_default")),
        approved_by_human=str(raw.get("approved_by_human", "PENDING_HUMAN_RATIFICATION")),
        risk_per_trade_pct=Decimal(str(rl.get("risk_per_trade_pct", "0.5"))),
        max_pair_exposure_pct=Decimal(str(rl.get("max_pair_exposure_pct", "1.0"))),
        max_currency_exposure_pct=Decimal(str(rl.get("max_currency_exposure_pct", "1.5"))),
        max_correlated_cluster_pct=Decimal(str(rl.get("max_correlated_cluster_pct", "1.5"))),
        max_total_open_risk_pct=Decimal(str(rl.get("max_total_open_risk_pct", "2.5"))),
        max_effective_leverage=Decimal(str(rl.get("max_effective_leverage", "5.0"))),
        margin_level_floor_pct=Decimal(str(rl.get("margin_level_floor_pct", "500.0"))),
        daily_dd_limit_pct=Decimal(str(dd.get("daily_dd_limit_pct", "2.0"))),
        weekly_dd_limit_pct=Decimal(str(dd.get("weekly_dd_limit_pct", "4.0"))),
        max_dd_limit_pct=Decimal(str(dd.get("max_dd_limit_pct", "8.0"))),
        max_open_positions=int(pos.get("max_open_positions", 3)),
        min_net_rr=Decimal(str(pos.get("min_net_rr", "1.5"))),
        min_sl_pips=Decimal(str(pos.get("min_sl_pips", "10.0"))),
        max_sl_pips=Decimal(str(pos.get("max_sl_pips", "150.0"))),
        max_orders_per_min=int(rate.get("max_orders_per_min", 2)),
        max_orders_per_hour=int(rate.get("max_orders_per_hour", 6)),
        max_orders_per_day=int(rate.get("max_orders_per_day", 12)),
        post_sl_symbol_cooldown_minutes=int(rate.get("post_sl_symbol_cooldown_minutes", 30)),
    )
