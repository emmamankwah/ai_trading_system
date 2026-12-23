"""Rule-based trend direction and strength analysis. No trading decisions are made here."""

from typing import Any

import pandas as pd

from .indicators import ema, macd
from .validation import validate_ohlc

MIN_CANDLES = 200


class TrendAnalyzer:
    """Scores four symmetric bullish/bearish conditions (EMA20/50/200, price, MACD).

    Bullish and bearish inequalities are evaluated independently so flat or
    tied values score ``0`` on both sides and classify as ``("sideways", "weak")``.
    """

    def analyze(self, data: pd.DataFrame) -> dict[str, Any]:
        """Analyze the latest completed candle for trend direction and strength."""
        df = validate_ohlc(data, ("close",))
        if len(df) < MIN_CANDLES:
            return {
                "status": "insufficient_data",
                "required_candles": MIN_CANDLES,
                "available_candles": len(df),
            }

        close = df["close"]
        e20 = float(ema(close, 20).iloc[-1])
        e50 = float(ema(close, 50).iloc[-1])
        e200 = float(ema(close, 200).iloc[-1])
        m = macd(close).iloc[-1]
        macd_val = float(m["macd"])
        macd_sig = float(m["signal"])
        price = float(close.iloc[-1])

        bull = (
            int(e20 > e50)
            + int(e50 > e200)
            + int(price > e20)
            + int(macd_val > macd_sig)
        )
        bear = (
            int(e20 < e50)
            + int(e50 < e200)
            + int(price < e20)
            + int(macd_val < macd_sig)
        )

        if bull >= 3 and bull > bear:
            trend, agreeing = "bullish", bull
        elif bear >= 3 and bear > bull:
            trend, agreeing = "bearish", bear
        else:
            trend, agreeing = "sideways", max(bull, bear)

        strength = {4: "strong", 3: "moderate"}.get(agreeing, "weak")
        return {
            "status": "success",
            "trend": trend,
            "strength": strength,
            "scores": {"bullish": bull, "bearish": bear},
            "indicators": {
                "ema_20": e20,
                "ema_50": e50,
                "ema_200": e200,
                "macd": macd_val,
                "macd_signal": macd_sig,
                "close": price,
            },
        }
