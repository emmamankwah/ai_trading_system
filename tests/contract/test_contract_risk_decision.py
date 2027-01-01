"""Contract test: RiskDecisionDTO and RuleCheckDTO JSON serialization."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from app.domain.enums import Side
from app.domain.portfolio import RiskDecisionDTO, RuleCheckDTO


def test_risk_decision_dto_round_trip() -> None:
    decision = RiskDecisionDTO(
        proposal_id=uuid4(),
        evaluation_id=uuid4(),
        correlation_id=uuid4(),
        policy_version_id="policy_v1_demo_default",
        symbol="EURUSD",
        side=Side.BUY,
        verdict="APPROVED",
        approved_lot_size=Decimal("0.30"),
        rule_checks=[
            RuleCheckDTO(gate=0, rule="Kill Switch", passed=True, observed="ARMED", limit="ARMED")
        ],
        rejection_codes=[],
        decided_at_utc=datetime(2026, 10, 5, 14, 0, tzinfo=UTC),
    )
    restored = RiskDecisionDTO.model_validate_json(decision.model_dump_json())
    assert restored.approved_lot_size == Decimal("0.30")
    assert restored.rule_checks[0].passed is True
