"""Real failures, entered as they were built, against what became of them; and drills of the inquiry (D-113)."""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.faults import inquiry, readings, rule
from cortexa.faults.catalogue import CAUSES, applies
from cortexa.flight import built
from cortexa.flight.ascent import Climb, Goal, Pad, Problem, refine, tell
from cortexa.flight.vehicle import G0, Stage, Vehicle

NUMBERS = "Apollo by the Numbers, NASA SP-2000-4029, summary of Apollo 13"
REVIEW = "NASA Independent Review Team: SpaceX CRS-7, public summary, 2018; Falcon 9 v1.1, encyclopedia"
PROTON = "Proton-M, encyclopedia: flight of 5 December 2010"


def _saturn() -> Vehicle:
    """The rocket of Apollo 15 as its evaluation report gives it, its second stage in one piece: the centre engine stops as planned after 82.6 % of the propellant."""
    from cortexa.flight.reference import _saturn as parts
    v = parts()
    a, b, five, four, last = v.stages
    whole = five.propellant + four.propellant
    second = Stage("S-II", four.dry, whole, five.thrust, five.isp, pause=6.6, throttle=1, engines=5, lost=(five.propellant / whole, 0.8))
    return replace(v, name="Saturn V", stages=(a, b, second, last))


def burns(c: Climb, i: int) -> tuple[float, float]:
    """Seconds after lift-off at which a stage lights and stops."""
    lit = next(e["t"] for e in c.table.events if e["kind"] == "lit" and e["stage"] == i)  # type: ignore[union-attr]
    out = next((e["t"] for e in c.table.events if e["kind"] == "burnt out" and e["stage"] == i), c.end)  # type: ignore[union-attr]
    return float(lit), float(min(out, c.end))


@lru_cache(maxsize=1)
def thirteen() -> tuple[Climb, Climb, float]:
    """The planned climb, and the one in which the centre engine stops 132 seconds early."""
    v = _saturn()
    p = Problem(v, Pad("earth", 28.608, -80.604, 5), Goal(185.7e3, 32.5), fairing_at=194.0, again=False)
    plan = tell(p, refine(p, p.begin())[0], 0)
    lit, _ = burns(plan, 2)
    s = v.stages[2]
    planned = s.lost[0] if s.lost else 1.0
    early = planned - 132.0 * s.flow / s.usable
    real = built.fly(plan, built.apply(v, {"stages": {"2": {"loses": [early, 0.8]}}}), None)
    return plan, real, lit


def apollo() -> list[Case]:
    plan, real, _ = thirteen()
    (_, a), (_, b) = burns(plan, 2), burns(real, 2)
    who = "Saturn V AS-508 (Apollo 13), centre engine of the second stage lost"
    return [
        Case("a13-second", who, "How much longer the other four engines burn", 34, b - a, "s", 3, NUMBERS, "The rocket of Apollo 15 stands in for that of Apollo 13; only the difference is compared."),
        Case("a13-orbit", who, "Reaches its orbit all the same", 1, float(real.ok), "", 0.1, NUMBERS, "1: yes."),
        Case("a13-total", who, "How much longer the third stage burns after it", 9, (real.end - plan.end) - (b - a), "s", 4, NUMBERS),
    ]


def _nine() -> Vehicle:
    """Falcon 9 v1.1, from its page: 505,846 kg, first stage 6,672 kN and 311 s for 180 s, second stage 340 s for 375 s."""
    one = 6672e3 / (311 * G0) * 180
    two = 801e3 / (340 * G0) * 375
    rest = 505846 - one - two
    return Vehicle("Falcon 9 v1.1 with Dragon", (Stage("First stage", 0.62 * rest, one, 6672e3, 311, 5885e3, role="core", throttle=0.7, engines=9), Stage("Second stage", 0.11 * rest, two, 801e3, 340)), 0.27 * rest, 3.66, 0.0)


def strut() -> list[Case]:
    """A strut inside the oxygen tank of the second stage breaks after 139 seconds: where was the rocket, and what was written before?"""
    p = Problem(_nine(), Pad("earth", 28.5619, -80.5772, 5), Goal(205e3, 51.6), again=False)
    plan = tell(p, refine(p, p.begin())[0], 0)
    end = built.break_off(plan, 139.1, "burst", "")
    r, v = end.series["r"][-1], end.series["v"][-1]
    spin = np.cross([0, 0, 7.2921159e-5], r)
    return [
        Case("crs7-height", "Falcon 9 CRS-7, tank burst after 139.1 s", "Height at that moment", 44.7, (float(np.linalg.norm(r)) - 6378137) / 1000, "km", 8, REVIEW, "The way up is Cortexa's own; how the empty mass was shared between the stages is not published."),
        Case("crs7-speed", "Falcon 9 CRS-7, tank burst after 139.1 s", "Speed over the ground", 1559, float(np.linalg.norm(v - spin)), "m/s", 160, REVIEW),
        Case("crs7-before", "Falcon 9 CRS-7, tank burst after 139.1 s", "Readings that left their plan before the last one", 0, _before("burst", 1), "", 0.5, REVIEW, "The review found nothing trending before the last 0.9 seconds."),
    ]


