"""DeterministicFundamentalAgent evaluating calendar blackouts and macro surprise bias."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID, uuid4

from app.domain.analysis import FundamentalAssessmentDTO
from app.market_data.calendar import EconomicCalendarGuard


def _parse_numeric(raw: str | None) -> Decimal | None:
    if not raw:
        return None
    cleaned = raw.strip().replace("%", "").replace(",", "")
    for suffix in ("K", "M", "B", "T"):
        if cleaned.upper().endswith(suffix):
            cleaned = cleaned[:-1]
            break
    try:
        val = Decimal(cleaned)
    except InvalidOperation:
        return None
    return val if val.is_finite() else None


class DeterministicFundamentalAgent:
    """Zero-LLM fundamental bias agent querying EconomicCalendarGuard point-in-time."""

    def __init__(self, calendar_guard: EconomicCalendarGuard | None = None) -> None:
        self._calendar = calendar_guard

    def assess(
        self,
        symbol: str,
        *,
        as_of_utc: datetime | None = None,
        correlation_id: UUID | None = None,
    ) -> FundamentalAssessmentDTO:
        now = (as_of_utc or datetime.now(UTC)).astimezone(UTC)
        cid = correlation_id or uuid4()
        if self._calendar is None:
            return FundamentalAssessmentDTO(
                symbol=symbol,
                as_of_utc=now,
                news_blackout_active=False,
                blocking_event_title=None,
                bias_score=Decimal("0"),
                sentiment_label="NEUTRAL",
                generator_type="DETERMINISTIC",
                rationale="No economic calendar guard configured",
                correlation_id=cid,
            )

        base_ccy = symbol[:3]
        quote_ccy = symbol[3:6]
        blocking = self._calendar.is_blackout_active_any({base_ccy, quote_ccy}, now)
        events = self._calendar.list_events(as_of_utc=now, enforce_point_in_time=True)

        score = Decimal("0")
        notes: list[str] = []
        for ev in events:
            if ev.currency not in {base_ccy, quote_ccy}:
                continue
            actual = _parse_numeric(ev.actual)
            forecast = _parse_numeric(ev.forecast)
            if actual is None or forecast is None or actual == forecast:
                continue
            direction = Decimal("1") if actual > forecast else Decimal("-1")
            if ev.currency == quote_ccy:
                direction = -direction
            weight = Decimal("0.20") if ev.impact == "HIGH" else Decimal("0.10")
            score += direction * weight
            notes.append(f"{ev.currency} {ev.title}: {ev.actual} vs {ev.forecast}")

        score = max(Decimal("-1"), min(Decimal("1"), score))
        label: Literal["BULLISH", "BEARISH", "NEUTRAL"]
        if score >= Decimal("0.15"):
            label = "BULLISH"
        elif score <= Decimal("-0.15"):
            label = "BEARISH"
        else:
            label = "NEUTRAL"

        if blocking is not None:
            rationale = f"Active news blackout: {blocking.currency} {blocking.title}"
        elif notes:
            rationale = "; ".join(notes[:3])
        else:
            rationale = "No active blackouts or directional macro surprises"

        return FundamentalAssessmentDTO(
            symbol=symbol,
            as_of_utc=now,
            news_blackout_active=blocking is not None,
            blocking_event_title=blocking.title if blocking is not None else None,
            bias_score=score.quantize(Decimal("0.0001")),
            sentiment_label=label,
            generator_type="DETERMINISTIC",
            rationale=rationale,
            correlation_id=cid,
        )
