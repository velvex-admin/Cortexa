"""One method for everything with open parts: many variants, the published facts as judges, and what is left as the range of each gap.

A kind of thing (lander, ship, suit) says how its variants are made and what the facts say to them. The rest is the same for all, and the
same as for rockets (`ranges.py`): a Sobol sequence that is always the same one, so nothing is left to chance (D-81).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.stats import qmc

from cortexa.gaps.ranges import FEW, SEVERAL, Answer, Prior, Range, neat
from cortexa.gaps.stages import Slot

MANY = 4096
Columns = dict[str, np.ndarray]


@dataclass(slots=True)
class Judged:
    """What the published facts say to a set of variants."""

    tests: dict[str, np.ndarray]  # fact -> which variants it does not exclude
    sure: np.ndarray  # which variants no fact calls doubtful
    plain: np.ndarray  # which are built as most real ones are


def spread(dims: int, many: int) -> np.ndarray:
    """Points spread evenly over a box of so many sides."""
    return np.asarray((qmc.Sobol(max(dims, 1), scramble=False).random(many) + 0.5 / many) % 1.0)


def priors(slots: list[Slot], columns: Columns, why: Callable[[Slot], str]) -> dict[str, Prior]:
    """The ends of what was ever built, from the variants before any fact has spoken."""
    out = {}
    for s in slots:
        c = columns[s.id]
        c = c[np.isfinite(c) & (c > 0)]
        low, high = (float(q) for q in np.quantile(c, (0.002, 0.998))) if len(c) else (1.0, 1.0)
        out[s.id] = Prior(s, low, max(high, low * 1.0001), why(s))
    return out


def answer(slots: list[Slot], columns: Columns, judged: Judged, before: dict[str, Prior], without: tuple[str, ...] = ()) -> Answer:
    """The ranges that are left, a version from their middle, or what stands in the way."""
    tests = {k: v for k, v in judged.tests.items() if k not in without}
    many = len(judged.sure)
    good = np.logical_and.reduce(list(tests.values())) if tests else np.ones(many, bool)
    firm = good & judged.sure
    n, picked = int(good.sum()), np.flatnonzero(good)
    out = []
    for s in slots:
        r = Range(s, before[s.id])
        if n >= FEW:
            c = columns[s.id][picked]
            r.low, r.middle, r.high = (float(q) for q in np.quantile(c, (0.01, 0.5, 0.99)))
            if firm.sum() >= FEW:
                r.from_, r.to = (float(q) for q in np.quantile(columns[s.id][firm], (0.05, 0.95)))
        out.append(r)
    a = Answer(out, n, many, ignored=list(without))
    if n >= FEW:
        spots = np.array([np.log(columns[r.slot.id][picked] / float(r.middle or 1)) / math.log((r.high or 1) / (r.low or 1) + 1e-9) for r in out])
        far = (spots**2).sum(0) + np.where(judged.plain[picked], 0.0, 2e3) + np.where(firm[picked], 0.0, 1e3)
        best = picked[int(np.argmin(far))]
        a.version = {s.id: neat(float(columns[s.id][best])) for s in slots}
    else:
        a.blocked = blocked(tests)
    return a


def blocked(tests: dict[str, np.ndarray]) -> str:
    """Which fact excludes most of those variants that all the others would allow."""
    alone = {k: int(np.logical_and.reduce([v for j, v in tests.items() if j != k]).sum()) if len(tests) > 1 else len(tests[k]) for k in tests}
    ranked = sorted(alone, key=lambda k: -alone[k])
    if not ranked or alone[ranked[0]] < FEW:
        return SEVERAL
    return " and ".join([k for k in ranked if alone[k] >= FEW][:2])


def consistent(explore: Callable[..., Answer], thing: Any, order: list[str]) -> tuple[str, ...]:
    """Published facts of this thing that contradict its other published facts, before the owner has entered anything."""
    without: tuple[str, ...] = ()
    for _ in range(3):
        a = explore(thing, {}, without=without, many=2048)
        if not a.blocked:
            break
        worst = next((n for n in order if n not in without), "") if a.blocked == SEVERAL else a.blocked.split(" and ")[0]
        if not worst or worst in without:
            break
        without = (*without, worst)
    return without
