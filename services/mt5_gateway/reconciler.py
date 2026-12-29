"""Startup and periodic broker-vs-DB position reconciler (Mission 001 §6.1)."""

from __future__ import annotations

from dataclasses import dataclass

from services.mt5_gateway.protocol import BrokerPosition


@dataclass(frozen=True)
class ReconciliationReport:
    """Comparison result between MT5 broker positions and persisted DB positions."""

    matched: bool
    unmapped_broker_tickets: list[str]
    missing_broker_tickets: list[str]


class MT5Reconciler:
    """Detects unmapped open positions or missing broker tickets (triggers LOCKED_OUT)."""

    @staticmethod
    def reconcile(
        *,
        broker_positions: list[BrokerPosition],
        known_tickets: set[str],
    ) -> ReconciliationReport:
        broker_tickets = {p.ticket for p in broker_positions}
        unmapped = sorted(broker_tickets - known_tickets)
        missing = sorted(known_tickets - broker_tickets)
        return ReconciliationReport(
            matched=(len(unmapped) == 0 and len(missing) == 0),
            unmapped_broker_tickets=unmapped,
            missing_broker_tickets=missing,
        )
