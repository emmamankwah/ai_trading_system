"""Unit test validating config/sessions.yaml uses IANA timezone and ordered blackouts."""

from __future__ import annotations

from pathlib import Path
from zoneinfo import ZoneInfo

import yaml  # type: ignore[import-untyped]


def test_sessions_yaml_uses_valid_iana_timezone_and_windows() -> None:
    raw = yaml.safe_load(Path("config/sessions.yaml").read_text(encoding="utf-8"))
    tz_name = raw["rollover"]["timezone"]
    assert tz_name == "America/New_York"
    assert ZoneInfo(tz_name).key == "America/New_York"
    stale = raw["stale_thresholds_seconds"]
    assert stale["active_london_ny"] < stale["asian_offpeak"]
    news = raw["news_blackout_minutes"]
    for key in ("central_bank", "macro_tier1", "macro_tier2"):
        assert news[key]["before"] > 0 and news[key]["after"] > 0
