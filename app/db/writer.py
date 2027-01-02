"""Single-writer background asyncio thread for non-blocking PostgreSQL persistence."""

from __future__ import annotations

import asyncio
import queue
import threading
from collections.abc import Callable, Coroutine
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import get_logger
from app.db.base import create_engine_and_session

logger = get_logger(__name__)

_WorkItem = tuple[
    Callable[[async_sessionmaker[AsyncSession]], Coroutine[Any, Any, Any]],
    threading.Event | None,
    list[BaseException],
]


class AsyncDbWriter:
    """Serializes async SQLAlchemy writes onto a dedicated FIFO event-loop thread.

    This guarantees strict ordering (preserving audit hash-chain continuity) and
    avoids event-loop conflicts between FastAPI, sync CLI runners, and asyncpg.
    """

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url
        self._queue: queue.SimpleQueue[_WorkItem | None] = queue.SimpleQueue()
        self._ready = threading.Event()
        self._closed = False
        self._thread = threading.Thread(
            target=self._run_thread, name="ai-forex-pg-writer", daemon=True
        )
        self._thread.start()
        self._ready.wait(timeout=5.0)

    def _run_thread(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        engine, session_maker = create_engine_and_session(self._database_url)
        self._ready.set()
        try:
            loop.run_until_complete(self._drain_loop(session_maker))
        finally:
            loop.run_until_complete(engine.dispose())
            loop.close()

    async def _drain_loop(self, session_maker: async_sessionmaker[AsyncSession]) -> None:
        while True:
            item = await asyncio.to_thread(self._queue.get)
            if item is None:
                break
            coro_fn, done_evt, errors = item
            try:
                await coro_fn(session_maker)
            except BaseException as exc:  # noqa: BLE001 - surface via log and optional waiter
                logger.exception("PostgreSQL async write failed: %s", exc)
                errors.append(exc)
            finally:
                if done_evt is not None:
                    done_evt.set()

    def enqueue(
        self,
        coro_fn: Callable[[async_sessionmaker[AsyncSession]], Coroutine[Any, Any, Any]],
    ) -> None:
        """Queue a coroutine factory for FIFO execution without blocking the caller."""
        if self._closed:
            return
        self._queue.put((coro_fn, None, []))

    def execute_sync(
        self,
        coro_fn: Callable[[async_sessionmaker[AsyncSession]], Coroutine[Any, Any, Any]],
        *,
        timeout: float = 10.0,
    ) -> None:
        """Queue a coroutine factory and block until it completes (used for preload/flush)."""
        if self._closed:
            return
        done = threading.Event()
        errors: list[BaseException] = []
        self._queue.put((coro_fn, done, errors))
        if not done.wait(timeout=timeout):
            raise TimeoutError("Timed out waiting for PostgreSQL write")
        if errors:
            raise errors[0]

    def flush(self, *, timeout: float = 10.0) -> None:
        """Wait until all previously enqueued writes have finished."""
        if self._closed:
            return

        async def _noop(_sm: async_sessionmaker[AsyncSession]) -> None:
            return None

        self.execute_sync(_noop, timeout=timeout)

    def close(self, *, timeout: float = 10.0) -> None:
        """Flush pending writes and stop the background writer thread."""
        if self._closed:
            return
        self._closed = True
        self._queue.put(None)
        self._thread.join(timeout=timeout)
