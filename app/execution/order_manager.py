"""Idempotent 10-state OrderManager routing approved Ed25519 tokens to ExecutionAdapter."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from app.db.audit import AuditLogProtocol
from app.db.trading_repo import TradingRepository
from app.domain.enums import OrderStatus, Side
from app.domain.execution import OrderDTO, OrderFill, OrderRequest
from app.domain.market import InstrumentDTO
from app.domain.portfolio import ClosedTradeDTO, PositionDTO, RiskDecisionDTO
from app.domain.risk import RiskApprovalToken
from app.execution.adapter import ExecutionAdapter
from app.portfolio.manager import PortfolioManager


class OrderManager:
    """Dispatches strictly risk-approved orders and manages risk-reducing closes."""

    def __init__(
        self,
        *,
        adapter: ExecutionAdapter,
        portfolio_manager: PortfolioManager,
        audit_log: AuditLogProtocol | None = None,
        trading_repo: TradingRepository | None = None,
        broker_account_id: str | None = None,
    ) -> None:
        self._adapter = adapter
        self._pm = portfolio_manager
        self._audit = audit_log
        self._repo = trading_repo
        self._broker_account_id = broker_account_id or adapter.execution_mode.value.upper()
        self._orders: list[OrderDTO] = []

    @property
    def adapter(self) -> ExecutionAdapter:
        return self._adapter

    def list_orders(self, limit: int = 50) -> list[OrderDTO]:
        if self._orders:
            return list(reversed(self._orders))[:limit]
        return self._adapter.list_orders(limit=limit)

    def submit_approved(
        self,
        *,
        decision: RiskDecisionDTO,
        token: RiskApprovalToken,
        instrument: InstrumentDTO,
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, OrderFill | None, PositionDTO | None]:
        """Submit order strictly from an APPROVED RiskDecision and matching Ed25519 token."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        if decision.verdict != "APPROVED" or decision.approved_lot_size is None:
            raise ValueError("OrderManager refuses non-APPROVED RiskDecision")
        if token.execution_mode != self._adapter.execution_mode:
            raise ValueError(
                f"Execution mode mismatch: token={token.execution_mode}, "
                f"adapter={self._adapter.execution_mode}"
            )

        request = OrderRequest(
            order_id=uuid4(),
            client_order_id=f"AIFX-{decision.decision_id.hex[:12]}",
            risk_decision_id=decision.decision_id,
            correlation_id=decision.correlation_id,
            execution_mode=self._adapter.execution_mode,
            symbol=decision.symbol,
            side=decision.side,
            volume_lots=decision.approved_lot_size,
            entry_ref_price=token.entry_ref_price,
            stop_loss=token.stop_loss,
            take_profit=token.take_profit,
            max_slippage_pips=token.max_slippage_pips,
            approval_token_id=token.token_id,
        )
        order, fill = self._adapter.submit_order(request=request, token=token, now_utc=now)
        self._orders.append(order)

        position: PositionDTO | None = None
        if order.status == OrderStatus.FILLED and fill is not None:
            position = PositionDTO(
                correlation_id=decision.correlation_id,
                execution_mode=self._adapter.execution_mode,
                broker_position_ticket=fill.broker_position_ticket,
                symbol=instrument.symbol,
                side=decision.side,
                open_lot=fill.fill_lot,
                remaining_lot=fill.fill_lot,
                entry_price=fill.fill_price,
                current_sl=token.stop_loss,
                current_tp=token.take_profit,
                opened_at_utc=now,
            )
            self._pm.open_position(position)

        if self._repo is not None:
            self._repo.record_order(
                order,
                risk_decision_id=decision.decision_id,
                broker_account_id=self._broker_account_id,
            )
            if fill is not None:
                self._repo.record_fill(fill)
            if position is not None:
                self._repo.record_position(position, opening_order_id=order.order_id)
            self._repo.record_portfolio_snapshot(self._pm.snapshot(now_utc=now))

        if self._audit is not None:
            self._audit.append(
                actor_zone="ZONE_3_EXECUTION",
                actor_id="order_manager",
                event_type="execution.order.updated",
                entity_type="order",
                entity_id=str(order.order_id),
                correlation_id=str(order.correlation_id),
                payload={
                    "symbol": order.symbol,
                    "side": order.side.value,
                    "volume_lots": str(order.volume_lots),
                    "status": order.status.value,
                    "execution_mode": order.execution_mode.value,
                },
            )
        return order, fill, position

    def close_position_by_id(
        self,
        *,
        position_id: UUID,
        exit_price: Decimal,
        contract_size: Decimal,
        reason: str,
        actor_id: str = "system",
        quote_to_account_rate: Decimal = Decimal("1"),
        now_utc: datetime | None = None,
    ) -> tuple[OrderDTO, ClosedTradeDTO]:
        """Strictly risk-reducing close of an existing open position."""
        now = (now_utc or datetime.now(UTC)).astimezone(UTC)
        pos = next(
            (p for p in self._pm.list_open_positions() if p.position_id == position_id),
            None,
        )
        if pos is None:
            raise KeyError(f"Open position {position_id} not found")

        order, fill = self._adapter.close_position(
            position=pos, exit_price=exit_price, reason=reason, now_utc=now
        )
        self._orders.append(order)
        fill_price = fill.fill_price if fill is not None else exit_price
        commission = fill.commission if fill is not None else Decimal("0")
        raw_pnl = self._pm.compute_gross_pnl(
            side=pos.side,
            entry_price=pos.entry_price,
            exit_price=fill_price,
            lots=pos.remaining_lot,
            contract_size=contract_size,
        )
        gross_pnl = (raw_pnl * quote_to_account_rate).quantize(Decimal("0.01"))
        trade = self._pm.close_position(
            pos.position_id,
            exit_price=fill_price,
            gross_pnl=gross_pnl,
            commission=commission,
            close_reason=reason,
            closed_at_utc=now,
        )
        if self._repo is not None:
            closed_pos = pos.model_copy(
                update={
                    "remaining_lot": Decimal("0"),
                    "unrealized_pnl": Decimal("0"),
                    "realized_pnl": trade.net_pnl,
                    "status": "CLOSED",
                    "close_reason": reason,
                }
            )
            self._repo.record_position(closed_pos)
            self._repo.record_portfolio_snapshot(self._pm.snapshot(now_utc=now))
        if self._audit is not None:
            self._audit.append(
                actor_zone="ZONE_3_EXECUTION",
                actor_id=actor_id,
                event_type="execution.position.closed",
                entity_type="position",
                entity_id=str(pos.position_id),
                correlation_id=str(pos.correlation_id),
                payload={
                    "symbol": pos.symbol,
                    "side": pos.side.value,
                    "exit_price": str(fill_price),
                    "net_pnl": str(trade.net_pnl),
                    "reason": reason,
                },
            )
        return order, trade

    def emergency_flatten_all(
        self,
        *,
        prices_by_symbol: dict[str, tuple[Decimal, Decimal]],
        contract_sizes: dict[str, Decimal],
        actor_id: str = "kill_switch",
        now_utc: datetime | None = None,
    ) -> list[ClosedTradeDTO]:
        """Close all open positions using current Bid (BUY) / Ask (SELL) prices."""
        closed: list[ClosedTradeDTO] = []
        for pos in list(self._pm.list_open_positions()):
            pair_px = prices_by_symbol.get(pos.symbol)
            if pair_px is None:
                continue
            bid, ask = pair_px
            exit_px = bid if pos.side == Side.BUY else ask
            contract = contract_sizes.get(pos.symbol, Decimal("100000"))
            rate = (
                (Decimal("1") / exit_px)
                if pos.symbol.startswith("USD") and not pos.symbol.endswith("USD")
                else Decimal("1")
            )
            _, trade = self.close_position_by_id(
                position_id=pos.position_id,
                exit_price=exit_px,
                contract_size=contract,
                reason="emergency_flatten",
                actor_id=actor_id,
                quote_to_account_rate=rate,
                now_utc=now_utc,
            )
            closed.append(trade)
        return closed
