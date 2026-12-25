"""The full test of a completed suit: its published working day, minute by minute, at its own place (D-84, D-93)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.completing.suits import Suit, judge, read
from cortexa.core.errors import CortexaError
from cortexa.environment.provider import SUNLIGHT, Environment
from cortexa.gaps import facts as F
from cortexa.industry.register import register
from cortexa.proving import suit as wearing
from cortexa.proving.suit_form import SUIT
from cortexa.proving.surroundings import Course
from cortexa.proving.trials import Trials

TURN, LIT = 92.8 * 60, 0.61  # one turn of the station, and the share of it in sunlight
WORKED = {"oxygen": "oxygen", "co2": "co2", "water": "water", "power": "battery"}  # the checks of the proving ground, and the facts here
SKIP = ("strength", "reserve")  # no strength of fabric and no use of the reserve is published for any suit


def in_orbit(hours: float) -> Course:
    """Beside a station, 400 km up: Sun for three fifths of every turn, the warm Earth below, nothing above."""
    t = np.arange(0, hours * 3600 + 1, 120.0)
    n = len(t)
    lit = np.where((t % TURN) < LIT * TURN, 1.0, 0.0)
    zero = np.zeros(n)
    return Course("Earth orbit", t, "", zero, np.full(n, 255.0), zero, np.full(n, 255.0), zero, SUNLIGHT * lit, zero, np.full(n, 45.0), 0.3, 1.0,
                  notes=("Sunlight for 57 of every 93 minutes; the Earth fills the lower half of the view at 255 K.",))


def described(s: Suit, values: dict[str, float]) -> dict[str, Any]:
    """The suit in the terms of the proving ground. What the register does not know and no gap asks for keeps its usual value."""
    d = s.day
    v = SUIT.begin() | {"insulation": d["insulation"], "scrubber": d["co2"], "cooler": d["cooler"], "maker": "none", "radiator": 0.0, "heater": 0.0, "work": "own", "work_w": float(d["work_w"]), "hours": s.hours, "strength": 1.0, "night": "no",
                        "tools_kg": 0.0}
    got = {k: values.get(f"0.{k}", s.value(k)) for k in s.keys}
    for f in SUIT.fields:
        if f.register in got and got[f.register] is not None:
            v[f.id] = float(got[f.register] or 0.0) * f.scale
    mass = float(got.get("mass_kg") or 100.0)
    return v | {"garment_kg": mass * d["garment_share"], "pack_kg": mass * (1 - d["garment_share"])}


def place(s: Suit) -> tuple[str, dict[str, Any]]:
    if s.day["world"] == "orbit":
        return "outside a station", {}
    e = register().get(s.day["place"])
    return e["name"], {"body": e["body"], "lat": e["lat"], "lon": e["lon"], "place": e["name"]}


def run(env: Environment, id: str, values: dict[str, float], progress: Callable[[float, str], None]) -> dict[str, Any]:
    s = read(id)
    if any(x.id not in values for x in s.open):
        raise CortexaError(f"Parts of {s.entry['name']} are still open.")
    v = described(s, values)
    name, where = place(s)
    progress(0.1, "Light, ground and air at the place")
    if s.day["world"] == "orbit":
        course = in_orbit(max(24.0, 2 * s.hours))
    else:
        v |= where
        trials = Trials(env, {})
        course = trials.mars(v, trials.now()) if s.day["world"] == "mars" else trials.moon(v, 20.0 if abs(where["lat"]) < 70 else None)
    progress(0.5, "The working day, minute by minute")
    day = wearing.day(v, course, leave=(*SKIP, *(("load",) if s.day["world"] == "orbit" else ())))
    hours = {WORKED[c.id]: float(c.hours) for c in day.checks if c.id in WORKED and c.hours is not None}
    facts = judge(s, values, hours=hours)
    for c in day.checks:
        if c.id == "heat":
            facts.append(F.Fact("heat", "Heat of the body", f"balance for {s.hours:g} hours", "holds" if c.passes else "does not hold", "agrees" if c.passes else "contradicts", c.text, short="its cooling", label="Needed"))
        elif c.id == "co2" and c.hours is None and c.passes is False:
            facts.append(F.Fact("breath", "Cleaning of the breath", "must work there", "does not work", "contradicts", c.text, short="the way it cleans the breath", label="Needed"))
        elif c.id == "load":
            facts.append(F.Fact("load", "Mass that can be worn", "a person of 82 kg", "can carry it" if c.passes else "cannot carry it", "agrees" if c.passes else "doubtful" if s.day["world"] == "moon" else "contradicts", c.text, "0.mass_kg" if "0.mass_kg" in values else "", short="its mass", label="Worn by"))
    word, text = F.verdict(facts, 0, thing="suit")
    series = day.series
    return {"facts": [f.as_dict() for f in facts], "verdict": word, "summary": text, "place": name, "steps": [], "loads": {}, "notes": list(course.notes), "series": series, "figures": day.figures,
            "hours": {k: round(x, 2) for k, x in hours.items()}}
