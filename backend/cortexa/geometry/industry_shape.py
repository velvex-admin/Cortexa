"""Shapes of the real rockets, ships and landers, drawn from their published lengths and widths (D-80).

Length, width, number of engines and number of boosters are the published ones. Everything finer (nozzles, tanks, wings, legs, how the length of a ship is shared among its parts)
is drawn to look right and is illustrative. No logos, no lettering.

Features are named after what they belong to, so that a flight can let them go:  stage0_ stage1_ (the index in the register, boosters included), nose_, wing_ (folded until free of the rocket),
leg_ (folded until free of the rocket), tower_ (escape tower), body_ (all the rest of a craft).
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.industry.craft import parts as craft_parts
from cortexa.rocketry import rockets

from .recipe import resolve
from .rocket_shape import _body, _Pen, _ring

DENSE = {"solid": 1700.0, "lox/lh2": 360.0, "lox/rp1": 1020.0, "lox/ch4": 830.0, "nto/udmh": 1180.0}
SEA, HIGH = {"solid": 1.15, "lox/lh2": 1.5, "lox/rp1": 0.95, "lox/ch4": 0.85, "nto/udmh": 0.95}, 3.1  # width of a nozzle in metres for a million newtons: at sea level by propellant, and above the air
COATS = {"soyuz": ("grey", "orange"), "angara-a5": ("white", "grey"), "sls": ("orange", "white"), "starship": ("brushed", "black"), "electron": ("black", "white"), "firefly": ("black", "white"), "atlas": ("copper", "white"),
         "vulcan": ("white", "copper"), "lvm3": ("white", "grey"), "h3": ("orange", "white"), "zhuque": ("brushed", "black"), "saturn": ("white", "black"), "falcon": ("white", "black"), "new-glenn": ("white", "blue")}
CAPSULE = 0.66  # height of a capsule for its width, where the length of the whole ship does not say
LIMIT = 60.0


def _fig(f: dict[str, Any], key: str) -> float | None:
    v = (f.get(key) or {}).get("value")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None


def fuel(propellants: str) -> str:
    """What burns, for the look of the flame."""
    return {"lox/rp1": "kerosene", "lox/ch4": "methane", "lox/lh2": "hydrogen", "solid": "solid", "nto/udmh": "storable", "nto/mmh": "storable"}.get(propellants, "kerosene")


def _nozzle(push: float, propellants: str, high: bool, n: int, r: float) -> tuple[float, list[tuple[int, float]]]:
    """Width of one nozzle and the rings the engines stand in; made smaller until they fit."""
    wide = (HIGH if high else SEA.get(propellants, 1.0)) * math.sqrt(max(push, 1e3) / 1e6)
    wide = min(max(wide, 0.12 * r), 1.7 * r)
    for _ in range(40):
        rings = rockets.arrange(n, wide / 2, r * 1.05)
        if rings is not None:
            return wide, rings
        wide *= 0.93
    return wide, [(1, 0.0)] if n == 1 else [(n, r * 0.7)]


def _engines(p: _Pen, tag: str, wide: float, long: float, rings: list[tuple[int, float]], low: float, n: int, look: str, x: float = 0.0, around: int = 1) -> None:
    r = wide / 2
    for m, ring in rings:
        spots = [(x + ring * math.cos(2 * math.pi * k / m), ring * math.sin(2 * math.pi * k / m)) for k in range(m)] if x else [(ring, 0.0)]
        repeat = _ring(around) if x else _ring(m)
        for at in spots:
            p.put(tag, "bell", look, (*at, low), repeat, radius=r, throat=0.32 * r, height=long * 0.86)
            if n <= 9:
                p.put(tag, "torus", "brushed", (*at, low + long * 0.05), repeat, radius=r * 0.985, thickness=max(0.012, r * 0.035))
            p.put(tag, "cylinder", "steel", (*at, low + long * 0.84), repeat, radius=0.5 * r, height=long * 0.2)


def _length(s: dict[str, Any], r: float) -> float:
    f = s["figures"]
    known = _fig(f, "length_m")
    if known:
        return known
    fuel = _fig(f, "propellant_kg") or 1000.0
    return 1.18 * fuel / DENSE.get(s["propellants"], 900.0) / (math.pi * r * r) + 1.6 * r


def _colours(id: str) -> tuple[str, str]:
    return next((c for k, c in COATS.items() if id.startswith(k)), ("white", "grey"))


def rocket(e: dict[str, Any], *, fairing: bool = True, over: float = 0.0, wide: float = 0.0) -> dict[str, Any]:
    """The whole rocket on its engines, from the ground up. Published stage lengths often include the ring between two stages: they are then shortened until the whole has its published height."""
    whole, share = _fig(e["figures"], "height_m"), 1.0
    r = _rocket(e, 1.0, True)
    for _ in range(3):
        s = r["facts"]["stack"]
        high = s["nose"]["high"] if s["nose"] else s["top"]
        if not whole or high <= 1.005 * whole:
            break
        share = max(0.6, share - (high - whole) / s["lengths"])
        r = _rocket(e, share, True)
    if fairing:
        return r
    r = _rocket(e, share, False)
    if wide:  # the ring that carries a ship without a fairing; around a lander that travels below the ship it is a tall cone. It stays with the last stage.
        s = r["facts"]["stack"]
        last = max((x for x in s["parts"] if not x["booster"]), key=lambda x: x["high"])
        p = _Pen()
        p.put(last["id"] + "a", "cone", "white", (0, 0, s["top"]), None, radius=last["radius"], top_radius=min(wide / 2, LIMIT), height=max(0.12 * wide, min(over, LIMIT)))
        p.put(last["id"] + "a", "torus", "grey", (0, 0, s["top"] + max(0.12 * wide, min(over, LIMIT))), None, radius=wide / 2, thickness=0.01 * wide)
        r["features"] += p.features
        s["ring"] = 0.0 if over else round(0.12 * wide, 3)
    return r


def _rocket(e: dict[str, Any], share: float, fairing: bool) -> dict[str, Any]:
    stages = e.get("stages") or []
    if not stages:
        raise CortexaError(f"{e['name']}: its stages are not published, so it cannot be drawn.")
    p, f = _Pen(), e["figures"]
    coat, second = _colours(e["id"])
    wide_all = (_fig(f, "diameter_m") or 3.5) / 2
    rows: list[dict[str, Any]] = []
    side = [i for i, s in enumerate(stages) if s["role"] == "booster"]
    main = [i for i in range(len(stages)) if i not in side]
    z, below, lengths = 0.0, wide_all, 0.0
    for place, i in enumerate(main):
        s = stages[i]
        r = (_fig(s["figures"], "diameter_m") or 2 * below) / 2
        n = int(s.get("engines") or 1)
        push = (_fig(s["figures"], "thrust_vac_n") or _fig(s["figures"], "thrust_sl_n") or 1e5) / n
        high = place > 0
        wide, rings = _nozzle(push, s["propellants"], high, n, r)
        long = min(1.5 * wide, 2.2 * r)
        length, tag = _length(s, r), f"stage{i}_"
        lengths += length
        length *= share
        dark = s["propellants"] == "lox/lh2" and high
        look = "dark" if dark or s["propellants"] == "solid" else "copper" if s["propellants"] in ("lox/rp1", "lox/ch4") and not high else "brushed"
        low = z if place == 0 else z - 0.75 * long  # an upper engine hangs inside the ring below it
        base = z + 0.8 * long if place == 0 else z
        _engines(p, tag, wide, long, rings, low, n, look)
        top = z + length
        if place == 0:
            spread = max(r, *(ring + wide / 2 for _, ring in rings))
            p.put(tag, "cone", second if e["id"].startswith(("falcon", "starship")) else "black", (0, 0, base), None, radius=min(1.12 * r, spread), top_radius=r, height=0.35 * r)
            base += 0.35 * r
        if n > 1 or place == 0:
            p.put(tag, "cylinder", "dark", (0, 0, base - 0.06 * r), None, radius=0.96 * r, height=0.06 * r)
        own = "copper" if e["id"].startswith("atlas") and place else coat
        _body(p, tag, own if not (e["id"].startswith(("h3", "sls", "ariane")) and place) else "white", second, r, base, max(base + 0.3 * r, top))
        p.put(tag, "cylinder", second, (0, 0, base + 0.72 * (top - base)), None, radius=1.008 * r, height=max(0.1, 0.35 * r))
        rows.append({"id": tag, "stage": i, "booster": False, "low": z, "high": top, "radius": r, "engines": n, "nozzle": wide, "rings": rings, "jet": low, "fuel": fuel(s["propellants"])})
        z = top
        if place + 1 < len(main):  # the hollow ring between two stages goes with the lower one
            nxt = stages[main[place + 1]]
            r2 = (_fig(nxt["figures"], "diameter_m") or 2 * r) / 2
            m = int(nxt.get("engines") or 1)
            w2, _ = _nozzle((_fig(nxt["figures"], "thrust_vac_n") or 1e5) / m, nxt["propellants"], True, m, r2)
            gap = min(1.25 * min(1.5 * w2, 2.2 * r2), 1.9 * r2)
            if e["id"].startswith("starship"):
                gap = 0.25 * r
            p.put(tag, "cone", "black" if coat == "white" and not e["id"].startswith("saturn") else second, (0, 0, top), None, radius=r * 1.002, top_radius=r2 * 1.002, height=gap)
            if e["id"].startswith(("falcon", "new-glenn", "zhuque", "starship")):
                p.put(tag, "box", "grating", (r * 1.4, 0, top + 0.4 * gap), {"kind": "ring", "count": 4 if not e["id"].startswith("starship") else 3}, length=0.72 * r, width=0.8 * r, height=0.07 * r, edge=0)
            z = top + gap
            rows[-1]["high"] = z
        below = r
    if e["id"].startswith("starship"):  # the ship is stage, nose and cargo hold in one piece
        tag, r = f"stage{main[-1]}_", rows[-1]["radius"]
        cut = z - 2.6 * r
        p.features = [x for x in p.features if not (x["id"].startswith(tag) and x["at"][2] > cut and x["type"] in ("torus", "cylinder", "box"))]
        for x in p.features:
            if x["id"].startswith(tag) and x["type"] in ("cylinder", "box") and x["at"][2] + x["size"]["height"] > cut:
                x["size"]["height"] = round(cut - x["at"][2], 4)
        p.put(tag, "nose", coat, (0, 0, cut), None, radius=r, top_radius=0.06 * r, height=2.6 * r)
        for at, w, h in ((rows[-1]["low"] + 0.3 * r, 0.75 * r, 2.4 * r), (cut + 0.1 * r, 0.5 * r, 1.4 * r)):
            p.put(tag, "box", "black", (r + 0.3 * w, 0, at), {"kind": "ring", "count": 2}, length=w, width=0.08 * r, height=h, edge=0)
        fairing = False
    floor, core = rows[0]["low"], rows[0]
    for i in side:
        s = stages[i]
        n, m = int(s["count"]), int(s.get("engines") or 1)
        r = (_fig(s["figures"], "diameter_m") or 2.0) / 2
        push = (_fig(s["figures"], "thrust_vac_n") or _fig(s["figures"], "thrust_sl_n") or 1e6) / m
        wide, rings = _nozzle(push, s["propellants"], False, m, r)
        long, length, tag = min(1.5 * wide, 2.0 * r), _length(s, r), f"stage{i}_"
        x = core["radius"] + 1.05 * r
        solid = s["propellants"] == "solid"
        _engines(p, tag, wide, long, rings, floor, m, "dark" if solid else "copper", x, n)
        point = min(0.3 * length, (6.5 if e["id"].startswith("soyuz") else 2.4) * r)
        base = floor + 0.8 * long
        body = max(0.4 * r, length - 0.8 * long - point - 0.4 * r)
        ring = _ring(n)
        look = "white" if solid or coat == "copper" else coat
        p.put(tag, "cone", "dark" if solid else look, (x, 0, base), ring, radius=1.06 * r, top_radius=r, height=0.4 * r)
        _body(p, tag, look, second, r, base + 0.4 * r, base + 0.4 * r + body, x, ring, plain=solid)
        if solid:
            for k in range(1, 5):
                p.put(tag, "cylinder", "grey", (x, 0, base + 0.4 * r + body * k / 5), ring, radius=1.012 * r, height=0.12 * r)
        p.put(tag, "nose", look, (x, 0, base + 0.4 * r + body), ring, radius=r, top_radius=0.08 * r, height=point)
        for at in (base + 0.5 * r, base + 0.4 * r + 0.9 * body):
            p.put(tag, "box", "steel", (core["radius"] + 0.03 * r, 0, at), ring, length=0.3 * r, width=0.5 * r, height=0.24 * r, edge=0)
        rows.append({"id": tag, "stage": i, "booster": True, "count": n, "low": floor, "high": floor + length, "radius": r, "ring": x, "engines": m * n, "nozzle": wide, "rings": rings, "jet": floor, "fuel": fuel(s["propellants"])})
    top, last = z, rows[len(main) - 1]["radius"]
    nose = None
    if fairing:
        r = (_fig(f, "fairing_diameter_m") or 2.08 * last) / 2
        left = (_fig(f, "height_m") or 0) - top
        long = _fig(f, "fairing_length_m") or (left if 2.2 * r < left < 9 * r else 4.6 * r)
        flare = max(0.0, abs(r - last)) * 1.1
        tip = min(2.3 * r, 0.6 * long)
        straight = max(0.2 * r, long - tip - flare)
        if flare:
            p.put("nose_", "cone", coat, (0, 0, top), None, radius=last, top_radius=r, height=flare)
        p.put("nose_", "cylinder", "white", (0, 0, top + flare), None, radius=r, height=straight)
        p.put("nose_", "nose", "white", (0, 0, top + flare + straight), None, radius=r, top_radius=0.06 * r, height=tip)
        p.put("nose_", "box", "grey", (0.998 * r, 0, top + flare * 1.02), None, length=0.05, width=0.07 * r, height=straight, edge=0)
        p.put("nose_", "torus", "brushed", (0, 0, top + flare), None, radius=0.998 * r, thickness=max(0.015, 0.012 * r))
        nose = {"low": top, "high": top + flare + straight + tip, "radius": r, "floor": top + 0.8 * flare}
    return {"schema_version": 1, "parameters": {}, "features": p.features,
            "facts": {"mass_kg": _fig(f, "liftoff_mass_kg") or 1.0, "stack": {"parts": rows, "nose": nose, "top": top, "lengths": lengths}}}


# -- ships, landers, stations ----------------------------------------------------------------------------------------------------------
def own(recipe: dict[str, Any]) -> dict[str, Any]:
    """A design of the owner's, as a flight needs it: which part ends where. Without the cargo that is only drawn for show."""
    found = resolve(recipe)
    spec = recipe.get("works")
    if not spec:
        features = [{**x, "id": f"stage0_{x['id']}"} for x in found]
        return {"schema_version": 1, "parameters": {}, "features": features, "facts": {"mass_kg": 1.0, "whole": True}}
    f = rockets.work_out(spec)
    b, rows = f["boosters"], []
    if b:
        rows.append({"id": "booster_", "stage": 0, "booster": True, "count": b["count"], "low": 0.0, "high": b["tank_m"] + 4 * b["radius_m"], "radius": b["radius_m"], "ring": f["diameter_m"] / 2 + 1.06 * b["radius_m"],
                     "engines": b["count"] * b["engines"], "nozzle": b["exit_m"], "rings": b["rings"], "jet": 0.0, "fuel": (b.get("engine") or {}).get("fuel", "solid")})
    for i, s in enumerate(f["stages"]):
        rows.append({"id": f"stage{i + 1}_", "stage": i + (1 if b else 0), "booster": False, "low": f["stages"][i - 1]["parts_m"] if i else 0.0, "high": s["parts_m"], "radius": f["diameter_m"] / 2, "engines": s["count"],
                     "nozzle": s["engine"]["exit_m"], "rings": s["rings"], "jet": s["base_m"] - 0.86 * s["engine"]["length_m"], "fuel": s["engine"].get("fuel", "kerosene")})
    top = f["stages"][-1]["parts_m"]
    return {"schema_version": 1, "parameters": {}, "features": [x for x in found if not x["id"].startswith("cargo_")],
            "facts": {"mass_kg": f["liftoff_kg"], "stack": {"parts": rows, "nose": {"low": top, "high": f["height_m"], "radius": f["nose_m"] / 2, "floor": top + 0.8 * f["flare_m"]}, "top": top}}}


