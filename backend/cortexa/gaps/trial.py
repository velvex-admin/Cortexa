"""How far the answer can be trusted, measured on rockets whose parts are known.

A figure that is published is taken away, as if nobody knew it. Then the true figure is put back, and after it false ones: half as large,
a third too small, 40 percent too large, twice as large. The published facts about the whole rocket have to say which is which.
Whoever completes a rocket with open parts can read here how often that works.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.gaps import facts as F
from cortexa.gaps import ranges as G
from cortexa.gaps.pads import pads
from cortexa.gaps.quick import most
from cortexa.gaps.stages import NAMES, Rocket, Slot, every
from cortexa.gaps.usual import GOOD
from cortexa.industry.register import register

FALSE = ((0.5, "half as large"), (0.7, "a third too small"), (1.4, "40 % too large"), (2.0, "twice as large"))
KEYS = ("dry_mass_kg", "propellant_kg", "isp_vac_s")
LEFT_OUT = {"starship-v3": "its published payload includes the propellant for coming back", "soyuz-5": "its published figures contradict each other, so that every figure would be called false"}


@dataclass(frozen=True, slots=True)
class Hidden:
    """One figure that was taken away."""

    rocket: str
    stage: str
    key: str
    truth: float
    low: float | None
    high: float | None
    accepted: bool  # the true figure is not called false
    noticed: tuple[bool, ...]  # for each of FALSE: a published fact contradicts it

    @property
    def inside(self) -> bool:
        return self.low is not None and self.high is not None and self.low * 0.995 <= self.truth <= self.high * 1.005


def contradicted(rocket: Rocket, id: str, values: list[float], lat: float) -> list[bool]:
    """By the published facts about the whole rocket and by burn times and sizes, not by what is usual."""
    x = G.columns(rocket, {}, {id: np.array(values)}, lat, len(values)) if not id.endswith("dry_mass_kg") else G.fixed(rocket, id, np.array(values), lat)
    loads = {k: most(x, k) for k in F.orbits(rocket, lat)}
    return [any(f.state == "contradicts" for f in F.judge(rocket, x, {o: float(kg[k]) for o, kg in loads.items()}, {id: v}, exact=False, k=k) if not f.id.endswith(".built")) for k, v in enumerate(values)]


@lru_cache(maxsize=1)
def run() -> tuple[Hidden, ...]:
    out = []
    for r in every():
        if r.open or r.id in LEFT_OUT or r.entry.get("air_launched") or not F.orbits(r, G.latitude(r, pads())):
            continue
        lat = G.latitude(r, pads())
        for i, s in enumerate(r.stages):
            for key in KEYS:
                truth = s.value(key)
                if truth is None or s.basis(key) not in GOOD or (key == "propellant_kg" and truth < 1000):
                    continue
                id = f"{i}.{key}"
                bare = _without(r, i, key)
                a = G.explore(bare, {}, lat, free=(id,), many=1024)
                rng = a.ranges[0]
                bad = [k for k, _ in FALSE] if key != "isp_vac_s" else [0.8, 0.9, 1.1, 1.2]  # an engine 40 % better does not exist
                wrong = contradicted(bare, id, [truth, *(truth * k for k in bad)], lat)
                out.append(Hidden(r.id, s.name, key, truth, rng.low, rng.high, not wrong[0], tuple(wrong[1:])))
    return tuple(out)


def _without(r: Rocket, i: int, key: str) -> Rocket:
    """The rocket as if one figure had never been published."""
    s = r.stages[i]
    stages = list(r.stages)
    stages[i] = replace(s, figures={**s.figures, key: {"basis": "not_published"}})
    return Rocket(r.entry, tuple(stages), (*(x for x in r.slots if x.id != f"{i}.{key}"), Slot(f"{i}.{key}", i, key, "open")))


def told() -> dict[str, Any]:
    """The result in figures that a screen can show."""
    rows = []
    every_ = run()
    for key in KEYS:
        own = [h for h in every_ if h.key == key]
        words = [w for _, w in FALSE] if key != "isp_vac_s" else ["20 % too low", "10 % too low", "10 % too high", "20 % too high"]
        rows.append({"key": key, "name": NAMES[key], "count": len(own), "accepted": sum(h.accepted for h in own), "inside": sum(h.inside for h in own),
                     "noticed": [{"name": w, "count": sum(h.noticed[k] for h in own)} for k, w in enumerate(words)]})
    return {"rows": rows, "count": len(every_), "rockets": len({h.rocket for h in every_}), "accepted": sum(h.accepted for h in every_), "inside": sum(h.inside for h in every_), "left_out": [f"{register().get(id)['name']}: {why}" for id, why in LEFT_OUT.items()]}


def cases() -> list[dict[str, Any]]:
    t = told()
    share = 100 * t["accepted"] / t["count"]
    return [Case("gaps-true", "Rockets with open parts", f"True figures that the test lets pass: {t['count']} figures of {t['rockets']} rockets, taken away and put back", 100.0, share, "%", 5.0, "Cortexa's register of rockets whose stages are published",
                 "The other side counts as much: many false figures pass as well. How many stands beside every rocket with open parts.").as_dict()]
