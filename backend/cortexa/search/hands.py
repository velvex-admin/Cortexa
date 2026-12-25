"""Several searches at the same time, each in a process of its own. The answers do not depend on how many there are (D-91)."""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import get_context
from typing import Any

HANDS = max(1, min(3, (os.cpu_count() or 2) - 1))  # one processor stays free for the rest of the computer
_WORK: list[Any] = []


def _one(i: int) -> Any:
    tasks, work, share = _WORK
    return work(tasks[i], lambda f: share.__setitem__(i, f))


def together[T, R](tasks: Sequence[T], work: Callable[[T, Callable[[float], None]], R], tell: Callable[[float], None], hands: int = HANDS) -> list[R]:
    """`work(task, tell)` for every task, in the order of the tasks. The processes are copies of this one, so that the days at the place are
    not calculated again; what they give back must be plain values."""
    if min(hands, len(tasks)) <= 1:
        return [work(t, lambda f, i=i: tell((i + f) / len(tasks))) for i, t in enumerate(tasks)]
    way = get_context("fork")
    share = way.Array("d", len(tasks))
    _WORK[:] = [tasks, work, share]
    try:
        with ProcessPoolExecutor(min(hands, len(tasks)), mp_context=way) as pool:
            asked = [pool.submit(_one, i) for i in range(len(tasks))]
            open_ = set(asked)
            while open_:
                done, open_ = wait(open_, timeout=0.5, return_when=FIRST_COMPLETED)
                for d in done:
                    d.result()  # an error in one of them ends the search
                    share[asked.index(d)] = 1.0
                tell(sum(share[:]) / len(tasks))
            return [a.result() for a in asked]
    finally:
        _WORK.clear()