def _wings(p: _Pen, count: int, r: float, at: float, long: float, wide: float) -> None:
    ring = {"kind": "ring", "count": count}
    p.put("wing_", "box", "steel", (r + 0.12 * long, 0, at), ring, length=0.26 * long, width=0.05 * wide, height=0.05 * wide, edge=0)
    p.put("wing_", "box", "solar", (r + 0.24 * long + 0.5 * long, 0, at - 0.02 * wide), ring, length=long, width=wide, height=max(0.03, 0.02 * wide), edge=0)
    p.put("wing_", "box", "silver", (r + 0.24 * long + 0.5 * long, 0, at + 0.005 * wide), ring, length=1.01 * long, width=0.03 * wide, height=max(0.035, 0.022 * wide), edge=0)


def _bell(p: _Pen, r: float, thrust: float) -> float:
    """One engine below, 0 when there is none; the length it takes."""
    if thrust <= 0:
        return 0.0
    wide = min(1.3 * r, max(0.12 * r, 2.6 * math.sqrt(thrust / 1e6)))
    long = min(1.35 * wide, 1.1 * r)
    p.put("body_", "bell", "dark", (0, 0, 0), None, radius=wide / 2, throat=0.16 * wide, height=0.95 * long)
    p.put("body_", "torus", "brushed", (0, 0, 0.05 * long), None, radius=0.49 * wide, thickness=max(0.01, 0.02 * wide))
    return long


