"""Spend and runaway-velocity circuit breaker for optional runtime LLM calls."""

from __future__ import annotations

from collections import deque
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal

from app.agents.budget import LlmBudgetPolicy

CircuitState = Literal["NORMAL", "THROTTLED", "LLM_OFFLINE_DEGRADED"]


class LlmCircuitBreaker:
    """Transitions NORMAL -> THROTTLED -> LLM_OFFLINE_DEGRADED on cap or velocity breaches."""

    def __init__(self, policy: LlmBudgetPolicy) -> None:
        self._policy = policy
        self._state: CircuitState = "NORMAL"
        self._daily_spend = Decimal("0.00")
        self._monthly_spend = Decimal("0.00")
        self._daily_tokens = 0
        self._recent_events: deque[tuple[datetime, Decimal]] = deque()
        self._last_reason: str | None = None

    @property
    def state(self) -> CircuitState:
        return self._state

    @property
    def daily_spend_usd(self) -> Decimal:
        return self._daily_spend

    @property
    def monthly_spend_usd(self) -> Decimal:
        return self._monthly_spend

    @property
    def daily_tokens_used(self) -> int:
        return self._daily_tokens

    @property
    def last_reason(self) -> str | None:
        return self._last_reason

    def allow_call(self) -> bool:
        if self._policy.daily_usd_cap <= Decimal("0") or self._policy.daily_token_cap <= 0:
            return False
        return self._state != "LLM_OFFLINE_DEGRADED"

    def record_usage(
        self,
        *,
        cost_usd: Decimal,
        tokens: int,
        now_utc: datetime | None = None,
    ) -> CircuitState:
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        self._daily_spend += cost_usd
        self._monthly_spend += cost_usd
        self._daily_tokens += max(0, tokens)
        self._recent_events.append((now, cost_usd))

        cutoff = now - timedelta(minutes=self._policy.velocity_window_minutes)
        while self._recent_events and self._recent_events[0][0] < cutoff:
            self._recent_events.popleft()

        recent_spend = sum((c for _, c in self._recent_events), Decimal("0"))
        if (
            self._policy.daily_usd_cap > 0
            and recent_spend > self._policy.daily_usd_cap * self._policy.velocity_pct_threshold
        ):
            self._state = "LLM_OFFLINE_DEGRADED"
            self._last_reason = "Runaway velocity breaker tripped"
            return self._state

        if (
            self._daily_spend >= self._policy.daily_usd_cap
            or self._monthly_spend >= self._policy.monthly_usd_cap
            or self._daily_tokens >= self._policy.daily_token_cap
        ):
            self._state = "LLM_OFFLINE_DEGRADED"
            self._last_reason = "Budget or token cap reached"
            return self._state

        if (
            self._policy.daily_usd_cap > 0
            and self._daily_spend >= self._policy.daily_usd_cap * Decimal("0.85")
        ):
            self._state = "THROTTLED"
            self._last_reason = "Spend above 85% daily cap"
        return self._state
