"""PendingApprovalQueue for DEMO SEMI-AUTO 60-second HITL operator review."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from app.domain.strategy import HitlApprovalDTO, HybridSignalDTO, StrategyEvaluation, TradeProposal


@dataclass(frozen=True)
class PendingApprovalEntry:
    """Stored proposal awaiting operator decision before Risk Engine re-evaluation."""

    proposal: TradeProposal
    evaluation: StrategyEvaluation
    signal: HybridSignalDTO


class PendingApprovalQueue:
    """In-memory bounded HITL queue enforcing strict expiry pruning."""

    def __init__(self) -> None:
        self._entries: dict[UUID, PendingApprovalEntry] = {}

    def enqueue(
        self,
        *,
        proposal: TradeProposal,
        evaluation: StrategyEvaluation,
        signal: HybridSignalDTO,
    ) -> HitlApprovalDTO:
        self._entries[proposal.proposal_id] = PendingApprovalEntry(
            proposal=proposal,
            evaluation=evaluation,
            signal=signal,
        )
        return self._to_dto(proposal)

    def _prune(self, now_utc: datetime) -> None:
        expired = [
            pid
            for pid, entry in self._entries.items()
            if entry.proposal.expires_at_utc.astimezone(UTC) < now_utc
        ]
        for pid in expired:
            del self._entries[pid]

    def list_active(self, *, now_utc: datetime | None = None) -> list[HitlApprovalDTO]:
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        self._prune(now)
        items = [self._to_dto(entry.proposal) for entry in self._entries.values()]
        items.sort(key=lambda item: item.expires_at_utc)
        return items

    def pop(self, proposal_id: UUID) -> PendingApprovalEntry | None:
        return self._entries.pop(proposal_id, None)

    def get(self, proposal_id: UUID) -> PendingApprovalEntry | None:
        return self._entries.get(proposal_id)

    @property
    def count(self) -> int:
        return len(self._entries)

    @staticmethod
    def _to_dto(proposal: TradeProposal) -> HitlApprovalDTO:
        return HitlApprovalDTO(
            proposal_id=proposal.proposal_id,
            correlation_id=proposal.correlation_id,
            symbol=proposal.symbol,
            side=proposal.side,
            entry_price_ref=proposal.entry_price_ref,
            proposed_sl=proposal.proposed_sl,
            proposed_tp=proposal.proposed_tp,
            evaluation_verdict="PASS",
            indicative_risk=None,
            created_at_utc=proposal.created_at_utc,
            expires_at_utc=proposal.expires_at_utc,
        )