def _service(p: _Pen, r: float, h: float, thrust: float, wings: int) -> None:
    low = _bell(p, r, thrust)
    p.put("body_", "cylinder", "foil" if thrust else "white", (0, 0, low), None, radius=r, height=h - low)
    for k in (0.06, 0.94):
        p.put("body_", "torus", "brushed", (0, 0, low + k * (h - low)), None, radius=0.996 * r, thickness=0.02 * r)
    p.put("body_", "box", "white", (0.985 * r, 0, low + 0.14 * (h - low)), {"kind": "ring", "count": 6}, length=0.06 * r, width=0.7 * r, height=0.6 * (h - low), edge=0)
    if thrust:
        p.put("body_", "bell", "steel", (0.8 * r, 0, 0.72 * low), {"kind": "ring", "count": 8}, radius=0.06 * r, throat=0.02 * r, height=0.28 * low)
        p.put("body_", "box", "grey", (1.02 * r, 0, low + 0.8 * (h - low)), {"kind": "ring", "count": 4}, length=0.12 * r, width=0.2 * r, height=0.14 * r, edge=0)
    if wings:
        _wings(p, wings, r, low + 0.35 * (h - low), 2.6 * r if wings > 2 else 3.2 * r, 0.75 * r)


def _module(p: _Pen, r: float, h: float) -> None:
    """A cabin without an engine: the orbital module of Soyuz and Shenzhou."""
    end = min(0.35 * h, 0.6 * r)
    p.put("body_", "cone", "white", (0, 0, 0), None, radius=0.62 * r, top_radius=r, height=end)
    p.put("body_", "cylinder", "white", (0, 0, end), None, radius=r, height=h - 2 * end)
    p.put("body_", "cone", "white", (0, 0, h - end), None, radius=r, top_radius=0.45 * r, height=end)
    p.put("body_", "cylinder", "brushed", (0, 0, h - 0.01), None, radius=0.42 * r, height=0.1 * r)
    p.put("body_", "cylinder", "glass", (0.98 * r, 0, 0.5 * h), {"kind": "ring", "count": 3}, turn=(0, 90, 0), radius=0.14 * r, height=0.05 * r)


