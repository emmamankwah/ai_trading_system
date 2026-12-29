"""Single-threaded executor serializing synchronous MetaTrader5 C-extension calls."""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar

T = TypeVar("T")


class SingleThreadMT5Bridge:
    """Executes all MT5 client calls on a single dedicated worker thread."""

    def __init__(self) -> None:
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="mt5-bridge")

    def run(self, fn: Callable[[], T], *, timeout: float = 5.0) -> T:
        future = self._executor.submit(fn)
        return future.result(timeout=timeout)

    def close(self) -> None:
        self._executor.shutdown(wait=True)
