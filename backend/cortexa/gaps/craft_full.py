"""The full test of a completed lander or ship: the flight core flies its way second by second, with real positions of the worlds (D-83, D-93).

The craft begins in space, because its rocket is another matter: a stage that is strong enough throws it on its way, or takes it to where
the real one begins to work itself. What is left in its tanks at the end is the answer.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError
from cortexa.flight import plan
from cortexa.flight.ascent import SHAPE, SPIN, Pad
from cortexa.flight.gravity import field
from cortexa.flight.landing import Gate, Rockets, settle
from cortexa.flight.space import lean
from cortexa.flight.vehicle import G0
from cortexa.gaps import craft_ranges as R
from cortexa.gaps import facts as F
from cortexa.gaps.craft_options import spare_load
from cortexa.gaps.crafts import Craft, flown, read, stack
from cortexa.gaps.way import LEGS, SHED
from cortexa.industry.register import register

Tell = Callable[[float, str], None]
THROWER = "The rocket's last stage"
DAYS = 4.0


def visits(c: Craft) -> str:
    """The station that a ship goes to in this test."""
    return "" if c.way.get("start") != "station" or not c.legs else "tiangong" if c.entry.get("country") == "CN" else "iss"


def run(astro: Astronomy, start: float, id: str, values: dict[str, float], number: int, progress: Tell, station: dict[str, Any] | None = None) -> dict[str, Any]:
    """`station`: where the station stands at the start of the flight, for ships that visit one."""
    c = read(id)
    x = stack(c, values)
    if x is None:
        raise CortexaError(f"Parts of {c.entry['name']} are still open.")
    found = {"steps": [], "ok": True, "why": "", "spare_ms": None, "short_ms": 0.0, "place": ""}
    kind = c.way.get("start")
    if c.legs:
        found = _mars(c, values, progress) if kind == "mars" else _station(c, astro, start, values, number, progress, station) if kind == "station" else _moon(c, astro, start, values, number, progress)
    exact = {k: found[k] for k in ("spare_ms", "short_ms")} if c.legs and found["spare_ms"] is not None or not found["ok"] else None
    if not found["ok"] and not found["short_ms"]:  # it failed for another reason than its propellant: the text says which
        exact = None
    facts = R.judge(c, values, exact=exact)
    if exact is None:
        for f in facts:
            f.name = f.name.removesuffix(", first estimate")
    word, text = F.verdict(facts, 0, thing="ship" if c.entry["kind"] == "ship" else "lander")
    if not found["ok"] and word != "contradicts":
        word, text = ("contradicts", f"It does not hold its way: {found['why']}") if found["short_ms"] or "too weak" in found["why"] else ("unsettled", f"The calculation could not finish the way: {found['why']} That may be a failure of the calculation, not of the craft.")
    load = spare_load(c, values) if found["ok"] else None
    out = {"facts": [f.as_dict() for f in facts], "verdict": word, "summary": text, "steps": found["steps"], "place": found["place"], "spare_ms": found["spare_ms"], "mass_kg": float(x.mass[0]), "notes": found.get("notes", []),
           "loads": {"down": load} if load is not None and any(g["do"] in ("land", "mars") for g in c.legs) else {}}
    return out


def _site(c: Craft) -> tuple[Pad, str]:
    e = register().get(str(c.way.get("site") or "apollo-11-site"))
    return Pad(e["body"], float(e["lat"]), float(e["lon"]), float((e.get("figures", {}).get("elevation_m") or {}).get("value") or 0.0)), e["name"]


def _parked(height: float, inclination: float) -> list[float]:
    r = SHAPE["earth"][0] + height
    v, i = math.sqrt(field("earth").gm / r), math.radians(inclination)
    place, way = np.array([r, 0.0, 0.0]), np.array([0.0, v * math.cos(i), v * math.sin(i)])
    return [*place, *(way - np.cross([0, 0, SPIN["earth"]], place))]


def _moon(c: Craft, astro: Astronomy, start: float, values: dict[str, float], number: int, progress: Tell) -> dict[str, Any]:
    """From a low orbit of the Earth to the Moon, and what follows there."""
    site, where = _site(c)
    parts = flown(c, values, number)
    begins = str(c.way["start"])
    whole = sum(p["dry_kg"] + (p.get("propellant_kg") or 0.0) for p in parts)
    along = max((float(g.get("with_kg") or 0.0) for g in c.legs), default=0.0)
    alone = begins == "earth"
    dv = 3142.0 + (900.0 if begins == "moon" else 0.0)
    ratio = math.exp(1.06 * dv / (450 * G0))
    dry = 0.08 * (whole + along)
    push = {"name": THROWER, "dry_kg": dry, "propellant_kg": (whole + along + dry) * (ratio - 1), "thrust_n": 0.5 * (whole + along) * G0, "isp_s": 450.0, "look": "stage"}
    lands = any(g["do"] == "land" for g in c.legs)
    place = {"world": "moon", "latitude": site.latitude, "longitude": site.longitude, "height": site.height, "name": where}
    names = [p["name"] for p in parts]
    steps: list[dict[str, Any]] = [{"do": "leave", "world": "moon", "days": DAYS, "height_km": 100, **({"site": place} if lands else {})}]
    if begins == "moon-way":
        steps.append({"do": "cast", "parts": [THROWER]})
    steps.append({"do": "stop", "height_km": 100})
    if begins == "moon":
        steps.append({"do": "cast", "parts": [THROWER]})
    if along:  # what it pushed into orbit stays there
        parts.append({"name": "What it brings along", "dry_kg": along, "look": "probe"})
        steps.append({"do": "cast", "parts": ["What it brings along"]})
    if lands:
        steps += [{"do": "rest", "hours": 4}, {"do": "land", "site": place}]
    if any(g["do"] == "rise" for g in c.legs):
        gone = [names[i] for g in c.legs if g["do"] == "land" for i in g.get("drop") or []]
        steps += [{"do": "rest", "hours": 24}, *([{"do": "cast", "parts": gone}] if gone else []), {"do": "up", "height_km": 100}]
    if any(g["do"] == "home" for g in c.legs):
        steps += [{"do": "rest", "hours": 24}, {"do": "home", "land": False}]
    sky = plan.Pilot(astro, start, 12.0).sky
    tilt = max(abs(lean(sky, "moon", 0.0, DAYS)) + 1.2, 28.5)
    f = plan.fly(astro, start, {"resume": {"world": "earth", "fixed": _parked(200e3, tilt), "parts": parts if alone else [push, *parts]}, "steps": steps, "waiting": {}}, progress)
    return _told(c, f, where if lands else "", values)


def _down(high: float) -> float:
    """The burn after which the lowest point of a round orbit lies 50 km above the ground, deep in the air."""
    g, low = field("earth").gm, SHAPE["earth"][0] + 50e3
    return math.sqrt(g / high) - math.sqrt(2 * g * low / (high * (high + low)))


def _station(c: Craft, astro: Astronomy, start: float, values: dict[str, float], number: int, progress: Tell, target: dict[str, Any] | None) -> dict[str, Any]:
    """From the orbit in which a rocket leaves it, below and behind the station, up to it and away again."""
    if target is None:
        raise CortexaError("The station that it visits is not named.")
    parts = flown(c, values, number)
    s, w = np.array(target["fixed"]), np.array([0, 0, SPIN["earth"]])
    r, v = s[:3], s[3:] + np.cross(w, s[:3])
    n = np.cross(r, v) / np.linalg.norm(np.cross(r, v))
    a, u = -math.radians(25.0), r / np.linalg.norm(r)
    t = np.cross(n, u)
    q, d = u * math.cos(a) + t * math.sin(a), t * math.cos(a) - u * math.sin(a)
    big = SHAPE["earth"][0] + 220e3
    speed = math.sqrt(field("earth").gm / big)
    names, station = [p["name"] for p in parts], target["parts"][0]["name"]
    steps = [{"do": "meet", "name": station, "patience_h": 48}, {"do": "split", "parts": names, "keep": station}]
    f = plan.fly(astro, start, {"resume": {"world": "earth", "fixed": [*(q * big), *(d * speed - np.cross(w, q * big))], "parts": parts}, "steps": steps, "waiting": {station: target}}, progress)
    out = _told(c, f, station, values)
    if out["ok"] and out["spare_ms"] is not None and any(g["do"] == "down" for g in c.legs):
        need = _down(float(np.linalg.norm(r)))
        out["steps"].append({"what": LEGS["down"], "part": c.parts[c.legs[-1]["by"][-1]].name, "speed_ms": round(need, 1), "burnt_kg": None, "left_kg": None})
        if out["spare_ms"] < need:
            out |= {"ok": False, "short_ms": need - out["spare_ms"], "spare_ms": 0.0, "why": f"{need - out['spare_ms']:.0f} m/s are lacking to leave the orbit at the end."}
        else:
            out["spare_ms"] -= need
    return out


def _mars(c: Craft, values: dict[str, float], progress: Tell) -> dict[str, Any]:
    """The last part, from the published height and speed at which the parachute lets go."""
    site, where = _site(c)
    leg = c.legs[0]
    i = leg["by"][0]
    x = stack(c, values)
    assert x is not None
    progress(0.3, "The last part of the landing, on the engine")
    kept = [k for k in range(len(c.parts)) if k not in (leg.get("before") or [])]
    whole = float(sum(x.dry[k, 0] + x.propellant[k, 0] for k in kept)) + c.load
    m, fuel, isp = whole * (1 - SHED), float(x.propellant[i, 0]), float(x.isp[i, 0])
    up = site.place / np.linalg.norm(site.place)
    east = np.cross([0.0, 0.0, 1.0], up)
    east /= np.linalg.norm(east)
    state = np.concatenate([site.place + float(leg["high_m"]) * up, -float(leg["fast_ms"]) * up + 8.0 * east])
    _, o, _ = settle("mars", site, state, m, Rockets(float(x.thrust[i, 0]), isp, least=(c.parts[i].value("throttle_min_pct") or 10.0) / 100), (Gate("Slow", 0.0, 21.0, 0.0, 0.75, 0.0),), hang=0.0, end_speed=0.75)
    burnt, speed = m - float(o["mass"][0]), float(o["speed"][0])
    asked = isp * G0 * math.log(m / (m - burnt))
    down = float(o["miss"][0]) < 60 and speed < 3.5
    left = isp * G0 * math.log((m - burnt) / (m - fuel)) if burnt < fuel < m else 0.0
    need = isp * G0 * math.log((m - fuel) / (m - burnt)) if burnt >= fuel else 0.0
    why = "" if down and burnt < fuel else f"{c.parts[i].name} is too weak: it reaches the ground at {speed:.0f} m/s." if not down else f"The engines would have to burn {burnt:,.0f} kg and have {fuel:,.0f} kg."
    return {"ok": down and burnt < fuel, "why": why, "spare_ms": left if down and burnt < fuel else 0.0, "short_ms": need, "place": where,
            "steps": [{"what": LEGS["mars"], "part": c.parts[i].name, "speed_ms": round(asked, 1), "burnt_kg": round(burnt, 1), "left_kg": round(max(fuel - burnt, 0.0), 1)}], "notes": ["Shell and parachute are taken to weigh the same share of the entry mass as those of Perseverance."]}


def _told(c: Craft, f: dict[str, Any], where: str, values: dict[str, float]) -> dict[str, Any]:
    """What the flight core found, for the parts of the craft alone."""
    mine = {p.name: i for i, p in enumerate(c.parts)}
    rows = [{k: r[k] for k in ("what", "part", "speed_ms", "burnt_kg", "left_kg")} for r in f["ledger"] if r["part"] in mine]
    out = {"ok": f["ok"], "why": f["why"], "steps": rows, "spare_ms": next((float(r["spare_ms"]) for r in reversed(f["ledger"]) if r["part"] in mine), None) if f["ok"] else 0.0, "short_ms": 0.0, "place": where, "notes": []}
    lacks = f["marks"].get("short")
    if lacks and lacks["part"] in mine:
        x = stack(c, values)
        assert x is not None
        v = float(x.isp[mine[lacks["part"]], 0]) * G0
        heavy = lacks["need_kg"] / (1 - math.exp(-lacks["speed_ms"] / v))
        out["short_ms"] = max(lacks["speed_ms"] + v * math.log(1 - lacks["have_kg"] / heavy), 1.0)
    return out