def _capsule(p: _Pen, r: float, h: float) -> None:
    shield = 0.16 * r
    p.put("body_", "cone", "dark", (0, 0, 0), None, radius=0.6 * r, top_radius=0.985 * r, height=shield)
    p.put("body_", "cylinder", "steel", (0, 0, shield), None, radius=r, height=0.05 * r)
    top = max(0.32 * r, r - (h - shield) * 0.5)
    p.put("body_", "cone", "white", (0, 0, shield + 0.05 * r), None, radius=0.99 * r, top_radius=top, height=h - shield - 0.25 * r)
    p.put("body_", "cylinder", "brushed", (0, 0, h - 0.2 * r), None, radius=0.8 * top, height=0.2 * r)
    lean = math.degrees(math.atan2(0.99 * r - top, h - shield - 0.25 * r))
    p.put("body_", "cylinder", "glass", (0.99 * r - 0.42 * (0.99 * r - top), 0, shield + 0.05 * r + 0.42 * (h - shield)), {"kind": "ring", "count": 5}, turn=(0, 90 - lean, 0), radius=0.13 * r, height=0.03 * r)
    p.put("body_", "box", "dark", (0.93 * r, 0, shield + 0.12 * r), {"kind": "ring", "count": 4}, length=0.12 * r, width=0.24 * r, height=0.1 * r, edge=0)


