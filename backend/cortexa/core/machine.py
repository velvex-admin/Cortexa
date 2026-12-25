"""What this computer can carry (D-94). Nothing here changes a result: only how much is done at the same time and how much is kept."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

GB = 1024**3
FOR_ONE = 0.9  # GB of memory that one process of a search needs at most
SPARED = 3.0  # GB left for the browser and the rest


def processors() -> int:
    try:
        return len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        return os.cpu_count() or 2


@lru_cache
def memory() -> float:
    """GB in all."""
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) / 1024**2
    except OSError:
        pass
    return 4.0


def hands(cores: int | None = None, gb: float | None = None) -> int:
    """How many parts of one search or test are worked on at the same time. One processor stays free."""
    cores, gb = cores or processors(), gb or memory()
    return max(1, min(cores - 1, int((gb - SPARED) / FOR_ONE)))


def tasks(cores: int | None = None, gb: float | None = None) -> int:
    """How many flights, tests and searches may run side by side."""
    cores, gb = cores or processors(), gb or memory()
    return max(1, min(cores // 4, int(gb // 7), 8))


def room(free: int) -> int:
    """Bytes for close-up pictures while the owner has not chosen: 2 GB on a small disk, up to 200 GB on a large one."""
    return 2 * GB if free < 60 * GB else int(min(free / 5, 200 * GB))


def at_hand() -> int:
    """Bytes of raw map rows held in memory."""
    return int(min(max(memory() * GB / 64, 64e6), 1e9))
