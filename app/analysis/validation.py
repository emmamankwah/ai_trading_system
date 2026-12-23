"""Input validation utilities for OHLC candle DataFrames.

Validates structural integrity, numeric validity, OHLC price relationships,
row-count safety bounds, and optional timestamp monotonicity/uniqueness.
No trading decisions are made here.
"""

from collections.abc import Sequence

import numpy as np
import pandas as pd

DEFAULT_MAX_ROWS = 500_000


def _validate_timestamp_series(series: pd.Series | pd.Index) -> None:
    """Validate that timestamps contain no nulls and are strictly increasing."""
    try:
        ts = pd.to_datetime(series, errors="raise")
    except (TypeError, ValueError) as exc:
        raise ValueError("Data contains invalid timestamps") from exc

    if pd.isna(ts).any():
        raise ValueError("Data contains missing timestamps")

    ts_index = pd.DatetimeIndex(ts)
    if ts_index.has_duplicates:
        raise ValueError("Data contains duplicate timestamps")
    if not ts_index.is_monotonic_increasing:
        raise ValueError("Timestamps must be strictly monotonically increasing")


def validate_ohlc(
    data: pd.DataFrame,
    required: Sequence[str] = ("high", "low", "close"),
    *,
    max_rows: int = DEFAULT_MAX_ROWS,
    validate_timestamps: bool = True,
) -> pd.DataFrame:
    """Validate OHLC candle data and return a float copy of required columns.

    Args:
        data: Input candle DataFrame.
        required: Column names that must be present and returned.
        max_rows: Safety cap on maximum allowed rows to prevent memory abuse.
        validate_timestamps: When True, validates chronological ordering and
            uniqueness if a ``timestamp`` column or ``DatetimeIndex`` is present.

    Returns:
        A float-typed copy of ``data`` containing the ``required`` columns.

    Raises:
        ValueError: If the DataFrame is empty, oversized, missing required
            columns, contains NaN/non-finite/non-positive values, violates
            OHLC bounds, or has invalid/non-monotonic/duplicate timestamps.
    """
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    if isinstance(max_rows, bool) or not isinstance(max_rows, int) or max_rows <= 0:
        raise ValueError("max_rows must be a positive integer")
    if data.empty:
        raise ValueError("Data must not be empty")
    if len(data) > max_rows:
        raise ValueError(f"Data exceeds max_rows safety limit ({len(data)} > {max_rows})")

    if validate_timestamps:
        if "timestamp" in data.columns:
            _validate_timestamp_series(data["timestamp"])
        elif isinstance(data.index, pd.DatetimeIndex):
            _validate_timestamp_series(data.index)

    required_list = list(required)
    missing = [col for col in required_list if col not in data.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    # Validate 'open' as well whenever present alongside OHLC columns.
    cols_to_validate = list(required_list)
    if "open" in data.columns and "open" not in cols_to_validate:
        cols_to_validate.append("open")

    checked = data[cols_to_validate].copy()
    if checked.isna().any().any():
        raise ValueError("Data contains missing values")
    for col in cols_to_validate:
        col_series = checked[col]
        if pd.api.types.is_bool_dtype(col_series) or (
            col_series.dtype == object and any(isinstance(v, bool) for v in col_series)
        ):
            raise ValueError("Data contains invalid numbers")
    try:
        checked = checked.astype(float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Data contains invalid numbers") from exc
    if not np.isfinite(checked.to_numpy()).all():
        raise ValueError("Data contains invalid numbers")
    if (checked <= 0).any().any():
        raise ValueError("Prices must be positive")

    col_set = set(checked.columns)
    if {"high", "low"} <= col_set and (checked["high"] < checked["low"]).any():
        raise ValueError("High must not be lower than low")
    if {"high", "low", "close"} <= col_set and (
        (checked["close"] < checked["low"]) | (checked["close"] > checked["high"])
    ).any():
        raise ValueError("Close must be within [low, high] range")
    if {"high", "low", "open"} <= col_set and (
        (checked["open"] < checked["low"]) | (checked["open"] > checked["high"])
    ).any():
        raise ValueError("Open must be within [low, high] range")

    return checked[required_list].copy()