def _tower(p: _Pen, r: float, low: float) -> float:
    w = 0.22 * r
    p.put("tower_", "cone", "white", (0, 0, low - 0.1 * r), None, radius=0.62 * r, top_radius=0.3 * r, height=0.5 * r)
    p.put("tower_", "truss", "white", (0, 0, low + 0.4 * r), None, length=0.42 * r, width=0.42 * r, height=1.0 * r, bay=0.5 * r, bar=0.035 * r)
    p.put("tower_", "cylinder", "white", (0, 0, low + 1.4 * r), None, radius=w, height=2.0 * r)
    p.put("tower_", "bell", "dark", (0.85 * w, 0, low + 1.25 * r), {"kind": "ring", "count": 4}, radius=0.4 * w, throat=0.14 * w, height=0.3 * r)
    p.put("tower_", "nose", "white", (0, 0, low + 3.4 * r), None, radius=w, top_radius=0.1 * w, height=0.6 * r)
    return low + 4.0 * r


def _lander(p: _Pen, r: float, h: float, thrust: float, crowned: bool) -> None:
    clear, body = 0.32 * h, 0.48 * r
    long = _bell(p, r, thrust)
    lift = max(0.0, clear - 0.55 * long)
    for f in p.features:
        f["at"][2] = round(f["at"][2] + lift, 4)
    p.put("body_", "prism", "foil", (0, 0, clear), None, radius=body * 1.25, sides=8, height=(h - clear) * (1.0 if crowned else 0.62))
    p.put("body_", "sphere", "silver", (0.8 * body, 0.8 * body, clear + 0.1 * h), {"kind": "ring", "count": 4}, radius=0.36 * body)
    if not crowned:
        deck = clear + (h - clear) * 0.62
        p.put("body_", "prism", "white", (0, 0, deck), None, radius=body * 1.3, sides=8, height=0.03 * h)
        p.put("body_", "box", "solar", (body * 1.16, 0, clear + 0.08 * h), {"kind": "ring", "count": 3}, length=0.03 * r, width=0.8 * body, height=(h - clear) * 0.5, edge=0)
        p.put("body_", "box", "white", (0.35 * body, 0.2 * body, deck), None, length=0.5 * body, width=0.4 * body, height=0.14 * h, edge=0)
        p.put("body_", "cylinder", "steel", (-0.5 * body, -0.3 * body, deck), None, radius=0.03 * body, height=0.3 * h)
        p.put("body_", "dish", "white", (-0.5 * body, -0.3 * body, deck + 0.28 * h), None, radius=0.24 * body, depth=0.08 * body)
    four = {"kind": "ring", "count": 4}
    reach, foot = r - body * 1.1, 0.07 * h
    tilt = math.degrees(math.atan2(reach, clear + 0.3 * h - foot))
    p.put("leg_", "cylinder", "brushed", (r, 0, foot), four, turn=(0, -tilt, 0), radius=0.018 * r, height=math.hypot(reach, clear + 0.3 * h - foot))
    p.put("leg_", "cylinder", "brushed", (r - 0.02 * r, 0, foot + 0.12 * h), four, turn=(0, -math.degrees(math.atan2(reach, clear * 0.8)), 0), radius=0.012 * r, height=math.hypot(reach, clear * 0.8) * 0.96)
    p.put("leg_", "cone", "foil", (r, 0, 0), four, radius=0.1 * r, top_radius=0.05 * r, height=foot)


def _ascent(p: _Pen, r: float, h: float, thrust: float) -> None:
    long = 0.4 * _bell(p, 0.6 * r, thrust)
    p.put("body_", "prism", "white", (0, 0, long), None, radius=0.78 * r, sides=8, height=0.55 * (h - long))
    p.put("body_", "cylinder", "grey", (0.42 * r, 0, long + 0.3 * h), None, turn=(0, 90, 0), radius=0.42 * r, height=0.5 * r)
    p.put("body_", "sphere", "foil", (0, 0.75 * r, long + 0.24 * h), {"kind": "ring", "count": 2}, radius=0.34 * r)
    p.put("body_", "cylinder", "brushed", (0, 0, long + 0.5 * (h - long)), None, radius=0.3 * r, height=0.5 * (h - long))
    p.put("body_", "box", "glass", (0.93 * r, 0, long + 0.42 * h), None, length=0.04 * r, width=0.4 * r, height=0.18 * h, edge=0)
    p.put("body_", "dish", "white", (-0.5 * r, 0.3 * r, 0.86 * h), None, radius=0.2 * r, depth=0.07 * r)


