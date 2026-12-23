"""The same thing asked for several times at once is fetched once; the others wait for it, but not for ever."""

from __future__ import annotations

import threading
from collections.abc import Hashable, Iterator
from contextlib import contextmanager

from cortexa.core.errors import Unavailable


class Alone:
    def __init__(self, patience: float = 20.0) -> None:
        self.patience = patience
        self._guard = threading.Lock()
        self._held: dict[Hashable, list] = {}  # key: [lock, how many hold or await it]

    @contextmanager
    def __call__(self, key: Hashable) -> Iterator[None]:
        with self._guard:
            entry = self._held.setdefault(key, [threading.Lock(), 0])
            entry[1] += 1
        got = entry[0].acquire(timeout=self.patience)
        try:
            if not got:
                raise Unavailable("That map is taking too long just now.")
            yield
        finally:
            if got:
                entry[0].release()
            with self._guard:
                entry[1] -= 1
                if entry[1] == 0:
                    self._held.pop(key, None)
