# Support & Resistance Analysis Module (Planned — Phase 2)

- **Status**: Planned (`app/analysis/support_resistance.py` not yet implemented)
- **Replaces**: Legacy empty placeholder directory `supportandresistance_analysis/`

## Planned Design Contract (Per Mission 001 / ADR-001)

In Phase 2, `SupportResistanceAnalyzer` will consume validated completed OHLC candles (`validate_ohlc`) and emit **shaded price zones** rather than single brittle price lines, matching the dashboard and strategy contracts:

- `zone_low` (`Decimal` / `float`): Lower boundary of the S/R zone.
- `zone_high` (`Decimal` / `float`): Upper boundary of the S/R zone.
- `zone_type`: `"support"` | `"resistance"`.
- `touches` (`int`): Number of confirmed historical rejections/touches.
- `strength` (`float` in `[0.0, 1.0]`): Deterministic composite strength score.
- `timeframe` (`Timeframe`): Originating chart timeframe (e.g., `H1`, `H4`, `D1`).

Like all modules in `app/analysis/`, `SupportResistanceAnalyzer` will be purely deterministic, free of look-ahead bias (completed candles only), and isolated from order execution.