def _cone(p: _Pen, r: float, h: float, rover: bool) -> None:
    """The capsule of a Mars lander: a blunt cone of 70 degrees ahead, a back shell behind, the lander between. It flies with the shield below."""
    front = r / math.tan(math.radians(70))
    p.put("shield_", "cone", "copper", (0, 0, 0), None, radius=0.12 * r, top_radius=r, height=front)
    p.put("shield_", "cylinder", "dark", (0, 0, front), None, radius=r, height=0.04 * r)
    base = front + 0.04 * r
    back = h - base
    p.put("back_", "cone", "white", (0, 0, base), None, radius=0.98 * r, top_radius=0.62 * r, height=0.55 * back)
    p.put("back_", "cone", "white", (0, 0, base + 0.55 * back), None, radius=0.62 * r, top_radius=0.3 * r, height=0.45 * back)
    four = {"kind": "ring", "count": 4}
    deck = 0.62 * h
    p.put("inner_", "prism", "foil", (0, 0, deck), None, radius=0.42 * r, sides=6, height=0.16 * h)
    p.put("inner_", "sphere", "silver", (0.36 * r, 0.12 * r, deck + 0.12 * h), {"kind": "ring", "count": 3}, radius=0.14 * r)
    p.put("inner_", "bell", "dark", (0.5 * r, 0.12 * r, deck - 0.08 * h), four, radius=0.06 * r, throat=0.02 * r, height=0.12 * h)
    p.put("inner_", "box", "brushed", (0.46 * r, 0, deck + 0.02 * h), four, length=0.2 * r, width=0.08 * r, height=0.05 * r, edge=0)
    if rover:  # held below the descent stage
        p.put("inner_", "box", "white", (0, 0, 0.36 * h), None, length=0.8 * r, width=0.5 * r, height=0.14 * h, edge=0)
        p.put("inner_", "box", "dark", (0.1 * r, 0, 0.5 * h), None, length=0.6 * r, width=0.44 * r, height=0.02 * h, edge=0)
        for x in (-0.46, 0.02, 0.48):
            for y in (-1, 1):
                p.put("inner_", "wheel", "dark", (x * r, y * 0.42 * r, 0.24 * h), None, radius=0.115 * r, width=0.13 * r)
    else:
        three = {"kind": "ring", "count": 3}
        p.put("inner_", "cylinder", "brushed", (0.72 * r, 0, 0.3 * h), three, turn=(0, -38, 0), radius=0.025 * r, height=0.42 * h)
        p.put("inner_", "cylinder", "silver", (0.72 * r, 0, 0.27 * h), three, radius=0.11 * r, height=0.03 * h)
        p.put("inner_", "box", "solar", (0, 0, deck + 0.17 * h), None, length=1.3 * r, width=0.6 * r, height=0.02 * r, edge=0)


def _probe(p: _Pen, r: float, h: float, thrust: float) -> None:
    low = _bell(p, 0.6 * r, thrust)
    p.put("body_", "box", "foil", (0, 0, low), None, length=1.2 * r, width=1.2 * r, height=h - low, edge=0.03 * r)
    p.put("body_", "dish", "white", (0, 0, h), None, radius=0.6 * r, depth=0.2 * r)
    p.put("body_", "cylinder", "steel", (0, 0, h), None, radius=0.03 * r, height=0.5 * r)
    _wings(p, 2, 0.6 * r, low + 0.5 * (h - low), 2.4 * r, 1.1 * r)


def _iss(p: _Pen) -> float:
    """Truss of 109 m across, pressurised row of about 74 m; it lies on its side as it flies: z is across, x along the row."""
    p.put("body_", "truss", "white", (0, 0, 0), None, length=4, width=4, height=94, bay=6.7, bar=0.22)
    for z in (3, 17, 74, 88):
        for s in (-1, 1):
            p.put("body_", "box", "copper", (s * 21.5, 5.8 if z in (3, 88) else -5.8, z), None, length=33, width=0.12, height=5.1, edge=0)
            p.put("body_", "box", "copper", (s * 21.5, 5.8 if z in (3, 88) else -5.8, z + 6), None, length=33, width=0.12, height=5.1, edge=0)
            p.put("body_", "cylinder", "steel", (0, 0, z + 5.5), None, turn=(0, 90 * s, 0), radius=0.25, height=38)
    for x, long, look in ((-7.5, 8.5, "white"), (1.4, 8.5, "white"), (-20, 12, "white"), (-34, 13.1, "grey")):
        p.put("body_", "cylinder", look, (x, -4.6, 47), None, turn=(0, 90, 0), radius=2.15, height=long)
    p.put("body_", "cylinder", "white", (6.5, -4.6, 41), None, radius=2.2, height=11.2)
    p.put("body_", "cylinder", "white", (6.5, -4.6, 52), None, radius=2.2, height=6.9)
    p.put("body_", "cylinder", "grey", (-30, -4.6, 33.5), None, radius=2.1, height=13)
    p.put("body_", "box", "white", (-3, 9, 40), None, length=3.4, width=14, height=0.1, edge=0)
    p.put("body_", "box", "white", (-3, 9, 54), None, length=3.4, width=14, height=0.1, edge=0)
    for z in (28, 66):
        p.put("body_", "box", "white", (4, 0, z - 6), None, length=0.1, width=3.2, height=12, edge=0)
    return 94.0


