"""Contract test: HitlDecisionRequest and HitlDecisionResponseDTO schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.domain.strategy import HitlDecisionRequest, HitlDecisionResponseDTO


def test_hitl_decision_request_and_response_contracts() -> None:
    req = HitlDecisionRequest(decision="APPROVE", reason="Checked chart and spread")
    assert req.decision == "APPROVE"

    with pytest.raises(ValidationError):
        HitlDecisionRequest(decision="AUTO_EXECUTE")  # type: ignore[arg-type]

    resp = HitlDecisionResponseDTO(
        proposal_id="p-123",
        outcome="RISK_APPROVED_ORDER_CREATED",
        order_id="o-456",
    )
    restored = HitlDecisionResponseDTO.model_validate_json(resp.model_dump_json())
    assert restored == resp
