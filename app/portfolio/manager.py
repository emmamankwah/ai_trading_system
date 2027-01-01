"""Pure-Python Decimal PortfolioManager tracking balance, equity, positions, and drawdowns."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from app.domain.enums import ExecutionMode, Side
from app.domain.portfolio import ClosedTradeDTO, PortfolioSnapshotDTO, PositionDTO

_NY_TZ = ZoneInfo("America/New_York")


class PortfolioManager:
    """Deterministic account and position ledger (zero float arithmetic)."""

    def __init__(
        self,
        *,
        initial_balance: Decimal = Decimal("10000.00"),
        account_ccy: str = "USD",
        execution_mode: ExecutionMode = ExecutionMode.PAPER_SIM,
    ) -> None:
        self._balance = initial_balance
        self._daily_start_equity = initial_balance
        self._weekly_start_equity = initial_balance
        self._peak_equity = initial_balance
        self._last_roll_day: tuple[int, int, int] | None = None
        self._last_roll_week: tuple[int, int] | None = None
        self._account_ccy = account_ccy
        self._mode = execution_mode
        self._positions: dict[UUID, PositionDTO] = {}
        self._closed: list[ClosedTradeDTO] = []

    def mark_to_market(
        self,
        *,
        symbol: str,
        bid: Decimal,
        ask: Decimal,
        contract_size: Decimal,
        quote_to_account_rate: Decimal = Decimal("1"),
    ) -> None:
        """Update unrealized PnL strictly via Bid for BUY and Ask for SELL."""
        for pid, pos in list(self._positions.items()):
            if pos.symbol != symbol:
                continue
            mark_price = bid if pos.side == Side.BUY else ask
            raw_pnl = self.compute_gross_pnl(
                side=pos.side,
                entry_price=pos.entry_price,
                exit_price=mark_price,
                lots=pos.remaining_lot,
                contract_size=contract_size,
            )
            unrealized = (raw_pnl * quote_to_account_rate).quantize(Decimal("0.01"))
            self._positions[pid] = pos.model_copy(update={"unrealized_pnl": unrealized})

    def roll_anchors_if_needed(self, now_utc: datetime) -> None:
        """Reset daily (17:00 NY) and weekly (Sunday 17:00 NY) drawdown anchors."""
        ny = now_utc.astimezone(_NY_TZ)
        trading_day_offset = 1 if ny.hour >= 17 else 0
        from datetime import timedelta

        anchor_date = (ny + timedelta(days=trading_day_offset)).date()
        day_key = (anchor_date.year, anchor_date.month, anchor_date.day)
        iso = anchor_date.isocalendar()
        week_key = (iso.year, iso.week)

        floating = sum((p.unrealized_pnl for p in self._positions.values()), Decimal("0"))
        equity = self._balance + floating
        if self._last_roll_day is None:
            self._last_roll_day = day_key
            self._last_roll_week = week_key
            return
        if day_key != self._last_roll_day:
            self._daily_start_equity = equity
            self._last_roll_day = day_key
        if week_key != self._last_roll_week:
            self._weekly_start_equity = equity
            self._last_roll_week = week_key

    def open_position(self, pos: PositionDTO) -> None:
        self._positions[pos.position_id] = pos

    def close_position(
        self,
        position_id: UUID,
        *,
        exit_price: Decimal,
        gross_pnl: Decimal,
        commission: Decimal = Decimal("0"),
        swap: Decimal = Decimal("0"),
        close_reason: str = "manual_close",
        closed_at_utc: datetime | None = None,
    ) -> ClosedTradeDTO:
        pos = self._positions.pop(position_id)
        ts = (closed_at_utc or datetime.now(UTC)).astimezone(UTC)
        net_pnl = gross_pnl - commission + swap
        self._balance = self._balance + net_pnl
        trade = ClosedTradeDTO(
            position_id=pos.position_id,
            correlation_id=pos.correlation_id,
            symbol=pos.symbol,
            side=pos.side,
            lots=pos.remaining_lot,
            entry_price=pos.entry_price,
            exit_price=exit_price,
            gross_pnl=gross_pnl,
            commission=commission,
            swap=swap,
            net_pnl=net_pnl,
            close_reason=close_reason,
            opened_at_utc=pos.opened_at_utc,
            closed_at_utc=ts,
        )
        self._closed.append(trade)
        return trade

    def list_open_positions(self) -> list[PositionDTO]:
        return list(self._positions.values())

    def list_closed_trades(self, limit: int = 50) -> list[ClosedTradeDTO]:
        return list(reversed(self._closed))[:limit]

    def summary_metrics(self, *, now_utc: datetime | None = None) -> dict[str, str]:
        snap = self.snapshot(now_utc=now_utc)
        net_realized = sum((t.net_pnl for t in self._closed), Decimal("0.00"))
        return {
            "balance": str(snap.balance.quantize(Decimal("0.01"))),
            "equity": str(snap.equity.quantize(Decimal("0.01"))),
            "net_realized_pnl": str(net_realized.quantize(Decimal("0.01"))),
            "daily_dd_pct": str(snap.daily_dd_pct.quantize(Decimal("0.0001"))),
            "weekly_dd_pct": str(snap.weekly_dd_pct.quantize(Decimal("0.0001"))),
            "max_dd_pct": str(snap.max_dd_pct.quantize(Decimal("0.0001"))),
            "open_positions_count": str(snap.open_positions_count),
            "closed_trades_count": str(len(self._closed)),
        }

    def snapshot(self, *, now_utc: datetime | None = None) -> PortfolioSnapshotDTO:
        ts = (now_utc or datetime.now(UTC)).astimezone(UTC)
        floating = sum((p.unrealized_pnl for p in self._positions.values()), Decimal("0"))
        equity = self._balance + floating
        if equity > self._peak_equity:
            self._peak_equity = equity
        daily_pnl = equity - self._daily_start_equity
        daily_dd = (
            max(
                Decimal("0"), ((self._daily_start_equity - equity) / self._daily_start_equity) * 100
            )
            if self._daily_start_equity > 0
            else Decimal("0")
        )
        weekly_dd = (
            max(
                Decimal("0"),
                ((self._weekly_start_equity - equity) / self._weekly_start_equity) * 100,
            )
            if self._weekly_start_equity > 0
            else Decimal("0")
        )
        max_dd = (
            max(Decimal("0"), ((self._peak_equity - equity) / self._peak_equity) * 100)
            if self._peak_equity > 0
            else Decimal("0")
        )
        margin_used = sum(
            (p.remaining_lot * Decimal("1000.00") for p in self._positions.values()),
            Decimal("0"),
        )
        free_margin = equity - margin_used
        margin_level = (equity / margin_used * Decimal("100")) if margin_used > 0 else None

        return PortfolioSnapshotDTO(
            execution_mode=self._mode,
            account_ccy=self._account_ccy,
            balance=self._balance,
            equity=equity,
            margin_used=margin_used,
            free_margin=free_margin,
            margin_level_pct=margin_level,
            floating_pnl=floating,
            daily_pnl=daily_pnl,
            daily_start_equity=self._daily_start_equity,
            peak_equity=self._peak_equity,
            daily_dd_pct=daily_dd,
            weekly_dd_pct=weekly_dd,
            max_dd_pct=max_dd,
            open_positions_count=len(self._positions),
            captured_at_utc=ts,
        )

    @staticmethod
    def compute_gross_pnl(
        *,
        side: Side,
        entry_price: Decimal,
        exit_price: Decimal,
        lots: Decimal,
        contract_size: Decimal,
    ) -> Decimal:
        diff = (exit_price - entry_price) if side == Side.BUY else (entry_price - exit_price)
        return diff * lots * contract_size