def _tiangong(p: _Pen) -> float:
    """The core of 16.6 m with two laboratories of 17.9 m across, and the wings at their ends."""
    p.put("body_", "cylinder", "white", (0, 0, 0), None, radius=1.4, height=6)
    p.put("body_", "cylinder", "white", (0, 0, 6), None, radius=2.1, height=8)
    p.put("body_", "sphere", "white", (0, 0, 15.3), None, radius=1.5)
    for s in (-1, 1):
        p.put("body_", "cylinder", "white", (s * 1.4, 0, 15.3), None, turn=(0, 90 * s, 0), radius=2.1, height=9)
        p.put("body_", "cylinder", "grey", (s * 10.4, 0, 15.3), None, turn=(0, 90 * s, 0), radius=1.4, height=8.4)
        p.put("body_", "box", "solar", (s * 18, 16, 15.2), None, length=4.5, width=27, height=0.1, edge=0)
        p.put("body_", "box", "solar", (s * 18, -16, 15.2), None, length=4.5, width=27, height=0.1, edge=0)
        p.put("body_", "box", "solar", (s * 8, 0, 2.4), None, length=11, width=2.6, height=0.08, edge=0)
        p.put("body_", "cylinder", "steel", (s * 1.2, 0, 2.4), None, turn=(0, 90 * s, 0), radius=0.12, height=2.4)
    return 17.0


# where visiting ships dock, which way the port looks (that way the station is drawn flying ahead), and which side lies across the way
PORTS = {"iss": {"at": [9.9, -4.6, 47.0], "ahead": [1, 0, 0], "across": [0, 0, 1]}, "tiangong": {"at": [0, 0, 16.8], "ahead": [0, 0, 1], "across": [1, 0, 0]}}


def widths(e: dict[str, Any], rows: list[dict[str, Any]]) -> list[float]:
    f = e.get("figures", {})
    shell = next((p["diameter_m"] for p in rows if p["look"] == "cone" and p["diameter_m"]), None)
    return [float(p["diameter_m"] or shell or _fig(f, "diameter_m") or _fig(f, "width_m") or 3.0) for p in rows]


def shares(e: dict[str, Any], rows: list[dict[str, Any]]) -> list[float]:
    """How long each part of a craft is drawn: the published length of the whole, shared out."""
    f = e.get("figures", {})
    whole = _fig(f, "height_m") if e["kind"] == "lander" else _fig(f, "length_m") or _fig(f, "height_m")
    wide = widths(e, rows)
    usual = {"trunk": 1.0, "capsule": CAPSULE, "cone": 0.62, "lander": 0.55, "ascent": 0.75, "probe": 1.2, "stage": 3.0}
    out = [usual.get(p["look"], 1.0 if p["thrust_n"] else 1.15) * d for p, d in zip(rows, wide, strict=True)]
    out = [0.95 * d if p["look"] == "capsule" and i + 1 < len(rows) else h for i, (p, d, h) in enumerate(zip(rows, wide, out, strict=True))]  # a bell with a cabin on top, as Soyuz has
    if any(p["look"] == "cone" for p in rows):
        return [h if p["look"] == "cone" else 0.16 * d for p, d, h in zip(rows, wide, out, strict=True)]
    if not whole:
        return out
    free = [i for i, p in enumerate(rows) if p["look"] not in (("trunk",) if any(q["look"] == "trunk" for q in rows) else ("capsule", "cone"))] or list(range(len(rows)))
    rest = whole - sum(h for i, h in enumerate(out) if i not in free)
    own = sum(out[i] for i in free)
    return [h * rest / own if i in free and rest > 0.4 * own else h for i, h in enumerate(out)]


def part(look: str, d: float, h: float, *, thrust: float = 0.0, tower: bool = False, crowned: bool = False, id: str = "") -> dict[str, Any]:
    if not (0.05 <= d <= LIMIT and 0.05 <= h <= 4 * LIMIT):
        raise CortexaError("That part has no size that can be drawn.")
    p, r = _Pen(), d / 2
    match look:
        case "capsule":
            _capsule(p, r, h)
        case "cone":
            _cone(p, r, h, id in ("msl-skycrane", "tianwen-1-lander"))
        case "lander":
            _lander(p, r, h, thrust, crowned)
        case "ascent":
            _ascent(p, r, h, thrust)
        case "probe":
            _probe(p, r, h, thrust)
        case "trunk":
            p.put("body_", "cylinder", "white", (0, 0, 0), None, radius=r, height=h)
            p.put("body_", "box", "solar", (0.72 * r, 0, 0.06 * h), {"kind": "ring", "count": 4}, length=0.6 * r, width=1.1 * r, height=0.86 * h, edge=0)
            p.put("body_", "box", "white", (1.2 * r, 0, 0.02 * h), {"kind": "ring", "count": 4}, length=0.5 * r, width=0.05 * r, height=0.45 * h, edge=0)
        case "cruise":  # the ring that carries a Mars capsule across: panels below, tanks between
            p.put("body_", "cylinder", "brushed", (0, 0, 0.25 * h), None, radius=0.55 * r, height=0.75 * h)
            p.put("body_", "box", "solar", (0.62 * r, 0, 0), {"kind": "ring", "count": 6}, length=0.72 * r, width=0.72 * r, height=0.25 * h, edge=0)
            p.put("body_", "sphere", "foil", (0.75 * r, 0, 0.55 * h), {"kind": "ring", "count": 2}, radius=0.4 * h)
        case "station" if id == "iss":
            h = _iss(p)
        case "station" if id == "tiangong":
            h = _tiangong(p)
        case "station":
            _module(p, r, h)
            _wings(p, 4, r, 0.5 * h, 3.0 * r, 1.0 * r)
        case _ if thrust or crowned:
            _service(p, r, h, thrust, 0 if id.startswith("apollo") else 4 if id == "orion" else 2)
        case _:
            _module(p, r, h)
    top = _tower(p, r, h) if tower else h
    return {"schema_version": 1, "parameters": {}, "features": p.features, "facts": {"mass_kg": 1.0, "part": {"high": h, "tower": top, "radius": r, "port": PORTS.get(id)}}}


