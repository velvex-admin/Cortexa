"""The full test: the completed rocket climbs, step by step, to every orbit for which its makers state a payload."""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.flight.ascent import Goal, Pad, climb, most
from cortexa.flight.vehicle import G0, Vehicle, from_register
from cortexa.gaps import facts as F
from cortexa.gaps import quick
from cortexa.gaps import ranges as G
from cortexa.gaps.stages import filled, read
from cortexa.industry.register import register

NEAR = 0.02  # of the payload may be left when the climbs end; it is added to the answer, which is then right to a fraction of that
SHARE = {"leo": 0.45, "sso": 0.25, "gto": 0.3}


def run(id: str, values: dict[str, float], pad: dict[str, Any], progress: Callable[[float, str], None]) -> dict[str, Any]:
    rocket = read(id)
    entry = filled(rocket, values)
    engines = {s["engine"]: register().get(s["engine"]) for s in entry["stages"] if s.get("engine")}
    start = Pad("earth", pad["lat"], pad["lon"], 3.0)
    lat = abs(pad["lat"])
    x = G.one(rocket, values, lat)
    if x is None:
        raise CortexaError("Parts of this rocket are still open.")
    orbits = [k for k in F.orbits(rocket, lat)] or ["leo"]
    if "leo" not in orbits:
        orbits.insert(0, "leo")
    loads: dict[str, float] = {}
    lost: list[str] = []  # orbits to which no way was found: that says nothing about the rocket
    offset, done, notes = 0.0, 0.0, []
    whole = sum(SHARE[k] for k in orbits)
    for k in orbits:
        where = "a low orbit" if k == "leo" else "a Sun-synchronous orbit" if k == "sso" else "the way to the geostationary orbit"

        def tell(n: int, k: str = k, where: str = where, done: float = done) -> None:
            progress((done + SHARE[k] * (1 - 0.72 ** (n - 1))) / whole, f"Climb {n} to {where}, each with another payload")

        guess = max(float(quick.most(x, k, offset)[0]), 1.0)
        v = from_register(entry, engines, guess)
        if k == "gto":
            kg_ = _transfer(v, start, lat, guess, tell)
        else:
            most_, c = most(v, start, Goal(200e3, max(lat, 0.1)) if k == "leo" else Goal(*quick.SUN), first=guess, close=NEAR, tell=tell)
            kg_ = most_ if c is not None else None
        if kg_ is None:
            lost.append(k)
            notes.append(f"{F.NAMES[k][1]}: the calculation found no way there. That says nothing about the rocket.")
            done += SHARE[k]
            continue
        kg = loads[k] = max(kg_, 0.0)
        if k == "leo" and kg > 0:  # what this very rocket needs beyond the quick estimate, for the next estimates
            offset = float(quick.spare(x, np.array([kg]), "leo", 0.0)[0])
        done += SHARE[k]
    found = F.judge(rocket, x, loads, values, exact=True)
    word, text = F.verdict(found, 0)
    if "leo" in lost:
        if word != "contradicts":
            word, text = "unsettled", "The calculation found no way into the orbit. That is a failure of the calculation, not of the rocket. Another thrust of the upper stages often helps."
    elif loads["leo"] <= 0:
        word, text = "contradicts", "This rocket does not reach an orbit, not even empty. The real one does."
    return {"loads": loads, "offset": round(offset, 1), "facts": [f.as_dict() for f in found], "verdict": word, "summary": text, "mass_kg": float(x.mass[0]) + loads.get("leo", 0.0), "notes": notes, "pad": {k: pad.get(k) for k in ("place", "pad", "name", "at", "lat", "lon")}}


def _transfer(v: Vehicle, start: Pad, lat: float, first: float, tell: Callable[[int], None]) -> float | None:
    """The payload with which the last stage can still raise the orbit to the geostationary height."""
    last, a, past = v.stages[-1], first, []
    for n in range(8):
        tell(n + 1)
        c = climb(v.carrying(a), start, Goal(200e3, max(lat, 0.1)), full=False)
        if c.kind in ("path", "lift"):
            a *= 0.8
            continue
        need = (a + last.dry + last.kept) * (math.exp(quick.TRANSFER / (last.isp * G0)) - 1)
        left = c.margin_kg - need
        past.append((a, left))
        if abs(left) < NEAR * max(a, 50.0):
            break
        if len(past) == 1:
            a = max(a + 0.4 * left, 0.1 * a)
        else:
            (a0, m0), (a1, m1) = past[-2:]
            a = max(a1 - left / min((m1 - m0) / (a1 - a0) if a1 != a0 else -1.0, -0.3), 0.1 * a1)
    return past[-1][0] if past else None
