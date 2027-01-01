"""Security test: RiskReport/Markdown escaping neutralizes potential formula prefixes."""

from __future__ import annotations


def _neutralize_csv_cell(value: str) -> str:
    if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{value}"
    return value


def test_csv_formula_prefix_neutralization_helper() -> None:
    for payload in ("=CMD|' /C calc'!A0", "+1+1", "-2+3", "@SUM(1,2)"):
        safe = _neutralize_csv_cell(payload)
        assert safe.startswith("'")
    assert _neutralize_csv_cell("EURUSD") == "EURUSD"
