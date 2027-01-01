"""In-memory MarketDataStore backed by `config/pairs.yaml` (zero fabricated prices)."""

from __future__ import annotations

from collections import defaultdict, deque
from decimal import Decimal
from pathlib import Path
from statistics import median

import yaml  # type: ignore[import-untyped]

from app.domain.enums import Timeframe
from app.domain.market import CandleEvent, InstrumentDTO, TickEvent


def load_instruments_from_yaml(path: Path = Path("config/pairs.yaml")) -> list[InstrumentDTO]:
    """Load canonical Phase 1 Forex pairs from YAML configuration."""
    if not path.exists():
        return []
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    pairs = raw.get("pairs", [])
    result: list[InstrumentDTO] = []
    for item in pairs:
        result.append(
            InstrumentDTO(
                symbol=str(item["symbol"]),
                display_symbol=str(item["display_symbol"]),
                broker_symbol=str(item["broker_symbol"]),
                base_ccy=str(item["base_ccy"]),
                quote_ccy=str(item["quote_ccy"]),
                pip_size=Decimal(str(item["pip_size"])),
                price_digits=int(item["price_digits"]),
                contract_size=Decimal(str(item["contract_size"])),
                min_lot=Decimal(str(item["min_lot"])),
                max_lot=Decimal(str(item["max_lot"])),
                lot_step=Decimal(str(item["lot_step"])),
                max_spread_pips=Decimal(str(item["max_spread_pips"])),
                is_active=bool(item.get("is_active", True)),
            )
        )
    return result


class MarketDataStore:
    """Stores latest validated ticks and closed candles per `(symbol, timeframe)`."""

    def __init__(
        self, pairs_path: Path = Path("config/pairs.yaml"), max_candles: int = 1000
    ) -> None:
        self._instruments = {inst.symbol: inst for inst in load_instruments_from_yaml(pairs_path)}
        self._ticks: dict[str, TickEvent] = {}
        self._spread_history: dict[str, deque[Decimal]] = defaultdict(lambda: deque(maxlen=500))
        self._candles: dict[tuple[str, Timeframe], deque[CandleEvent]] = defaultdict(
            lambda: deque(maxlen=max_candles)
        )

    def list_instruments(self) -> list[InstrumentDTO]:
        return list(self._instruments.values())

    def get_instrument(self, symbol: str) -> InstrumentDTO | None:
        return self._instruments.get(symbol)

    def record_tick(self, tick: TickEvent) -> None:
        self._ticks[tick.symbol] = tick
        self._spread_history[tick.symbol].append(tick.spread_pips)

    def median_spread_pips(self, symbol: str) -> Decimal | None:
        samples = self._spread_history.get(symbol)
        if not samples:
            return None
        sorted_vals = sorted(samples)
        return median(sorted_vals)

    def list_prices(self) -> list[TickEvent]:
        return list(self._ticks.values())

    def record_candle(self, candle: CandleEvent) -> None:
        if not candle.is_complete:
            raise ValueError("Only completed candles may be persisted in MarketDataStore")
        self._candles[(candle.symbol, candle.timeframe)].append(candle)

    def get_candles(
        self, symbol: str, timeframe: Timeframe, limit: int = 300
    ) -> list[CandleEvent]:
        bars = list(self._candles.get((symbol, timeframe), ()))
        return bars[-limit:]
