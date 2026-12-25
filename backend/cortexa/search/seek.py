"""Finds the best point of a box under conditions: differential evolution (Storn and Price 1997) with the rule of Deb (2000).

Of two designs that hold, the better one wins. Of two that fail, the one that fails by less. One that holds always beats one that
fails. The series of numbers behind it is fixed: the same question always takes the same way to the same answer (D-81).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from scipy.stats import qmc

SERIES = 20261231


@dataclass(frozen=True, slots=True)
class Axis:
    """One size that may change. `steps`: whole numbers only. `log`: equal steps multiply instead of adding."""
    id: str
    low: float
    high: float
    steps: bool = False
    log: bool = False

    def at(self, u: float) -> float:
        """The value at a share of the range, rounded to three digits: nobody builds to the tenth."""
        u = min(max(u, 0.0), 1.0)
        x = self.low * (self.high / self.low) ** u if self.log else self.low + u * (self.high - self.low)
        if self.steps:
            return float(round(x))
        x = float(f"{x:.3g}") if x else 0.0
        return min(max(x, self.low), self.high)

    def share(self, x: float) -> float:
        if self.high <= self.low:
            return 0.0
        x = min(max(x, self.low), self.high)
        return float(np.log(x / self.low) / np.log(self.high / self.low)) if self.log else (x - self.low) / (self.high - self.low)


def axis(id: str, low: float, high: float, steps: bool = False) -> Axis:
    return Axis(id, low, high, steps, not steps and low > 0 and high / low >= 10)


def beats(a: tuple[float, float], b: tuple[float, float]) -> bool:
    """(by how much it fails, goal): whether a is at least as good as b."""
    return a[1] <= b[1] if a[0] <= 0 and b[0] <= 0 else a[0] <= b[0]


def seek(axes: list[Axis], cheap: Callable[[dict[str, float]], float], fails: Callable[[dict[str, float], float], tuple[float, float]], start: list[dict[str, float]],
         turns: int = 60, tell: Callable[[float], None] = lambda _: None, near: float = 1.0, patience: int = 12, series: int = SERIES, crowd: int = 7) -> tuple[dict[str, float], tuple[float, float], int]:
    """The best design found, how it stands, and how many were calculated.

    `cheap`: a goal that is known without a calculation, or infinity below zero if there is none. `fails`: the full calculation, as (by how
    much it fails, goal); it may stop as soon as the first figure passes the limit it is given. `start`: designs to begin with. `near`: how
    far around the first one the others begin, as a share of the ranges. `patience`: it ends after so many turns without gain. `crowd`: so
    many designs for each size that may change."""
    n = len(axes)
    seen: dict[tuple[float, ...], tuple[float, float, float]] = {}  # and the limit at which the calculation could have stopped

    def design(u: np.ndarray) -> dict[str, float]:
        return {a.id: a.at(float(x)) for a, x in zip(axes, u, strict=True)}

    def judge(u: np.ndarray, limit: float = np.inf) -> tuple[float, float]:
        d = design(u)
        k = tuple(d.values())
        if k not in seen or seen[k][2] < seen[k][0] <= limit:
            seen[k] = (*fails(d, limit), limit)
        return seen[k][:2]

    if not n:
        return {}, fails({}, np.inf), 1
    size = max(16, crowd * n)
    rng = np.random.default_rng(series)
    many = qmc.Sobol(n, scramble=True, rng=series).random_base2(int(np.ceil(np.log2(size))))[:size]
    first = [np.array([a.share(s.get(a.id, a.low)) for a in axes]) for s in start]
    if near < 1 and first:
        many = np.clip(first[0] + (many - 0.5) * 2 * near, 0, 1)
    for i, s in enumerate(first):
        many[i] = s
    stand = [judge(u) for u in many]
    still = 0
    for turn in range(turns):
        best = min(range(size), key=lambda i: (max(stand[i][0], 0.0), stand[i][1] if stand[i][0] <= 0 else 0.0))
        before = stand[best]
        for i in range(size):
            a, b, c = rng.choice(size, 3, replace=False)
            much, cross = 0.4 + 0.5 * rng.random(), 0.9
            # half of them lean towards the best one, which is quick; the other half do not, so that a wrong corner can be left again
            v = (many[i] + much * (many[best] - many[i]) if rng.random() < 0.5 else many[c]) + much * (many[a] - many[b])
            keep = rng.random(n) > cross
            keep[rng.integers(n)] = False
            u = np.where(keep, many[i], v)
            u = np.where(u < 0, many[i] * rng.random(n), np.where(u > 1, 1 - (1 - many[i]) * rng.random(n), u))
            if stand[i][0] <= 0 and cheap(design(u)) > stand[i][1]:
                continue  # it would lose even if it held
            new = judge(u, max(stand[i][0], 0.0))
            if beats(new, stand[i]):
                many[i], stand[i] = u, new
        tell((turn + 1) / turns)
        now = min(stand, key=lambda s: (max(s[0], 0.0), s[1] if s[0] <= 0 else 0.0))
        still = still + 1 if abs(now[1] - before[1]) <= 5e-4 * abs(before[1]) and abs(now[0] - before[0]) < 1e-4 else 0
        if still >= patience or (now[0] <= 0 and np.ptp(many, axis=0).max() < 2e-3):
            break
    best = min(range(size), key=lambda i: (max(stand[i][0], 0.0), stand[i][1] if stand[i][0] <= 0 else 0.0))
    u, s = _trim(axes, many[best].copy(), stand[best], cheap, design, judge)
    return design(u), s, len(seen)


def thorough(axes: list[Axis], cheap: Callable[[dict[str, float]], float], fails: Callable[[dict[str, float], float], tuple[float, float]], start: list[dict[str, float]],
             turns: int = 60, tell: Callable[[float], None] = lambda _: None) -> tuple[dict[str, float], tuple[float, float], int]:
    """Three independent searches over the whole range, and a last one around the best answer of the three: one alone may end in a wrong corner."""
    found = [seek(axes, cheap, fails, start, turns, lambda f, i=i: tell((i + f) / 4), series=SERIES + i) for i in range(3)]
    best = min(found, key=lambda r: (max(r[1][0], 0.0), r[1][1] if r[1][0] <= 0 else 0.0))
    last = seek(axes, cheap, fails, [best[0]], turns, lambda f: tell((3 + f) / 4), 0.25)
    return (last if beats(last[1], best[1]) else best)[:2] + (sum(r[2] for r in (*found, last)),)


def _trim(axes: list[Axis], u: np.ndarray, s: tuple[float, float], cheap: Callable[[dict[str, float]], float], design: Callable[[np.ndarray], dict[str, float]],
          judge: Callable[..., tuple[float, float]]) -> tuple[np.ndarray, tuple[float, float]]:
    """Takes away what is not needed: each size alone is moved to where the goal is better, as far as the design still holds."""
    if s[0] > 0:
        return u, s
    for _ in range(2):
        moved = False
        for i in range(len(axes)):
            for end in (0.0, 1.0):
                far = u.copy()
                far[i] = end
                if not cheap(design(far)) < cheap(design(u)):
                    continue
                low, high = 0.0, 1.0  # share of the way to the end: low holds, high is to be tried
                for _ in range(9):
                    mid = high if high == 1.0 and low == 0.0 else (low + high) / 2
                    t = u.copy()
                    t[i] = u[i] + mid * (end - u[i])
                    new = judge(t, 0.0)
                    if new[0] <= 0 and new[1] <= s[1]:
                        low = mid
                        if mid == 1.0:
                            break
                    else:
                        high = mid if mid < 1.0 else 0.999
                if low > 0:
                    t = u.copy()
                    t[i] = u[i] + low * (end - u[i])
                    new = judge(t)
                    if new[0] <= 0 and new[1] < s[1]:
                        u, s, moved = t, new, True
        if not moved:
            break
    return u, s
