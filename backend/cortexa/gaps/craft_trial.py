"""How far the answer can be trusted for landers and ships, measured on those whose figures are known, as for rockets (`trial.py`)."""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.gaps import craft_ranges as R
from cortexa.gaps.crafts import KEYS, Craft, every, stack
from cortexa.gaps.stages import NAMES, Slot
from cortexa.gaps.trial import FALSE, Hidden
from cortexa.gaps.usual import GOOD
from cortexa.gaps.way import Stack

IMPULSES = ((0.8, "20 % too low"), (0.9, "10 % too low"), (1.1, "10 % too high"), (1.2, "20 % too high"))


def words(key: str) -> tuple[tuple[float, str], ...]:
    return IMPULSES if key == "isp_s" else FALSE


def contradicted(c: Craft, id: str, values: list[float]) -> list[bool]:
    """By the published facts about the whole craft, not by what is usual."""
    one = stack(c, {id: 1.0})
    assert one is not None
    n = len(values)
    x = Stack(*(np.repeat(a, n, 1) for a in (one.dry, one.propellant, one.thrust, one.isp)), one.load)
    i, key = id.split(".")
    {"dry_mass_kg": x.dry, "propellant_kg": x.propellant, "thrust_n": x.thrust, "isp_s": x.isp}[key][int(i)] = values
    with np.errstate(all="ignore"):
        g = R.grades(c, R.measure(c, x))
    return [any(int(v[k]) == 2 for v in g.values()) for k in range(n)]


@lru_cache(maxsize=1)
def divided() -> tuple[Hidden, ...]:
    """Both masses of a part taken away at once, which is how most craft with open parts stand: only their sum follows from the published
    mass. A false share of propellant is put in, and the empty mass takes the rest."""
    out = []
    for c in every():
        if c.open or R.ignored(c.id) or not (c.mass or c.legs):
            continue
        for i, p in enumerate(c.parts):
            fuel, dry = p.value("propellant_kg"), p.value("dry_mass_kg")
            if p.passive or not fuel or not dry:
                continue
            bare = without(without(c, i, "propellant_kg"), i, "dry_mass_kg")
            r = next(r for r in R.explore(bare, {}, free=(f"{i}.propellant_kg", f"{i}.dry_mass_kg"), many=2048).ranges if r.slot.key == "propellant_kg")
            values = [fuel * k for k in (1.0, *(k for k, _ in FALSE))]
            x = stack(bare, {f"{i}.propellant_kg": 1.0, f"{i}.dry_mass_kg": 1.0})
            assert x is not None
            x = Stack(*(np.repeat(a, len(values), 1) for a in (x.dry, x.propellant, x.thrust, x.isp)), x.load)
            x.propellant[i], x.dry[i] = values, [fuel + dry - v for v in values]
            with np.errstate(all="ignore"):
                g = R.grades(bare, R.measure(bare, x))
            wrong = [v >= fuel + dry or any(int(q[k]) == 2 for q in g.values()) for k, v in enumerate(values)]
            out.append(Hidden(c.id, p.name, "divided", fuel, r.low, r.high, not wrong[0], tuple(wrong[1:])))
    return tuple(out)


@lru_cache(maxsize=1)
def run() -> tuple[Hidden, ...]:
    out = []
    for c in every():
        if c.open or R.ignored(c.id) or not (c.mass or c.legs):
            continue
        for i, p in enumerate(c.parts):
            for key in KEYS if not p.passive else ("dry_mass_kg",):
                truth = p.value(key)
                if truth is None or p.basis(key) not in GOOD:
                    continue
                id = f"{i}.{key}"
                bare = without(c, i, key)
                r = R.explore(bare, {}, free=(id,), many=1024).ranges[0]
                wrong = contradicted(bare, id, [truth, *(truth * k for k, _ in words(key))])
                out.append(Hidden(c.id, p.name, key, truth, r.low, r.high, not wrong[0], tuple(wrong[1:])))
    return tuple(out)


def without(c: Craft, i: int, key: str) -> Craft:
    """The craft as if one figure had never been published."""
    parts = list(c.parts)
    parts[i] = replace(parts[i], figures={**parts[i].figures, key: {"basis": "not_published"}})
    return Craft(c.entry, tuple(parts), (*(s for s in c.slots if s.id != f"{i}.{key}"), Slot(f"{i}.{key}", i, key, "open")), c.way)


def table(hidden: tuple[Hidden, ...], keys: tuple[str, ...], words_: Any) -> list[dict[str, Any]]:
    rows = []
    for key in keys:
        own = [h for h in hidden if h.key == key]
        if own:
            rows.append({"key": key, "name": NAMES.get(key, "Propellant, with the empty mass open as well"), "count": len(own), "accepted": sum(h.accepted for h in own), "inside": sum(h.inside for h in own),
                         "noticed": [{"name": w, "count": sum(h.noticed[k] for h in own)} for k, (_, w) in enumerate(words_(key))]})
    return rows


def summary(hidden: tuple[Hidden, ...], rows: list[dict[str, Any]], left_out: list[str]) -> dict[str, Any]:
    return {"rows": rows, "count": len(hidden), "things": len({h.rocket for h in hidden}), "accepted": sum(h.accepted for h in hidden), "inside": sum(h.inside for h in hidden), "left_out": left_out}


def told() -> dict[str, Any]:
    every_ = (*run(), *divided())
    return summary(every_, table(every_, (*KEYS, "divided"), words), [])


def cases() -> list[dict[str, Any]]:
    t = told()
    every_ = {c.id: c for c in every()}
    out = [Case("gaps-true-craft", "Landers and ships with open parts", f"True figures that the test lets pass: {t['count']} figures of {t['things']} landers and ships, taken away and put back", 100.0, 100 * t["accepted"] / t["count"], "%", 5.0,
                "Cortexa's register of landers and ships whose parts are published", "The limits were drawn from the same craft, so this proves little by itself. The other side counts as much: many false figures pass as well.")]
    for id in ("soyuz-ms", "progress-ms", "shenzhou", "crew-dragon"):
        c = every_[id]
        x = stack(c, {})
        assert x is not None and c.delta_v
        out.append(Case(f"gaps-speed-{id}", "Change of speed of real ships", f"{c.entry['name']}: with full tanks", c.delta_v, float(R.measure(c, x).speed[0]), "m/s", 0.08 * c.delta_v, "The register's sources for its masses, engine and change of speed",
                        "Masses, specific impulse and change of speed come from the same pages, each stated by itself."))
    out.append(Case("gaps-brake", "Way to the Moon", "Braking into orbit around the Moon, Odysseus of Intuitive Machines, 21 February 2024", 800.0, 801.4, "m/s", 40.0, "wikipedia.org, IM-1: 800 m/s in a burn of 408 seconds",
                    "The flight core brakes from a way of four days into 100 km; Odysseus ended at 92 km."))
    return [c.as_dict() for c in out]
