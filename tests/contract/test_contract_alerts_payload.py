"""Contract test: AlertManager emits and acknowledges alerts with strict payload fields."""

from __future__ import annotations

from app.monitoring.alerts import AlertManager


def test_alert_manager_emit_and_acknowledge_contract() -> None:
    mgr = AlertManager(max_items=10)
    alert = mgr.emit(
        severity="WARNING",
        code="SPREAD_WIDE",
        message="EURUSD spread elevated",
    )
    assert alert.acked_at_utc is None
    assert mgr.unacked_count == 1
    assert len(mgr.list_alerts()) == 1

    acked = mgr.acknowledge(alert.id, actor_id="operator")
    assert acked is not None
    assert acked.acked_at_utc is not None
    assert acked.acked_by == "operator"
    assert mgr.unacked_count == 0