def craft(e: dict[str, Any], i: int) -> dict[str, Any]:
    """Part `i` of a ship, lander or station of the register."""
    rows = craft_parts(e)
    if not 0 <= i < len(rows):
        raise CortexaError("That part is not known.")
    p, long = rows[i], shares(e, rows)
    d = widths(e, rows)[i]
    look = "cruise" if any(q["look"] == "cone" for q in rows) and p["look"] != "cone" else "station" if e["kind"] == "station" else p["look"]
    if e["kind"] == "spacecraft":
        look = "probe"
    return part(look, d, long[i], thrust=float(p["thrust_n"] or 0), tower=look == "capsule" and any(q.get("tower_kg") for q in rows), crowned=i + 1 < len(rows), id=e["id"])


LOOKS_OF_PARTS = ("capsule", "cone", "lander", "ascent", "probe", "trunk", "service", "station", "stage")


def part_url(p: dict[str, Any], above: dict[str, Any] | None = None) -> str:
    """Where the shape of one part of a craft is found; `above` is the part that stands on it."""
    look, wide = str(p.get("look") or "probe"), float(p.get("diameter_m") or 0) or max(0.6, (float(p.get("dry_kg") or 500) / 120) ** (1 / 3))
    id, _, n = str(p.get("model") or "").rpartition(".")
    if id == "design":
        return f"/shapes/design/{n}"
    if id and n.isdigit():
        return f"/shapes/craft/{id}/{n}"
    crowned = above is not None and above.get("look") in ("ascent", "capsule")
    return f"/shapes/part?look={look if look in LOOKS_OF_PARTS else 'probe'}&diameter={min(wide, LIMIT):.2f}&thrust={float(p.get('thrust_n') or 0):.0f}&crowned={int(crowned)}"


def dressed(parts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The parts of a craft with the place of their shapes."""
    return [{"name": p["name"], "look": str(p.get("look") or "probe"), "url": part_url(p, parts[i + 1] if i + 1 < len(parts) else None)} for i, p in enumerate(parts)]


def outfit(plan: dict[str, Any], entry: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
    """Where the picture of a flight finds its shapes: the rocket, and every part by its name."""
    c = list(plan.get("craft") or [])
    crafts = [c, *(w.get("parts") or [] for w in (plan.get("waiting") or {}).values()), (plan.get("resume") or {}).get("parts") or []]
    parts = {p["name"]: {"url": p["url"], "look": p["look"]} for rows in crafts for p in dressed(rows)}
    if not c and plan.get("payload_kg"):
        parts["Cargo"] = {"url": f"/shapes/part?look=probe&diameter={min(4.4, max(0.5, (float(plan['payload_kg']) / 120) ** (1 / 3))):.2f}", "look": "probe"}
    out: dict[str, Any] = {"parts": parts, "rocket": None, "waiting": {k: [p["name"] for p in w.get("parts") or []] for k, w in (plan.get("waiting") or {}).items()},
                           "start": [p["name"] for p in crafts[-1]]}
    r = plan.get("rocket") or {}
    if r.get("entry"):
        fairing = bool(plan.get("fairing", not any(p.get("shell") == "capsule" for p in c)))
        url = f"/shapes/rocket/{r['entry']['id']}?fairing={int(fairing)}"
        if not fairing and c:
            low = next((k for k, p in enumerate(c) if p.get("look") not in ("lander", "ascent", "cone")), 0)
            url += f"&over={sum(_height(p, entry) for p in c[:low]):.2f}&wide={float(c[low].get('diameter_m') or 3):.2f}"
        out["rocket"] = {"url": url}
    elif r.get("version"):
        out["rocket"] = {"url": f"/shapes/design/{r['version']}"}
    return out


def _height(p: dict[str, Any], entry: Callable[[str], dict[str, Any]]) -> float:
    id, _, n = str(p.get("model") or "").rpartition(".")
    if id and id != "design" and n.isdigit():
        return float(craft(entry(id), int(n))["facts"]["part"]["high"])
    return 0.7 * float(p.get("diameter_m") or 3)
