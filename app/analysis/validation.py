import numpy as np
import pandas as pd


def validate_ohlc(data: pd.DataFrame, required=("high", "low", "close")) -> pd.DataFrame:
    """Validate candle data; raises ValueError on bad input. Returns a float copy."""
    if not isinstance(data, pd.DataFrame):
        raise ValueError("data must be a pandas DataFrame")
    missing = [c for c in required if c not in data.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    df = data[list(required)].copy()
    if df.isna().any().any():
        raise ValueError("Data contains missing values")
    try:
        df = df.astype(float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Data contains invalid numbers") from exc
    if not np.isfinite(df.to_numpy()).all():
        raise ValueError("Data contains invalid numbers")
    if (df <= 0).any().any():
        raise ValueError("Prices must be positive")
    if {"high", "low"} <= set(df.columns) and (df["high"] < df["low"]).any():
        raise ValueError("High must not be lower than low")
    return df

