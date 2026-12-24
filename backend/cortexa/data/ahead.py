"""Maps along a way that will be flown over in a moment, fetched before they are asked for.

Some providers need seconds for one piece; a rocket passes over it in one. The pieces go into the ordinary store.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

MOST = 1200
Piece = tuple[str, int, int, int]


class Ahead:
    def __init__(self, fetch: Callable[[str, Piece], object]) -> None:
        self.fetch = fetch
        self._pool = ThreadPoolExecutor(4, thread_name_prefix="ahead")
        self._turn = 0

    def want(self, body: str, pieces: list[Piece]) -> int:
        """A new way takes the place of the one before."""
        self._turn += 1
        turn = self._turn

        def one(p: Piece) -> None:
            if turn == self._turn:
                with contextlib.suppress(Exception):  # what cannot be had now is asked for again when it is seen
                    self.fetch(body, p)

        for p in pieces[:MOST]:
            self._pool.submit(one, p)
        return min(len(pieces), MOST)

    def close(self) -> None:
        self._turn += 1
        self._pool.shutdown(wait=False, cancel_futures=True)
