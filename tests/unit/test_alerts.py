"""Unit tests for AlertManager creation, filtering, and acknowledgement."""

from __future__ import annotations

import pytest

from app.monitoring.alerts import AlertManager


@pytest.mark.unit
def test_alert_manager_emit_filter_and_acknowledge() -> None:
    mgr = AlertManager(max_items=5)
    a1 = mgr.emit(severity="WARNING", code="STALE_FEED", message="Feed stale")
    a2 = mgr.emit(severity="CRITICAL", code="RECON_MISMATCH", message="Mismatch")
    assert mgr.unacked_count == 2
    assert mgr.list_alerts(unacked_only=True)[0].id == a2.id

    acked = mgr.acknowledge(a1.id, actor_id="operator")
    assert acked is not None and acked.acked_by == "operator"
    assert mgr.unacked_count == 1
    assert mgr.acknowledge("missing", actor_id="operator") is None