STAGES: list[dict[str, Any]] = [{"name": "First stage", "role": "core", "solid": False, "engines": 9, "propellant_kg": 411000}, {"name": "Second stage", "role": "stage", "solid": False, "engines": 1, "propellant_kg": 111000}]
SOLID: list[dict[str, Any]] = [{"name": "Boosters", "role": "booster", "solid": True, "engines": 1, "propellant_kg": 48000}, {"name": "First stage", "role": "core", "solid": False, "engines": 2, "propellant_kg": 454000}, {"name": "Second stage", "role": "stage", "solid": False, "engines": 2, "propellant_kg": 54000}]


def _written(cause: str, stage: int, stages: list[dict[str, Any]], full: bool, at: float, size: float) -> dict[str, Any]:
    """The readings of an exemplary flight: every stage burns 160 seconds, the last one 340; what ends the flight ends the record."""
    wrong = {"cause": cause, "stage": stage, "at": at, "size": size, "engines": stages[stage]["engines"]}
    lit, ends, t = [], [], 0.0
    for i, s in enumerate(stages):
        lit.append([i, t if s["role"] == "booster" or i == 0 or stages[i - 1]["role"] == "booster" else t + 5])
        ends.append([i, 95.0 if s["role"] == "booster" else lit[-1][1] + (340.0 if i == len(stages) - 1 else 160.0)])
        t = 0.0 if s["role"] == "booster" else ends[-1][1]
    e = rule.effect(wrong, stages)
    end = ends[-1][1]
    if stop := e.get("ends"):
        a, b = lit[stage][1], ends[stage][1]
        end = stop["at_s"] if "at_s" in stop else 70.0 if stop.get("max_q") else a + stop["share"] * (b - a)
    f = {"stretches": [{"kind": "climb", "t": [0.0, end], "stage": [0, 0]}], "planned": {"t": [0.0, ends[-1][1]], "lit": lit, "ends": ends}}
    return readings.record(wrong, rule.build("drill", "drill", stage, stages)["stages"], f, stages, full)


def _before(cause: str, stage: int) -> float:
    r = _written(cause, stage, STAGES, True, 0.5, 1.0)
    return float(sum(x["t"] < r["end"] - 1.0 for x in readings.leaves(r)))


@lru_cache(maxsize=2)
def drill(full: bool) -> dict[str, Any]:
    """Every cause in every place, four times each: how often do the readings single it out, how often only together with others, how often not?"""
    alone = among = missed = 0
    for stages in (STAGES, SOLID):
        for c in CAUSES.values():
            for i in range(len(stages)):
                if not c.weight or not applies(c, i, stages):
                    continue
                for at, size in ((0.35, 0.8), (0.75, 1.2)):
                    r = _written(c.id, i, stages, full, at, size)
                    w = inquiry.weigh(r, stages)[f"{c.id}/{i}"]["word"]
                    alone, among, missed = alone + (w == "most"), among + (w == "probable"), missed + (w not in ("most", "probable"))
    n = alone + among + missed
    return {"of": n, "alone": alone, "among": among, "missed": missed}


def loaded() -> list[Case]:
    """1.5 t too much oxygen in the last stage of a rocket that was planned to its limit."""
    from cortexa.flight.plan import rocket
    from cortexa.industry.register import register
    e = register().get("proton-m")
    v = rocket({"entry": e}, 15000.0, fairing=True)
    p = Problem(v, Pad("earth", 45.92, 63.34, 90), Goal(200e3, 64.8), again=False)
    plan = tell(p, refine(p, p.begin())[0], 0)
    spare = plan.margin_kg
    tight = replace(v, payload=v.payload + max(spare - 100, 0))
    p = Problem(tight, p.pad, p.goal, again=False)
    plan = tell(p, refine(p, p.begin())[0], 0)
    got = built.fly(plan, replace(tight, payload=tight.payload + 1500), None)
    return [Case("proton-2010", "Proton-M, 5 December 2010, 1.5 t too much oxygen aboard", "Falls short of orbital speed", 1, float(plan.ok and not got.ok), "", 0.1, PROTON, f"1: yes. Cortexa finds {-got.margin_ms:,.0f} m/s missing; how much it was in reality is not published there.")]


# what the two drills gave: how many of the causes the readings single out. A test repeats them.
DRILL = {"of": 92, "full": 92, "small": 70}


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    return [*apollo(), *strut(), *loaded()]
