"""Order execution request, fill, and order lifecycle DTOs (Decimal precision)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import ExecutionMode, OrderStatus, Side


class OrderRequest(BaseModel):
    """Validated order dispatch request created strictly from an APPROVED RiskDecision."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    order_id: UUID = Field(default_factory=uuid4)
    client_order_id: str
    risk_decision_id: UUID
    correlation_id: UUID
    execution_mode: ExecutionMode
    symbol: str = Field(pattern=r"^[A-Z]{6}$")
    side: Side
    volume_lots: Decimal = Field(gt=0)
    entry_ref_price: Decimal = Field(gt=0)
    stop_loss: Decimal = Field(gt=0)
    take_profit: Decimal = Field(gt=0)
    max_slippage_pips: Decimal = Field(ge=0)
    approval_token_id: UUID


class OrderFill(BaseModel):
    """Recorded execution fill (paper simulator or MT5 demo)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    fill_id: UUID = Field(default_factory=uuid4)
    order_id: UUID
    execution_mode: ExecutionMode
    broker_deal_ticket: str
    broker_position_ticket: str | None = None
    fill_price: Decimal = Field(gt=0)
    fill_lot: Decimal = Field(gt=0)
    commission: Decimal = Decimal("0")
    swap: Decimal = Decimal("0")
    slippage_pips: Decimal = Decimal("0")
    filled_at_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))


class OrderDTO(BaseModel):
    """Order lifecycle view matching `frontend_spec.md` §5.2."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    order_id: UUID
    client_order_id: str
    correlation_id: UUID
    execution_mode: ExecutionMode
    symbol: str
    side: Side
    volume_lots: Decimal
    status: OrderStatus
    broker_retcode: int | None = None
    updated_at_utc: datetime
