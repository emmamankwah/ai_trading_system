"""Shared ExecutionAdapter protocol decoupling OrderManager from paper_sim vs demo_mt5."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Protocol

from app.domain.enums import ExecutionMode
from app.domain.execution import OrderDTO, OrderFill, OrderRequest
from app.domain.portfolio import PositionDTO
from app.domain.risk import RiskApprovalToken


class ExecutionAdapter(Protocol):
    """Execution adapter protocol implemented identically by paper_sim and demo_mt5."""

    execution_mode: ExecutionMode

    def submit_order(
        self,
        *,
        request: OrderRequest,
        token: RiskApprovalToken,
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None]: ...

    def close_position(
        self,
        *,
        position: PositionDTO,
        exit_price: Decimal,
        reason: str,
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None]: ...

    def list_orders(self, limit: int = 50) -> list[OrderDTO]: ...

    def list_fills(self, limit: int = 50) -> list[OrderFill]: ...
