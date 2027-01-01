"""Unit tests for AlertManager ring-buffer max capacity eviction."""

from __future__ import annotations

import pytest

from app.monitoring.alerts import AlertManager


@pytest.mark.unit
def test_alert_manager_evicts_oldest_beyond_capacity() -> None:
    mgr = AlertManager(max_items=2)
    a1 = mgr.emit(severity="INFO", code="C1", message="m1")
    a2 = mgr.emit(severity="WARNING", code="C2", message="m2")
    a3 = mgr.emit(severity="CRITICAL", code="C3", message="m3")
    ids = [a.id for a in mgr.list_alerts(limit=10)]
    assert a1.id not in ids
    assert ids == [a3.id, a2.id]
