"""One stream of news from the back end to the interface."""

from __future__ import annotations

import asyncio
from typing import Any


class Bus:
    def __init__(self) -> None:
        self._listeners: set[asyncio.Queue[dict[str, Any]]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def attach(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def publish(self, kind: str, **data: Any) -> None:
        """Safe to call from any thread."""
        message = {"kind": kind, **data}
        if self._loop is None or self._loop.is_closed():
            return
        self._loop.call_soon_threadsafe(self._deliver, message)

    def _deliver(self, message: dict[str, Any]) -> None:
        for q in list(self._listeners):
            if q.full():  # a page that stopped reading must not hold memory
                self._listeners.discard(q)
                continue
            q.put_nowait(message)

    def listen(self) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=500)
        self._listeners.add(q)
        return q

    @property
    def audience(self) -> int:
        """How many windows are open."""
        return len(self._listeners)

    def leave(self, q: asyncio.Queue[dict[str, Any]]) -> None:
        self._listeners.discard(q)
