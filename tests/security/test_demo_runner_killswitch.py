"""Security test proving DemoTradeRunner fails closed when OS sentinel lockfile exists."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.execution.demo_trade_runner import DemoTradeRunner


@pytest.mark.security
def test_demo_trade_runner_refuses_when_os_sentinel_present(tmp_path: Path) -> None:
    sentinel = tmp_path / "KILL_SWITCH.LOCK"
    sentinel.write_text("LOCKED", encoding="utf-8")
    with pytest.raises(RuntimeError, match="sentinel present"):
        DemoTradeRunner().run(sentinel_path=sentinel)
