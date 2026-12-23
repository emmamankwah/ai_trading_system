import pandas as pd

from .indicators import ema, macd
from .validation import validate_ohlc

MIN_CANDLES = 200


class TrendAnalyzer:
    """Scores four bullish/bearish conditions (EMA20/50/200, price, MACD)."""

    def analyze(self, data: pd.DataFrame) -> dict:
        df = validate_ohlc(data, ("close",))
        if len(df) < MIN_CANDLES:
            return {"status": "insufficient_data", "required_candles": MIN_CANDLES,
                    "available_candles": len(df)}
        close = df["close"]
        e20, e50, e200 = ema(close, 20).iloc[-1], ema(close, 50).iloc[-1], ema(close, 200).iloc[-1]
        m = macd(close).iloc[-1]
        price = close.iloc[-1]

        bull = int(e20 > e50) + int(e50 > e200) + int(price > e20) + int(m["macd"] > m["signal"])
        bear = 4 - bull  # every non-bullish condition scores bearish

        if bull >= 3:
            trend, agreeing = "bullish", bull
        elif bear >= 3:
            trend, agreeing = "bearish", bear
        else:
            trend, agreeing = "sideways", 2
        strength = {4: "strong", 3: "moderate"}.get(agreeing, "weak")
        return {"status": "success", "trend": trend, "strength": strength,
                "scores": {"bullish": bull, "bearish": bear},
                "indicators": {"ema_20": float(e20), "ema_50": float(e50), "ema_200": float(e200),
                               "macd": float(m["macd"]), "macd_signal": float(m["signal"]),
                               "close": float(price)}}

