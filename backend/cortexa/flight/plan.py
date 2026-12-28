"""A flight plan: a rocket, a pad, what it carries, and steps. In: plain data. Out: the whole flight as plain data.

Whatever cannot be done ends the flight at that step, with the reason, and everything flown until then is kept.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.flight import aboard, balance, bearing, broken, built, cislunar, decay, falling, orbits, recover, signal, sound, standing, wind
from cortexa.flight.ascent import SHAPE, SPIN, Air, Goal, Pad, beyond
from cortexa.flight.craft import Part
from cortexa.flight.gravity import field
from cortexa.flight.sky import FRAMES, gm
from cortexa.flight.space import lean
from cortexa.flight.vehicle import G0, Stage, Vehicle, from_register
from cortexa.flight.voyage import DAY, EQUATOR, NAMES, Pilot, Short, Voyage, finish

Progress = Callable[[float, str], None]
DAYS = {"moon": 3.0, "mars": 300.0}  # usual lengths of the way
MOST_STEPS = 24
GOOD_HOME = 14.5e3  # m/s: no capsule has entered the air faster than about 12.9 km/s (Stardust); beyond this none is offered

ASSUMED = [
    "The craft is a point with mass, thrust and, in air, measured lift and drag.",
    "Gravity: the uneven fields of the Earth, the Moon and Mars, and the pull of the others and of the Sun.",
    "The air over the Earth is the standard atmosphere of 1976. Its wind is the one chosen for the flight, as weather balloons measured it in December, or none. The air over Mars follows place, season and hour.",
    "Engines burn at their stated thrust and specific impulse; steering is exact.",
]
LIMITS = [
    "Bending, sloshing, heating of the structure and errors of navigation are not calculated.",
    "The wind of a day comes from one balloon, which may have risen far from the pad. The swing of the engines is reckoned from the shape of the rocket, without fins; near the speed of sound the air presses up to half as hard again for a short while.",
    "Of a docking: how the ship turns about itself, the push of its thrusters on the other craft, and what bends or swings when both touch are not calculated.",
    "A stage that comes back falls without the lift that the real one draws from its body and fins. For high orbits the payload that its return costs is calculated too small.",
    "Results are for study inside Cortexa, not for real flights.",
]


# -- reading a plan --------------------------------------------------------------------------------------------------------------------

def ground(p: dict[str, Any]) -> Pad:
    """A place whose height is given above the zero surface of the maps, as the flight needs it: above the ellipsoid."""
    world = str(p.get("world") or p.get("body") or "")
    if world not in SHAPE:
        raise CortexaError("Flights go to and from the Earth, the Moon and Mars.")
    lat, lon = float(p["latitude"]), float(p["longitude"])
    height = float(p.get("height") or 0.0)
    if world in EQUATOR:
        flat = Pad(world, lat, lon, 0.0).place
        r = float(np.linalg.norm(flat))
        height += field(world).level(flat / r, SPIN[world], EQUATOR[world]) - r
    return Pad(world, lat, lon, height)


def works(facts: dict[str, Any], payload: float, name: str) -> Vehicle:
    """A rocket from the owner's own works. Its design counts boosters and the core beside them as one step; here they are two again:
    the core burns on without a pause when the boosters go."""
    stages, beside = [], 1.0
    given = list(facts.get("stages") or [])
    if len(given) > 1 and given[0].get("drops") == "boosters":
        both, core = given[0], given[1]
        n, low, mid = int(both.get("each") or 2), float(both.get("held_back") or 1.0), float(core["thrust_vac_n"])
        flow_c = low * mid / (float(core["isp_vac_s"]) * G0)
        flow = float(both["thrust_vac_n"]) / (float(both["isp_vac_s"]) * G0) - flow_c
        push = float(both["thrust_vac_n"]) - low * mid
        used = flow_c * float(both["propellant_kg"]) / (flow + flow_c)
        stages.append(Stage(str(both.get("name") or "Boosters"), float(both["dry_kg"]) / n, (float(both["propellant_kg"]) - used) / n, push / n, push / (flow * G0),
                            max(float(both.get("thrust_sea_n") or 0.0) - low * float(core.get("thrust_sea_n") or 0.0), 0.0) / n, count=n, role="booster", solid=not both.get("engine"),
                            throttle=1.0, basis="entered", engines=max(1, int(both.get("engines") or n) // n)))
        given = [{**core, "propellant_kg": float(core["propellant_kg"]) + used}, *given[2:]]
        beside = low
    for i, s in enumerate(given):
        try:
            stages.append(Stage(str(s.get("name") or f"Stage {i + 1}"), float(s["dry_kg"]), float(s["propellant_kg"]), float(s["thrust_vac_n"]), float(s["isp_vac_s"]), float(s.get("thrust_sea_n") or 0.0),
                                role="core" if i == 0 else "stage", pause=float(s.get("pause_s") or 3.0), basis="entered", engines=int(s.get("engines") or 1), throttle=min(0.6, beside)))
        except KeyError as e:
            raise CortexaError("That design has no complete engine figures, so it cannot fly.") from e
    if not stages:
        raise CortexaError("That design has no engine figures, so it cannot fly.")
    nose = float(facts.get("fairing_kg") or 0.0)
    if 0 < nose < stages[-1].dry:
        stages[-1] = replace(stages[-1], dry=stages[-1].dry - nose)
    else:
        nose = 0.0
    drag = 1.0 if stages[0].role == "booster" else max(1.0, float(facts.get("drag_factor") or 1.0) / 1.1)  # boosters are looked at on their own
    return Vehicle(name, tuple(stages), payload, float(facts.get("core_m") or facts["diameter_m"]), fairing=nose, drag=drag, basis="entered", beside=beside)


@lru_cache(maxsize=1)
def held_back() -> dict[str, dict[str, Any]]:
    """What the makers of rockets hold back, made by `tools/derive/held_back.py` (D-102)."""
    return dict(json.loads(Path(__file__).with_name("held_back.json").read_text()))


def rocket(spec: dict[str, Any], payload: float, *, fairing: bool) -> Vehicle:
    if spec.get("facts"):
        v = works(spec["facts"], payload, str(spec.get("name") or "Own rocket"))
    elif spec.get("entry"):
        kept = {int(k): float(x) for k, x in (spec.get("keep") or {}).items()}  # propellant that stages keep for their own return
        v = from_register(spec["entry"], spec.get("engines") or {}, payload, fairing=fairing, kept=kept or None)
        h = held_back().get(v.entry)
        if h and h["held_kg"] and not spec.get("bare") and not spec.get("ship"):
            v = replace(v, stages=(*v.stages[:-1], replace(v.stages[-1], dry=v.stages[-1].dry + h["held_kg"])), notes=(*v.notes,
                        f"{h['held_kg']:,.0f} kg ride on the last stage that its makers hold back: with the figures of the register alone the rocket would carry {h['calculated_kg']:,.0f} kg where they state {h['published_kg']:,.0f} ({h['under']})."))
    else:
        raise CortexaError("Choose a rocket.")
    return v


def _fail(v: Vehicle, i: int, share: float) -> Vehicle:
    """The failure the owner has chosen to test: one engine of one stage stops part of the way through its burn."""
    if not 0 <= i < len(v.stages) or not 0.01 <= share <= 0.99:
        raise CortexaError("Choose a stage of this rocket and a moment within its burn for the engine to stop.")
    if v.stages[i].role == "booster":
        raise CortexaError("An engine that fails in one of the boosters turns the whole rocket. That is not calculated. Choose the core or an upper stage.")
    return replace(v, stages=(*v.stages[:i], v.stages[i].failing(share), *v.stages[i + 1:]))


def _stops(p: Pilot, i: int, share: float) -> None:
    """The only engine of a stage stops: the rocket falls on, unpowered, from where it was."""
    o = p.out
    c = o.climb
    if c is None or not c.series or c.table is None or o.pad is None:
        return
    lit = next(e["t"] for e in c.table.events if e["kind"] == "lit" and e["stage"] == i)
    s, stage = c.series, p.out.rocket.stages[i]  # type: ignore[union-attr]
    burnt = np.interp(lit, s["t"], s["mass"]) - s["mass"]
    past = (s["t"] > lit) & (burnt >= share * stage.usable * stage.count)
    if not past.any():
        raise CortexaError("The orbit is reached before that moment: with this load the stage does not burn so long.")
    k = int(np.argmax(past)) + 1
    c.series = {key: x[:k] for key, x in s.items()}
    t = float(s["t"][k - 1])
    c.events = [e for e in c.events if e["t"] < t] + [{"t": round(t, 2), "kind": "engine out", "stage": i, "name": stage.name, "dropped_kg": 0.0, "mass_kg": float(s["mass"][k - 1])},
                                                    {"t": round(t, 2), "kind": "lost", "stage": i, "name": stage.name, "dropped_kg": 0.0, "mass_kg": float(s["mass"][k - 1])}]
    world = o.pad.world
    need = math.sqrt(gm(world) / float(np.linalg.norm(s["r"][k - 1]))) - float(s["speed"][k - 1])
    c.end, c.ok, c.margin_ms, c.margin_kg = t, False, -need, 0.0
    o.stretches, o.ledger, o.events = [], [], []
    o.ok, o.kind = False, "fault"
    o.why = (f"Chosen failure: the only engine of “{stage.name}” stops {t:,.0f} s after lift-off, {s['height'][k - 1] / 1000:,.0f} km high and at {s['speed'][k - 1]:,.0f} m/s. "
             f"{need:,.0f} m/s are missing for an orbit. What is left falls back.")
    p.stack = []


def _craft(c: dict[str, Any]) -> dict[str, Any]:
    """A craft that an earlier flight left behind."""
    out = {"world": c["world"], "parts": [Part.read(p) for p in c["parts"]]}
    if c.get("ground"):
        g = c["ground"]
        return out | {"ground": Pad(c["world"], g["latitude"], g["longitude"], g["height"])}
    return out | {"fixed": c["fixed"]} | ({"halo": True} if c.get("halo") else {})


def _apart(c: dict[str, Any], taken: set[str], owner: str) -> dict[str, Any]:
    """No two parts of a flight have the same name, or a step could not say which it means."""
    for q in c["parts"]:
        if q.name in taken:
            q.name = f"{q.name} of {owner}"[:60]
        taken.add(q.name)
    return c


def _number(s: dict[str, Any], key: str, low: float, high: float, word: str, otherwise: float | None = None) -> float | None:
    v = s.get(key)
    if v is None or v == "":
        return otherwise
    x = float(v)
    if not math.isfinite(x) or not low <= x <= high:
        raise CortexaError(f"{word} must lie between {low:g} and {high:g}.")
    return x


def length(plan: dict[str, Any]) -> float:
    """How many days the positions of the worlds must be known for."""
    days = 12.0 + (60.0 if ((plan.get("resume") or {}).get("halo")) or any(isinstance(c, dict) and c.get("halo") for c in (plan.get("waiting") or {}).values()) else 0.0)
    for s in plan["steps"]:
        do = s.get("do")
        if do == "leave":
            days += float(s.get("days") or DAYS.get(str(s.get("world")), 3.0)) + 12
        elif do == "halo":
            days += 60.0
        elif do == "rest":
            days += float(s.get("hours") or 0) / 24
        elif do == "home":
            days += 1250.0 if not s.get("days") else float(s["days"]) + 5
        elif do in ("land", "around"):
            days += 14
    # the way home from Mars waits for its window
    return min(days, 3000.0)


def returning(v: Vehicle, wanted: list[dict[str, Any]], pad: Pad) -> list[recover.Plan]:
    """The stages that are to come back, as `simulation/flights.py` has written them out."""
    out = []
    for w in wanted:
        i = int(w["stage"])
        if pad.world != "earth":
            raise CortexaError("The return of a stage is calculated for the Earth only.")
        if not 0 <= i < len(v.stages) - 1:
            raise CortexaError("Only stages below the last one can come back.")
        s = v.stages[i]
        if s.solid:
            raise CortexaError(f"{s.name}: a solid motor cannot be lit again, so it cannot land.")
        way = recover.way(w["way"]) if w.get("way") else recover.usual(s)
        out.append(recover.Plan(i, float(w["wide"]), str(w["to"]), way, tuple((str(x["name"]), ground(x)) for x in w.get("places") or [])))
    return out


def sideways(latitude: float, lanes: list[Any]) -> tuple[float, float] | None:
    """The orbit that is reached in the allowed direction nearest to due east, and that direction. None: due east is allowed."""
    if not lanes or any((90 - float(a)) % 360 <= (float(b) - float(a)) % 360 for a, b in lanes):  # a lane may run across north
        return None
    edge = min((float(x) + s for a, b in lanes for x, s in ((a, 1.0 if (float(b) - float(a)) % 360 > 2 else 0.0), (b, -1.0 if (float(b) - float(a)) % 360 > 2 else 0.0))), key=lambda x: abs((x - 90 + 180) % 360 - 180))
    return round(math.degrees(math.acos(math.cos(math.radians(latitude)) * math.sin(math.radians(edge)))), 1), edge


def southward(pad: Pad, height: float, inclination: float | None) -> bool:
    """Whether an orbit is better reached towards the south: where the site may only be left in certain directions, the smaller turn."""
    if not pad.lanes or inclination is None:
        return False
    return beyond(pad, height, inclination, True) < beyond(pad, height, inclination, False)


# -- flying it --------------------------------------------------------------------------------------------------------------------------

def lacking(steps: list[dict[str, Any]]) -> str | None:
    """What can be seen to be missing before anything is calculated."""
    aimed = False  # a return from the Moon aims at a place of its own at sea
    for i, s in enumerate(steps, 1):
        aimed |= s.get("do") in ("around", "home")
        if s.get("do") == "land" and not s.get("site") and not aimed:
            return f"Step {i}, “Land”, has no landing place. Open that step and choose one."
    return None


def fly(astro: Astronomy, start: float, plan: dict[str, Any], tick: Progress = lambda _a, _b: None) -> dict[str, Any]:
    steps = plan.get("steps") or []
    if len(steps) > MOST_STEPS:
        raise CortexaError(f"A plan has at most {MOST_STEPS} steps.")
    parts = [Part.read(p) for p in plan.get("craft") or []]
    names = [p.name for p in parts]
    if len(set(names)) < len(names):
        raise CortexaError("Two parts have the same name. Give each its own.")
    tick(0.02, "Reading the positions of the worlds")
    p = Pilot(astro, start, length(plan), tick)
    taken = set(names) | {str(q.get("name")) for q in (plan.get("resume") or {}).get("parts", [])}
    if (stages := ((plan.get("rocket") or {}).get("entry") or {}).get("stages")) and not plan.get("resume"):
        taken.add(str((plan["rocket"].get("ship") or {}).get("name") or stages[-1]["name"]))
    for name, c in (plan.get("waiting") or {}).items():
        p.expect(name, _apart(_craft(c), taken, name))
    if plan.get("resume"):
        first = _craft(plan["resume"])
        p.resume(first)
    else:
        o = plan.get("orbit") or {}
        load = sum(x.mass for x in parts) if parts else float(plan.get("payload_kg") or 0.0)
        shell = any(x.shell == "capsule" for x in parts)
        v = rocket(plan["rocket"], load, fairing=bool(plan.get("fairing", not shell)))
        if (made_by := plan["rocket"].get("facts")) and made_by.get("tall_m"):
            p.bears = {"walls": bearing.own(made_by, v), "tall": float(made_by["tall_m"])}
        ship = plan["rocket"].get("ship")  # the last stage is itself the craft, as with Starship
        if ship and ship.get("dry_kg"):
            v = replace(v, stages=(*v.stages[:-1], replace(v.stages[-1], dry=_number(ship, "dry_kg", 100, 2e6, "The empty mass of the ship (kg)") or 0.0)))
        tower = sum(x.tower for x in parts)
        if tower:
            v = replace(v, fairing=v.fairing + tower)
            for x in parts:
                x.tower = 0.0
        pad = ground(plan["pad"])
        height = _number(o, "height_km", {"earth": 150, "moon": 15, "mars": 120}[pad.world], 2000, "The height of the orbit (km)", {"earth": 200.0, "moon": 60.0, "mars": 250.0}[pad.world])
        assert height
        inclination = _number(o, "inclination", 0, 180, "The inclination (degrees)")
        way = next((s for s in steps if s.get("do") != "cast"), {})
        if inclination is None and pad.world == "earth" and way.get("do") in ("leave", "around"):
            target = str(way.get("world") or "moon")
            points = lean(p.sky, target, 0.0, float(way.get("days") or DAYS.get(target, 3))) if target in DAYS else 0.0
            if abs(points) + 0.8 > abs(pad.latitude):
                inclination = round(abs(points) + 1.2, 1)
                p.out.notes.append(f"The orbit is inclined {inclination:.1f}°, more than a launch due east gives: the way to {NAMES[target]} points {abs(points):.1f}° {'north' if points > 0 else 'south'} of the equator, and an orbit inclined less never points there.")
        if inclination is None and pad.world == "earth" and (only := plan["pad"].get("only")):
            inclination = float(only[0])
            p.out.notes.append(f"The orbit is inclined {inclination:.1f}°: from this site rockets may leave in a few directions only, and this is the one nearest to due east.")
        if inclination is None and pad.world == "earth" and (side := sideways(pad.latitude, plan["pad"].get("lanes") or [])):
            inclination = side[0]
            p.out.notes.append(f"The orbit is inclined {inclination:.1f}°: due east is not allowed from this site, and this is the nearest direction that is.")
        high = _number(o, "high_km", 150, 40e3, "The highest point of the first orbit (km)")
        sold = inclination is not None and any(a <= inclination <= b for a, b in plan["pad"].get("sold") or [])  # what an operator offers from here lies outside the old limit
        pad = replace(pad, lanes=() if sold else tuple((float(a), float(b)) for a, b in plan["pad"].get("lanes") or []))
        goal = Goal(height * 1000, inclination, (sold or southward(pad, height * 1000, inclination)) if o.get("south") is None else bool(o["south"]), apoapsis=high * 1000 if high and high > height + 1 else None)
        back = returning(v, plan["rocket"].get("back") or [], pad)
        fault = plan["rocket"].get("fault")
        blows, day = plan.get("wind"), None
        if blows:
            if fault:
                raise CortexaError("A failure and the wind cannot be tested in the same flight.")
            if pad.world != "earth" or not wind.site(blows.get("site")):
                raise CortexaError("For this place no soundings of weather balloons are at hand.")
            if blows["day"] != "usual" and blows["day"] not in wind.DAYS:
                raise CortexaError("That wind is not known.")
            pad = replace(pad, wind=wind.usual(blows["site"]))
            day = wind.day(blows["site"], blows["day"]) if blows["day"] != "usual" else pad.wind
        if fault and back:
            raise CortexaError("A failure and the return of a stage cannot be tested in the same flight.")
        if fault:
            i, share = int(fault.get("stage", 0)), float(fault.get("share", 0.5))
            failing = _fail(v, i, share)
            if v.stages[i].engines == 1:  # the flight as planned, until its only engine stops
                p.launch(v, pad, parts, goal)
                _stops(p, i, share)
            else:
                p.launch(failing, pad, parts, goal, ship=ship)
                p.out.notes.append("The steering is worked out with the failure known beforehand. A real rocket can only react when it happens and reaches a little less.")
        else:
            p.launch(v, pad, parts, goal, ship=ship, back=back, day=day, made=plan["rocket"].get("made"))
        p.out.notes += [n for n in v.notes if n not in p.out.notes]
        entry = plan["rocket"].get("entry") or {}
        if entry.get("stages") and p.stack and p.stack[0].from_rocket:
            p.stack[0].boils = aboard.S_IVB if entry["id"] == "saturn-v" else aboard.BOILS.get(str(entry["stages"][-1].get("propellants")), 0.0)
    reached = 0
    if p.out.ok:
        try:
            ill = plan.get("ill")
            for k, s in enumerate(steps):
                p.ill = ill if ill and int(ill["step"]) == k else None
                if p.ill:
                    broken.before(p, s, p.ill)
                step(p, s, plan)
                reached += 1
        except broken.Broke as e:
            p.out.ok, p.out.why, p.out.kind = False, e.message, e.how
        except (CortexaError, NoData) as e:
            p.out.ok, p.out.why, p.out.kind = False, e.message, "short" if isinstance(e, Short) else "limit"
            if isinstance(e, Short):
                p.out.marks["short"] = {"part": e.part, "need_kg": round(e.need, 1), "have_kg": round(max(e.have, 0.0), 1), "speed_ms": round(e.speed, 1)}
    tick(0.95, "Writing it down")
    finish(p.out)
    return tell(p, start, plan, reached)


def _stands(p: Pilot, site: dict[str, Any], plan: dict[str, Any]) -> None:
    """Does what has landed stay upright, and how many stones lie there?"""
    if not p.ground or p.ground.world == "earth" or not p.stack:
        return
    size = (plan.get("sizes") or {}).get(p.stack[0].model.split(".")[0])
    down = next((float(e.get("speed") or 1.0) for e in reversed(p.out.events) if e["kind"] == "landed"), 1.0)
    told = size and standing.tell(p.ground.world, size, site.get("slope"), down)
    if not told:
        return
    p.out.marks["standing"] = told | {"over_m": site.get("over_m")}
    if told.get("stands") is False:
        p.out.notes.append(f"The ground slopes {told['slope']:.0f}° at the landing place. By its size {told['name']} falls over from about {told['falls_at']:.0f}° on. The real height of its centre of mass is not published.")


def step(p: Pilot, s: dict[str, Any], plan: dict[str, Any] | None = None) -> None:
    """One step of the plan."""
    if p.fresh is None:
        p.boil()
    do, site = s.get("do"), ground(s["site"]) if s.get("site") else None
    high = _number(s, "high_km", 50, 100e3, "The far side of the orbit (km)")
    height = _number(s, "height_km", 15, 40e3, "The height (km)")
    far = high * 1000 if high else None
    if do == "cast":
        p.cast([str(x) for x in s["parts"]])
    elif do == "leave":
        world = str(s["world"])
        if world not in DAYS:
            raise CortexaError("From the Earth the ways lead to the Moon and to Mars.")
        days = _number(s, "days", 1.8 if world == "moon" else 100, 6 if world == "moon" else 420, "The length of the way (days)", DAYS[world])
        assert days
        p.leave(world, days=days, height=(height or 0) * 1000, inclination=_number(s, "inclination", 0, 180, "The inclination (degrees)", 90.0) or 0.0, site=site,
                straight_down=bool(s.get("straight")), stay=not s.get("pass"), high=far, to=str(s.get("to") or ""))
    elif do == "around":
        p.around(height=(height or 100.0) * 1000)
        if s.get("land", True):
            p.land()
    elif do == "stop":
        p.stop(height=height * 1000 if height else None, high=far)
    elif do == "halo":
        if p.world == "earth":
            p.world_needs("earth")
            cislunar.arrive(p, days=_number(s, "days", 3.0, 6.0, "The length of the way (days)", 4.0) or 4.0, to=str(s.get("to") or ""))
        else:
            cislunar.rise(p)
    elif do == "lower":
        cislunar.lower(p, height=(height or 100.0) * 1000, site=site)
    elif do == "rest":
        p.rest((_number(s, "hours", 0, 1000 * 24, "The stay (hours)", 0.0) or 0.0) * 3600)
    elif do == "under":
        p.under(str(s["name"]))
    elif do == "fill":
        if len(s.get("parts") or []) != 1 or not s.get("into"):
            raise CortexaError("Name the part that gives propellant and the part that receives it.")
        p.fill(str(s["parts"][0]), str(s["into"]), kg=_number(s, "kg", 1, 6e6, "The propellant (kg)"), keep=_number(s, "keep_kg", 0, 6e6, "What the giver keeps (kg)", 0.0) or 0.0,
               times=int(_number(s, "times", 1, 60, "The number of tankers", 1) or 1))
    elif do == "turn":
        p.turn([str(x) for x in s["parts"]])
    elif do == "split":
        p.split([str(x) for x in s["parts"]], str(s.get("keep") or "Ship in orbit"))
    elif do == "land":
        if site is None and p.goal is None:
            raise CortexaError("Choose a landing place.")
        p.land(site, storm=bool(s.get("storm")))
        _stands(p, s.get("site") or {}, plan or {})
    elif do == "up":
        p.up(to=str(s.get("to") or ""), height=height * 1000 if height else None)
    elif do == "meet":
        p.meet(str(s["name"]), patience=(_number(s, "patience_h", 0, 240, "The longest wait (hours)", 0.0) or 0.0) * 3600,
               closing=_number(s, "touch_ms", 0.005, 1.5, "The speed of the first touch (m/s)"), blind=_number(s, "blind_m", 0, 3, "The error of the sensors (m)"))
    elif do == "join":
        p.join(str(s["name"]))
    elif do == "raise":  # another height for the orbit, by two burns
        assert height
        base = SHAPE[p.world][0]
        up = height * 1000 > p.orbit()["high_m"]
        p.move(base + height * 1000, "Changing the height of the orbit", at="lowest" if up else "highest", after=60.0)
        p.move(base + height * 1000, "Rounding off the orbit", at="highest" if up else "lowest", after=60.0)
    elif do == "home":
        days = _number(s, "days", 2.0, 420, "The length of the way (days)")
        if p.world == "mars":
            wait, days = window(p, days)
            if wait > 0:
                p.rest(wait)
        p.home(days=days or 3.0, site=site)
        if s.get("land", True):
            p.land()
    else:
        raise CortexaError(f"“{do}” is not a step Cortexa knows.")


def window(p: Pilot, days: float | None) -> tuple[float, float]:
    """How long to wait at Mars for the cheapest way home, and how long that takes."""
    sun, last = gm("sun"), float(p.sky.at[-1]) - 5 * DAY
    leave = np.arange(p.t + 2 * DAY, last - 130 * DAY, 10 * DAY)
    flights = np.array([days]) if days else np.arange(130.0, 400.0, 10.0)
    if not len(leave):
        raise CortexaError("No way home begins within the time that is calculated.")
    best: tuple[float, float, float] | None = None
    for t in leave:
        a = p.sky.state("mars", "sun", float(t))
        d = flights[t + flights * DAY < last]
        if not len(d):
            continue
        b = np.array([p.sky.state("earth", "sun", float(t + x * DAY)) for x in d])
        v1, v2 = orbits.lambert(sun, np.repeat(a[None, :3], len(d), 0), b[:, :3], d * DAY)
        out, back = np.linalg.norm(v1 - a[3:], axis=1), np.linalg.norm(v2 - b[:, 3:], axis=1)
        entry = np.sqrt(back**2 + 2 * gm("earth") / 6.5e6)
        cost = np.where(np.isfinite(out) & (entry < GOOD_HOME), out, np.inf)
        k = int(np.argmin(cost))
        if np.isfinite(cost[k]) and (best is None or cost[k] < best[0]):
            best = float(cost[k]), float(t), float(d[k])
    if best is None:
        raise CortexaError("Within three years no way home arrives slowly enough for a capsule.")
    return best[1] - p.t - 0.5 * DAY, best[2]


# -- telling it -------------------------------------------------------------------------------------------------------------------------

def tell(p: Pilot, start: float, plan: dict[str, Any], reached: int) -> dict[str, Any]:
    o, c = p.out, p.out.climb
    out: dict[str, Any] = {
        "version": 2, "ok": o.ok, "why": o.why, "kind": o.kind, "steps_done": reached, "lift_off_et": start + o.lift_off, "lift_off_s": o.lift_off,
        "stretches": o.stretches, "events": o.events, "ledger": o.ledger, "notes": o.notes, "marks": o.marks, "assumed": ASSUMED, "limits": LIMITS,
    }
    if o.rocket:
        v = o.rocket
        out["rocket"] = {"name": v.name, "mass_kg": round(v.mass), "payload_kg": round(v.payload, 1), "fairing_kg": round(v.fairing), "basis": v.basis,
                         "ideal_ms": round(_ideal(v), 0), "push": round(sum(s.thrust_sea * s.count for s in v.stages if s.role in ("booster", "core")) / (v.mass * 9.80665), 3)}
    if c is not None and c.series:
        assert o.rocket and o.pad
        out["climb"] = _climb(p, o)
        out["stretches"] = [out["climb"].pop("stretch"), *o.stretches]
        said: list[dict[str, Any]] = []
        if o.pad.wind is not None and plan.get("wind"):
            out["marks"]["wind"] = _wind(c, o, plan["wind"])
            m = out["marks"]["wind"]
            if (plan.get("rocket") or {}).get("entry") and not plan["rocket"].get("without"):
                out["marks"] |= _held(c, o, plan)
            if m["beyond"] > 2:
                out["notes"].append(f"The load of the wind reaches {m['load_lag'] / 1000:,.0f} kPa·°. {m['beyond']} of {m['of']} rockets whose makers state a breaking load might break under it. A launch team would wait for another day.")
            if m["day"] != "usual":
                said.append({"t": m["at_s"], "kind": "wind", "what": f"The wind presses hardest from the side: {m['speed']:.0f} m/s at {m['at_m'] / 1000:.1f} km. The air meets the rocket {m['angle']:.1f}° off its axis."})
        if o.homes:
            by = {int(w["stage"]): str(w.get("by") or "legs") for w in plan["rocket"].get("back") or []}
            counted: dict[int, int] = {}
            told = []
            for h in o.homes:
                i = h.plan.stage
                n = counted[i] = counted.get(i, -1) + 1
                name = o.rocket.stages[i].name + (f" {n + 1}" if o.rocket.stages[i].count > 1 else "")
                a, b = recover.told(h, name, by[i], n)
                told.append(a)
                said += b
            out["climb"]["dropped"] = [*told, *(x for x in out["climb"]["dropped"] if x["part"] not in counted)]
            out["marks"]["homes"] = [x["home"] for x in told]
        if o.pad.world == "earth" and c.table:
            out["sound"] = sound.tell(c, o.rocket, out["climb"]["dropped"], wind.day(w["site"], w["day"]) if (w := plan.get("wind")) and o.pad.wind is not None and w["day"] != "usual" else o.pad.wind)
        if c.x is not None and c.problem.lane and abs(c.x[8]) > math.radians(1.0):
            out["marks"]["turn"] = {"from_deg": round(math.degrees(c.x[1]) % 360, 1), "by_deg": round(math.degrees(c.x[8]), 1), "wanted_deg": round(math.degrees(c.problem.azimuth()) % 360, 1), "at_s": round(c.problem.steer, 1)}
            said.append({"t": round(c.problem.steer, 1), "kind": "turn", "what": f"The rocket turns {abs(math.degrees(c.x[8])):.0f}° to the {'right' if c.x[8] > 0 else 'left'}: this site may not be left straight towards this orbit."})
        out["events"] = sorted([*_climb_events(c.events, any(x.get("tower_kg") for x in plan.get("craft") or [])), *said, *o.events], key=lambda e: e["t"])
    if c is not None and c.throttled and c.series:
        a, b, share = c.throttled
        out["events"] = sorted([*out["events"], {"t": round(a, 1), "kind": "throttle", "what": f"The engines run at {share * 100:.0f} percent until T+{b:.0f} s: the air presses hardest here."}], key=lambda e: e["t"])
    out["left"] = {k: _keep(x) for k, x in p.left().items()} if o.ok or o.stretches else {}
    out["others"] = [_other(x, o.lift_off) for x in o.others]
    out["parts"] = [{**q.as_dict(), "left_kg": round(q.left, 1), "from_rocket": q.from_rocket} for q in p.stack]
    out["turn"] = p.sky.turn(FRAMES[o.pad.world], o.lift_off).tolist() if o.pad else None
    if (plan.get("rocket") or {}).get("made") is not None and o.planned is not None and o.planned.series:
        out["planned"] = built.series(o.planned)
        for e in out["events"]:  # what the instruments show, not why
            if e["kind"] == "engine out":
                e["what"] = "Less thrust than planned."
            elif e["kind"] == "lost":
                e["what"] = "All signals end." if o.kind in GONE else "It falls back."
    if c is not None and c.series and o.pad and o.pad.world == "earth" and plan.get("safety"):
        out["fall"] = _fall(o.planned if (plan.get("rocket") or {}).get("made") is not None and o.planned is not None and o.planned.series else c, o)
    if o.stretches or c is not None:
        out["orbit"] = _ring(p)
    if plan.get("stations") and out["stretches"]:
        out["signal"] = signal.hear(p.sky, o.lift_off, out["stretches"], plan["stations"])
    if plan.get("people"):
        out["aboard"] = aboard.tell(out["stretches"], int(plan["people"]["crew"]), plan["people"], _docked(o.events, out["stretches"], plan["people"].get("stations") or []))
    out["took_s"] = round(max((s["t"][-1] for s in out["stretches"]), default=0.0), 1)
    return out


def _fall(c: Any, o: Voyage) -> dict[str, Any]:
    """Where the rocket would come down at every second of the planned climb, and where its spent stages do."""
    assert o.rocket and c.table
    pieces, t = c.table.pieces, c.series["t"]
    stage = [int(next((q.stage for q in pieces if x < q.end - 1e-6), pieces[-1].stage)) for x in t]
    track = falling.track(c.series, stage, "earth")
    drops, homes = [], {h.plan.stage for h in o.homes}
    for e in c.events:
        if e["kind"] not in ("dropped", "boosters off") or e["stage"] is None or e["stage"] in homes:
            continue
        r, v = (np.array([[np.interp(e["t"], t, c.series[k][:, i]) for i in range(3)]]) for k in ("r", "v"))
        lat, lon, left = falling.point(r, v, np.array([e["t"]]))
        s = o.rocket.stages[e["stage"]]
        if np.isfinite(lat[0]):
            drops += [{"name": s.name, "dry_kg": round(s.dry), "lat": round(float(lat[0]), 3), "lon": round(float(lon[0]), 3), "t": round(e["t"] + float(left[0])), "speed": round(float(np.linalg.norm(v[0] - np.cross([0, 0, SPIN["earth"]], r[0]))))} for _ in range(s.count)]
    every = max(1, len(t) // 150)
    return {"track": track, "drops": drops, "way": {"t": np.round(t[::every], 2).tolist(), "r": np.round(c.series["r"][::every], 0).tolist(), "end": [c.series["r"][-1].tolist(), c.series["v"][-1].tolist()] if c.ok else None, "lift_off": o.lift_off}}


def _docked(events: list[dict[str, Any]], stretches: list[dict[str, Any]], stations: list[str]) -> float:
    """How long the craft hung on a station that feeds its crew."""
    total, since = 0.0, None
    for e in events:
        if e["kind"] == "docked" and since is None and e.get("name") in stations:
            since = e["t"]
        elif e["kind"] == "split" and since is not None:
            total, since = total + e["t"] - since, None
    return total + (stretches[-1]["t"][-1] - since if since is not None and stretches else 0.0)


def _ideal(v: Vehicle) -> float:
    m, total = v.mass, 0.0
    boosters = [s for s in v.stages if s.role == "booster"]
    for s in v.stages:
        burnt = s.usable * s.count
        if s.role == "booster":
            continue
        with_ = boosters if s.role == "core" else []
        burnt += sum(b.usable * b.count for b in with_)
        flow = (s.flow * s.count * s.usable + sum(b.flow * b.count * b.usable for b in with_)) or 1.0
        isp = (s.isp * s.flow * s.count * s.usable + sum(b.isp * b.flow * b.count * b.usable for b in with_)) / flow
        total += isp * 9.80665 * math.log(m / (m - burnt))
        m -= burnt + (s.dry + s.kept) * s.count + sum((b.dry + b.kept) * b.count for b in with_)
        boosters = []
    return total


def _keep(x: dict[str, Any]) -> dict[str, Any]:
    out = {"world": x["world"], "parts": [{**q.as_dict(), "propellant_kg": round(max(q.left, 0.0), 2), "dry_kg": round(q.dry, 2)} for q in x["parts"]]}
    if x.get("ground"):
        g = x["ground"]
        return out | {"ground": {"latitude": g.latitude, "longitude": g.longitude, "height": g.height}}
    return out | {"fixed": x["fixed"], "orbit": x["orbit"]} | ({"halo": True} if x.get("halo") else {})


def _other(x: dict[str, Any], lift_off: float) -> dict[str, Any]:
    """The path of a craft that waited, while the other came to it."""
    leg = x["leg"]
    end = float(leg.times[-1])
    begin = max(float(leg.times[0]), end - 2 * DAY)
    t = np.linspace(begin, end, 1200)
    s = np.array([leg.solution(float(u))[:6] for u in t])
    if x.get("fine"):  # beside the approaching ship: at the same moments as its own path, so that both are drawn exactly beside each other
        t, s = np.concatenate([t[:-1], x["fine"][0]]), np.vstack([s[:-1], x["fine"][1]])
    return {"name": x["name"], "world": x["world"], "t": np.round(t - lift_off, 4).tolist(), "path": np.round(s[:, :3], 3).tolist(), "v": np.round(s[:, 3:], 5).tolist()} | {k: x[k] for k in ("touch", "turned") if k in x}


def _ring(p: Pilot) -> dict[str, Any] | None:
    """One turn of the orbit in which the craft is left, for the picture."""
    if p.ground or not p.stack:
        return None
    o = p.orbit()
    if o["high_m"] < 0 or o["low_m"] < 0:
        return None
    ring = orbits.kepler(gm(p.world), p.state[:3], p.state[3:], np.linspace(0, o["period_s"], 181)[:-1])
    return {**o, "world": p.world, "path": np.round(ring, 1).tolist()}


SAID = {"lost": "falls back", "lit": "lights", "burnt out": "has burnt out", "dropped": "has burnt out and is let go", "boosters off": "The boosters are let go", "fairing off": "The fairing is let go",
        "engine out": "one engine stops: the failure chosen for this test"}


def _climb_events(events: list[dict[str, Any]], tower: bool = False) -> list[dict[str, Any]]:
    out = [{"t": 0.0, "kind": "lift_off", "what": "Lift-off."}]
    for e in events:
        if e["kind"] == "fairing kept" or e["kind"] == "lit" and e["t"] == 0 or e["kind"] == "burnt out" and any(x["kind"] == "dropped" and x["stage"] == e["stage"] for x in events):
            continue
        w = "The escape tower is let go: the air no longer matters" if tower and e["kind"] == "fairing off" else SAID.get(e["kind"], e["kind"])
        what = f"{w}." if e["kind"] in ("boosters off", "fairing off") else f"{e['name']}: {w}." if e["kind"] == "engine out" else f"{e['name']} {w}."
        out.append({"t": e["t"], "kind": e["kind"], "what": what, "stage": e["stage"], "mass_kg": round(e["mass_kg"]), "dropped_kg": round(e["dropped_kg"])})
    return out


SWINGING = {"saturn-v": 0.8, "starship-v3": 13 / 33}  # part of the thrust that can be swung: the engine in the middle of the Saturn V stood fast, as the outer 20 of Starship do


def _held(c: Any, o: Voyage, plan: dict[str, Any]) -> dict[str, Any]:
    """How far the engines swing to hold the rocket in the wind of the day, what a gust adds, and how it passes its towers."""
    v, entry_, s = o.rocket, plan["rocket"]["entry"], c.series
    assert v
    craft = plan.get("craft") or []
    fairing = bool(plan.get("fairing", not any(p.get("shell") == "capsule" for p in craft)))
    b = balance.read(entry_) if fairing or not craft else balance.read(entry_, load=sum(1.3 * float(p.get("diameter_m") or 3.0) for p in craft), wide=max(float(p.get("diameter_m") or 3.0) for p in craft))
    first = next((e["t"] for e in c.events if e["kind"] in ("dropped", "boosters off", "burnt out")), float(s["t"][-1]))
    n = int(np.searchsorted(s["t"], first - 0.5))
    t, q, air = s["t"][:n], s["q"][:n], np.maximum(s["air_speed"][:n], 1.0)
    dense = q > 3000
    lag = np.where(dense, wind.LAG, 0.0)
    slant = np.where(dense, s["slant"][:n], 0.0) + lag
    gust = np.degrees(np.arctan2(balance.gust(s["height"][:n]), air)) * dense
    share = SWINGING.get(v.entry, 1.0)
    steady, struck = (balance.swing(v, b, t, s["mass"][:n], s["thrust"][:n], q, x, share=share) for x in (slant, slant + gust))
    i, j = int(np.argmax(np.abs(steady))), int(np.argmax(np.abs(struck)))
    main = next((x for x in entry_["stages"] if x["role"] == "core"), entry_["stages"][0])
    limit = ((((plan["rocket"].get("engines") or {}).get(str(main.get("engine"))) or {}).get("figures") or {}).get("swing_deg") or {})
    load = float((q * (slant + gust)).max())
    out: dict[str, Any] = {"swing": {"greatest": round(abs(float(steady[i])), 2), "at_s": round(float(t[i]), 1), "gust": round(abs(float(struck[j])), 2), "gust_at_s": round(float(t[j]), 1), "gust_ms": round(float(balance.gust(np.array([5e3]))[0]), 1),
                                     "gust_load": round(load), "gust_beyond": wind.beyond(load), "of": len(wind.BREAKS), "limit": limit.get("value"), "limit_basis": limit.get("basis"), "engine": main.get("engine"),
                                     "t": np.round(t[::4], 1).tolist(), "deg": np.round(np.abs(steady[::4]), 3).tolist(), "deg_gust": np.round(np.abs(struck[::4]), 3).tolist()}}
    works_ = (plan.get("pad") or {}).get("works") or []
    low = o.pad.height if o.pad else 0.0
    east, north = (float(x[0]) for x in c.problem.wind.at(np.array([low + 10.0])))
    stands = max((float(w["h"]) for w in works_ if w["kind"] in ("table", "platform")), default=3.0)
    lean = None
    tower = next((w for w in works_ if w["kind"] == "tower"), None)
    if v.entry == "saturn-v" and tower:  # it leaned 1.25 degrees away from its tower
        far = math.hypot(tower["e"], tower["n"])
        lean = (-1.25 * tower["e"] / far, -1.25 * tower["n"] / far, 1.7, 9.7)
    runs = [balance.rise(v, b, east, north, gusty=g, lean=lean, share=share) for g in (1.0, 1.5)]
    towers = [w for w in works_ if w["kind"] in ("tower", "mast")]
    k = [int(min(np.searchsorted(r.height, 100.0), len(r.t) - 1)) for r in runs]
    out["liftoff"] = {"wind": round(math.hypot(east, north), 1), "from_deg": round(math.degrees(math.atan2(-east, -north)) % 360), "aside_m": round(float(np.linalg.norm(runs[0].aside[k[0]])), 1), "aside_gusty_m": round(float(np.linalg.norm(runs[1].aside[k[1]])), 1),
                      "at_100_s": round(float(runs[0].t[k[0]]), 1), "lean": lean is not None, "stands": round(stands, 1), "towers": [{**x, "gusty": y["least"], "basis": w.get("basis", "estimate")} for x, y, w in zip(balance.clearance(runs[0], b, towers, stands), balance.clearance(runs[1], b, towers, stands), towers, strict=True)]}
    return out


def _wind(c: Any, o: Voyage, chosen: dict[str, Any]) -> dict[str, Any]:
    """What the wind did to this climb, and what it was like, by height."""
    assert o.pad and o.pad.wind
    day = c.problem.wind
    at, high = c.loaded_at
    grid = wind.SHOWN
    (e, n), (ue, un) = day.at(grid), o.pad.wind.at(grid)
    here = day.at(np.array([high]))
    about = wind.site(chosen["site"]) or {}
    beyond = wind.beyond(c.pressed)
    return {"day": chosen["day"], "name": day.name, "station": about.get("station"), "km": about.get("km"), "soundings": about.get("soundings"), "years": [about.get("from"), about.get("to")],
            "date": (about.get("days") or {}).get(chosen["day"], {}).get("date"), "source": about.get("source"), "url": about.get("url"),
            "at_s": round(at, 1), "at_m": round(high), "speed": round(float(math.hypot(here[0][0], here[1][0])), 1), "angle": round(float(np.interp(at, c.series["t"], c.series["slant"])), 2), "greatest_angle": round(c.slant, 2),
            "load": round(c.load), "load_lag": round(c.pressed), "beyond": beyond, "of": len(wind.BREAKS), "least_break": round(min(x[0] for x in wind.BREAKS) * wind.PSF), "drift_m": round(c.drift),
            "gain_kg": round(c.margin_kg - o.planned.margin_kg) if o.planned is not None else 0,
            "profile": {"height": grid.tolist(), "east": np.round(e, 1).tolist(), "north": np.round(n, 1).tolist(), "usual_east": np.round(ue, 1).tolist(), "usual_north": np.round(un, 1).tolist()}}


def _climb(p: Pilot, o: Voyage) -> dict[str, Any]:
    c, v, pad = o.climb, o.rocket, o.pad
    assert c and v and pad and c.table
    s, spin = c.series, SPIN[pad.world]
    t = s["t"]
    angle = -spin * t

    def fixed(r: np.ndarray, a: np.ndarray) -> np.ndarray:
        return np.stack([r[:, 0] * np.cos(a) - r[:, 1] * np.sin(a), r[:, 0] * np.sin(a) + r[:, 1] * np.cos(a), r[:, 2]], 1)

    pieces = c.table.pieces
    stage = np.array([next((q.stage for q in pieces if x < q.end - 1e-6), pieces[-1].stage) for x in t])
    off = {e["kind"]: e["t"] for e in c.events}
    peak = int(s["q"].argmax())
    path = fixed(s["r"], angle)
    over = fixed(s["v"] - np.stack([-spin * s["r"][:, 1], spin * s["r"][:, 0], 0 * t], 1), angle)  # over the turning ground, as the path is told
    shape = {
        "world": pad.world, "frame": "fixed", "kind": "climb", "name": "Climb", "t": np.round(t, 4).tolist(), "path": np.round(path, 1).tolist(), "v": np.round(over, 3).tolist(), "speed": np.round(s["speed"], 1).tolist(),
        "air_speed": np.round(s["air_speed"], 1).tolist(), "height": np.round(s["height"], 1).tolist(), "q": np.round(s["q"], 0).tolist(), "g": np.round(s["g"], 3).tolist(),
        "pitch": np.round(s["pitch"], 2).tolist(), "nose": np.round(fixed(s["nose"], angle), 4).tolist(), "push": np.round(s["thrust"] / max(float(s["thrust"].max()), 1.0), 3).tolist(),
        "mass": np.round(s["mass"], 0).tolist(), "stage": stage.tolist()} | ({"slant": np.round(s["slant"], 2).tolist()} if pad.wind is not None else {})
    way = fixed(s["r"][-1:], angle[-1:])[0]
    down = math.acos(max(-1.0, min(1.0, float(way @ path[0]) / float(np.linalg.norm(way) * np.linalg.norm(path[0])))))
    return {
        "stretch": shape, "seconds": round(c.end, 1), "margin_kg": round(c.margin_kg, 0), "margin_ms": round(c.margin_ms, 1), "peak_q": round(c.peak_q), "peak_q_s": round(float(t[peak]), 1), "peak_g": round(c.peak_g, 2),
        "inclination_deg": round(c.inclination, 2), "losses": {k: round(x, 1) for k, x in c.losses.items()}, "downrange_m": round(down * SHAPE[pad.world][0]),
        "boosters_off_s": off.get("boosters off"), "nose_off_s": off.get("fairing off"), "dropped": _falling(c, v, pad), "second_ms": round(c.second, 1)}


def _falling(c: Any, v: Vehicle, pad: Pad) -> list[dict[str, Any]]:
    """Where each spent stage and the fairing go once they are let go: tumbling bodies with drag, until they come down."""
    s, g, spin = c.series, gm(pad.world), SPIN[pad.world]
    a, b = SHAPE[pad.world]
    air = Air(pad.world)
    out = []
    for e in c.events:
        if e["kind"] not in ("dropped", "boosters off", "fairing off", "lost"):
            continue
        r, w = (np.array([np.interp(e["t"], s["t"], s[k][:, i]) for i in range(3)]) for k in ("r", "v"))
        st = v.stages[e["stage"]] if e["stage"] is not None else None
        if e["kind"] == "lost":
            area, mass = 1.1 * v.diameter**2 * 2.0, float(e["mass_kg"])
        elif st is None:
            area, mass = v.diameter**2 * 0.8, max(v.fairing / 2, 1.0)
        else:
            alone = max(st.dry + st.kept, 1.0)
            area, mass = 1.1 * v.diameter**2 * 2.0 * (0.4 if st.role == "booster" else 1.0), alone
        t, times, points, down = 0.0, [], [], False
        while t < 1500:
            turn = -spin * (e["t"] + t)
            points.append([r[0] * math.cos(turn) - r[1] * math.sin(turn), r[0] * math.sin(turn) + r[1] * math.cos(turn), r[2]])
            times.append(t)
            if down:
                break
            far = min(4.0, 1.0 + t / 60)
            n = max(2, math.ceil(far / 0.5))
            dt = far / n
            for _ in range(n):
                d = math.sqrt(float(r @ r))
                sea = a * b / math.sqrt(b * b * (r[0] ** 2 + r[1] ** 2) + a * a * r[2] ** 2) * d if d else a
                h = d - sea
                rho = float(air.at(np.array([h]))[0][0]) if air.top else 0.0
                rel = w - np.array([-spin * r[1], spin * r[0], 0.0])
                u = math.sqrt(float(rel @ rel))
                w = w + (-g / d**3 * r - min(0.5 * rho * u * area / mass, 0.9 / dt) * rel) * dt
                r = r + w * dt
                t += dt
                if h <= pad.height:
                    down = True
                    break
        out.append({"part": "fairing" if st is None else e["stage"], "booster": bool(st and st.role == "booster"), "all": e["kind"] == "lost", "t0": e["t"], "t": np.round(times, 2).tolist(), "path": np.round(points, 1).tolist(), "lands": down})
    return out


def beyond_makers(plan: dict[str, Any]) -> str:
    """A load above what the makers state for a low orbit. That figure is often one of strength, which no calculation here knows."""
    r = plan.get("rocket") or {}
    figures = (r.get("entry") or {}).get("figures", {})
    most = ((figures.get("payload_leo_reused_kg") if r.get("back") else None) or figures.get("payload_leo_kg") or {}).get("value")
    if not most or r.get("ship") or plan.get("resume") or (plan.get("pad") or {}).get("world") != "earth":
        return ""
    load = sum(float(c.get("dry_kg") or 0) + float(c.get("propellant_kg") or 0) for c in plan.get("craft") or []) or float(plan.get("payload_kg") or 0)
    return f"{r['entry']['name']} carries {load:,.0f} kg here; its makers state at most {most:,.0f} kg to a low orbit. The propellant would do, but whether the rocket bears the load nobody outside knows." if load > 1.02 * most else ""


GONE = ("burst", "silent", "control", "buckled")  # nothing is left of the rocket


def summary(f: dict[str, Any], plan: dict[str, Any]) -> tuple[str, str]:
    """The outcome class and one sentence."""
    name = NAMES.get
    if not f["ok"]:
        done = f["steps_done"]
        where = "" if not (plan.get("steps") and done) else f"After {done} of {len(plan['steps'])} steps: "
        gone = f["kind"] in GONE or f["kind"] in broken.GONE
        crew = gone and (plan.get("people") or {}).get("crew")
        return ("crew_lost" if crew else "destroyed" if gone else "not_converged" if f["kind"] == "path" else "exceeds_limit"), where + (f["why"] or "The flight could not be completed.")
    w = f["marks"].get("wind")
    if w and w["beyond"] == w["of"]:
        return "exceeds_limit", f"The wind loads the rocket with {w['load_lag'] / 1000:,.0f} kPa·°: every one of the {w['of']} rockets whose makers state a breaking load might break under it."
    if too := beyond_makers(plan):
        return "exceeds_limit", too
    left = f["left"].get("")
    if left and left.get("ground"):
        g = left["ground"]
        return "within_limits", f"Lands on {name(left['world'])} at {abs(g['latitude']):.3f}° {'north' if g['latitude'] >= 0 else 'south'}, {abs(g['longitude']):.3f}° {'east' if g['longitude'] >= 0 else 'west'}."
    if left and left.get("orbit"):
        o = left["orbit"]
        up = f" The thin air there leaves it up for {decay.words(decay.stays(o, left['parts']))}." if left["world"] == "earth" and o["low_m"] < 1000e3 else ""
        return "within_limits", f"In orbit around {name(left['world'])}, {o['low_m'] / 1000:,.0f} × {o['high_m'] / 1000:,.0f} km, inclined {o['inclination_deg']:.1f}°.{up}"
    return "within_limits", "The flight is complete."


def headline(f: dict[str, Any]) -> dict[str, Any]:
    """The figures that are compared from flight to flight."""
    out: dict[str, Any] = {}
    if r := f.get("rocket"):
        out |= {"liftoff_mass": r["mass_kg"], "payload_kg": r["payload_kg"], "ideal_speed": r["ideal_ms"], "thrust_to_weight": r["push"]}
    if c := f.get("climb"):
        out |= {"margin": c["margin_ms"], "propellant_left": c["margin_kg"], "max_q": c["peak_q"], "max_g": c["peak_g"], "climb_s": c["seconds"], **{f"loss_{k}": v for k, v in c["losses"].items() if k != "ideal"}}
    if f["ledger"]:
        out |= {"burns": len(f["ledger"]), "burnt_speed": round(sum(x["speed_ms"] for x in f["ledger"]), 1), "burnt_kg": round(sum(x["burnt_kg"] for x in f["ledger"]), 1)}
    if e := f["marks"].get("entry"):
        out |= {"entry_speed": e["speed_ms"], "entry_slope": e["slope_deg"], "entry_g": e["peak_g"]}
    if p := f["marks"].get("landing"):
        out |= {k: v for k, v in (("touch_speed", p.get("speed_ms")), ("miss", p.get("miss_m")), ("landing_spare", p.get("spare_kg"))) if v is not None}
    out["took_s"] = f["took_s"]
    return {k: v for k, v in out.items() if not isinstance(v, float) or math.isfinite(v)}
