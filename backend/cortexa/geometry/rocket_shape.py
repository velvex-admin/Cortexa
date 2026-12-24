"""The recipe of a rocket from the rocket works (D-72): sizes come from the calculation, details are drawn to look right."""

from __future__ import annotations

import math
from typing import Any

from cortexa.rocketry import rockets

SECOND = {"white": "black", "orange": "white", "black": "white", "silver": "black", "grey": "white", "red": "white", "blue": "white", "green": "white", "yellow": "black"}


class _Pen:
    def __init__(self) -> None:
        self.features: list[dict[str, Any]] = []

    def put(self, id: str, kind: str, look: str, at: tuple[float, float, float], repeat: dict[str, Any] | None = None, turn: tuple[float, float, float] = (0, 0, 0), **size: float) -> None:
        self.features.append({"id": f"{id}{len(self.features)}", "type": kind, "op": "add", "size": {k: round(float(v), 4) for k, v in size.items()},
                              "at": [round(float(x), 4) for x in at], "turn": [round(float(x), 3) for x in turn], "look": look, "repeat": repeat})


def _ring(n: int) -> dict[str, Any] | None:
    return {"kind": "ring", "count": n} if n > 1 else None


def _engine(p: _Pen, tag: str, e: dict[str, Any] | None, exit_m: float, length: float, at: tuple[float, float, float], repeat: dict[str, Any] | None, fine: bool) -> None:
    """One engine with its bell, pump and pipes; `repeat` copies it around the middle of the rocket."""
    r = exit_m / 2
    throat = min(0.42 * r, max(0.12 * r, (e["throat_m"] / 2 * 1.25) if e else 0.35 * r))
    x, y, z = at
    bell = length * 0.86
    dark = e is None or (e["fuel"] == "hydrogen" and e["nozzle"] > 100)
    p.put(tag, "bell", "dark" if dark else "copper" if e and e["fuel"] in ("kerosene", "methane") and e["nozzle"] < 60 else "brushed", (x, y, z), repeat, radius=r, throat=throat, height=bell)
    if e is None:
        return
    p.put(tag, "torus", "brushed", (x, y, z + bell * 0.06), repeat, radius=r * 0.985, thickness=max(0.012, r * 0.03))
    p.put(tag, "cylinder", "steel", (x, y, z + bell), repeat, radius=throat * 1.5, height=max(0.08, length - bell) * 1.25)
    if fine:
        p.put(tag, "torus", "copper", (x, y, z + bell * 0.52), repeat, radius=r * 0.74, thickness=max(0.01, r * 0.05))
        if e["feed"] != "none":
            p.put(tag, "cylinder", "brushed", (x + r * 0.62, y + r * 0.1, z + bell * 0.72), repeat, radius=r * 0.2, height=bell * 0.42)
            p.put(tag, "sphere", "steel", (x - r * 0.45, y + r * 0.4, z + bell * 0.86), repeat, radius=r * 0.16)


def _body(p: _Pen, tag: str, coat: str, second: str, r: float, base: float, top: float, x: float = 0.0, repeat: dict[str, Any] | None = None, plain: bool = False) -> None:
    """A stretch of tank with its weld rings, cable channel and feed pipe."""
    h = top - base
    p.put(tag, "cylinder", coat, (x, 0, base), repeat, radius=r, height=h)
    seams = max(1, min(9, round(h / max(3.0, 1.3 * r))))
    for k in range(1, seams + 1):
        p.put(tag, "torus", "brushed" if k % 3 == 0 else coat, (x, 0, base + h * k / (seams + 1)), repeat, radius=r * 0.996, thickness=max(0.012, r * 0.012))
    if plain:
        return
    p.put(tag, "box", coat, (x + r * 1.01, 0, base + h * 0.03), repeat, length=r * 0.16, width=r * 0.22, height=h * 0.94, edge=r * 0.04)
    p.put(tag, "cylinder", "silver", (x - r * 1.015, -r * 0.12, base + h * 0.04), repeat, radius=max(0.03, r * 0.04), height=h * 0.86)
    p.put(tag, "box", second, (x - r * 1.0, r * 0.16, base + h * 0.05), repeat, length=r * 0.1, width=r * 0.13, height=h * 0.88, edge=r * 0.03)


def _said(v: Any) -> Any:
    """In a recipe a text is a formula unless it is marked as plain words."""
    if isinstance(v, dict):
        return {k: _said(x) for k, x in v.items()}
    return [_said(x) for x in v] if isinstance(v, list) else f"'{v}" if isinstance(v, str) else v


def recipe(spec: dict[str, Any], f: dict[str, Any], body_key: str) -> dict[str, Any]:
    p = _Pen()
    r, coat = f["diameter_m"] / 2, spec.get("coat", "white")
    coat = coat if coat in rockets.COATS else "white"
    if spec.get("metal") == "steel" and coat == "silver":
        coat = "brushed"
    second = SECOND.get(coat, "black")
    stages = f["stages"]
    for i, s in enumerate(stages):
        tag = f"stage{i + 1}_"
        e = s["engine"]
        low = s["base_m"] - 0.86 * e["length_m"]
        first = True
        for n, ring in s["rings"]:
            _engine(p, tag, e, e["exit_m"], e["length_m"], (ring, 0, low), _ring(n), s["count"] <= 14 and (first or s["count"] <= 9))
            first = False
        base, tank = s["base_m"], s["base_m"] + s["skirt_m"]
        spread = max((ring for _, ring in s["rings"]), default=0) + e["exit_m"] / 2
        if i == 0:
            p.put(tag, "cone", "black", (0, 0, base), None, radius=max(r * 0.97, min(r * 1.1, spread)), top_radius=r, height=s["skirt_m"] * 0.96)
            p.put(tag, "cylinder", "brushed", (0, 0, tank - 0.12 * r), None, radius=r * 1.015, height=0.12 * r)
        else:
            p.put(tag, "cone", "foil" if e["fuel"] == "hydrogen" else "brushed", (0, 0, base), None, radius=min(r * 0.86, max(spread * 0.8, r * 0.45)), top_radius=r * 0.985, height=s["skirt_m"])
        _body(p, tag, coat, second, r, tank, s["top_m"])
        p.put(tag, "cylinder", second, (0, 0, tank + s["tank_m"] * 0.52), None, radius=r * 1.02, height=max(0.1, r * 0.3))
        if i + 1 < len(stages):  # the hollow part between two stages goes with the lower one
            gap = s["parts_m"] - s["top_m"]
            p.put(tag, "cylinder", "black", (0, 0, s["top_m"]), None, radius=r * 1.002, height=gap)
            p.put(tag, "torus", "brushed", (0, 0, s["parts_m"] - 0.05), None, radius=r * 1.0, thickness=0.025)
            if i == 0:
                p.put(tag, "box", "grating", (r * 1.42, 0, s["parts_m"] - 0.1 * r), {"kind": "ring", "count": 4}, length=r * 0.72, width=r * 0.8, height=r * 0.07, edge=0)
    top = stages[-1]["parts_m"]
    nose, flare, long = f["nose_m"] / 2, f["flare_m"], float(spec["nose_length"])
    # what is carried, seen once the nose has opened
    w = nose * 0.78
    p.put("cargo_", "cone", "brushed", (0, 0, top), None, radius=r * 0.7, top_radius=w * 0.45, height=flare * 0.9)
    tall = max(0.8 * w, long * 0.5)
    p.put("cargo_", "box", "foil", (0, 0, top + flare * 0.9), None, length=w, width=w, height=tall, edge=w * 0.04)
    p.put("cargo_", "box", "solar", (0, w * 0.56, top + flare * 0.95), None, length=w * 0.94, width=w * 0.07, height=tall * 0.9, edge=0)
    p.put("cargo_", "box", "solar", (0, -w * 0.56, top + flare * 0.95), None, length=w * 0.94, width=w * 0.07, height=tall * 0.9, edge=0)
    p.put("cargo_", "dish", "white", (0, 0, top + flare * 0.9 + tall), None, radius=w * 0.42, depth=w * 0.14)
    p.put("cargo_", "cylinder", "steel", (0, 0, top + flare * 0.9 + tall), None, radius=w * 0.03, height=w * 0.4)
    p.put("nose_", "cone", coat, (0, 0, top), None, radius=r, top_radius=nose, height=flare)
    p.put("nose_", "cylinder", coat, (0, 0, top + flare), None, radius=nose, height=long)
    p.put("nose_", "nose", coat, (0, 0, top + flare + long), None, radius=nose, top_radius=nose * 0.05, height=nose * 2.1)
    p.put("nose_", "box", second, (nose * 0.998, 0, top + flare * 1.02), None, length=0.05, width=nose * 0.07, height=long, edge=0)
    p.put("nose_", "torus", "brushed", (0, 0, top + flare), None, radius=nose * 0.998, thickness=max(0.015, nose * 0.012))
    p.put("nose_", "cylinder", second, (0, 0, top + flare + long * 0.72), None, radius=nose * 1.018, height=max(0.08, nose * 0.12))
    if b := f["boosters"]:
        rb, n, x = b["radius_m"], b["count"], r + b["radius_m"] * 1.06
        e, ex = b["engine"], b["exit_m"]
        long_b = e["length_m"] if e else max(1.2 * ex, 1.6 * rb * 0.6)
        zero = 0.86 * long_b
        for m, ring in b["rings"]:
            for k in range(m):
                a = 2 * math.pi * k / m
                _engine(p, "booster_", e, ex, long_b, (x + ring * math.cos(a), ring * math.sin(a), 0), {"kind": "ring", "count": n}, b["engines"] <= 5 and n <= 4)
        skirt = 0.5 * rb
        p.put("booster_", "cone", "black" if e else coat, (x, 0, zero), {"kind": "ring", "count": n}, radius=rb * 1.06, top_radius=rb, height=skirt)
        _body(p, "booster_", coat, second, rb, zero + skirt, zero + skirt + b["tank_m"], x, {"kind": "ring", "count": n}, plain=not e)
        if not e:  # a solid booster is bolted together from segments
            parts = max(2, round(b["tank_m"] / (3.2 * rb)))
            for k in range(1, parts):
                p.put("booster_", "cylinder", second, (x, 0, zero + skirt + b["tank_m"] * k / parts), {"kind": "ring", "count": n}, radius=rb * 1.012, height=0.12 * rb)
        p.put("booster_", "nose", coat, (x, 0, zero + skirt + b["tank_m"]), {"kind": "ring", "count": n}, radius=rb, top_radius=rb * 0.08, height=rb * 2.6)
        for at in (zero + skirt + 0.08 * b["tank_m"], min(zero + skirt + 0.9 * b["tank_m"], stages[0]["top_m"] * 0.97)):
            p.put("booster_", "box", "steel", (r + rb * 0.03, 0, at), {"kind": "ring", "count": n}, length=rb * 0.3, width=rb * 0.5, height=rb * 0.24, edge=0)
    return {"schema_version": 1, "parameters": {}, "features": p.features, "facts": _said({**rockets.facts(spec, f), "body_key": body_key}), "works": spec}


def stand(e: dict[str, Any]) -> dict[str, Any]:
    """An engine hanging in its test stand, above a trench that turns the jet away."""
    p = _Pen()
    d, long = e["exit_m"], e["length_m"]
    wide, low = max(3.4, 2.7 * d), max(3.6, 3.1 * d)
    top = low + long * 1.18
    _engine(p, "engine_", e, d, long, (0, 0, low), None, True)
    p.put("frame_", "box", "concrete", (0, 0, -0.4), None, length=wide * 3.4, width=wide * 2.4, height=0.5, edge=0)
    p.put("frame_", "box", "concrete", (0, wide * 0.78, 0.1), None, length=wide * 2.6, width=wide * 0.22, height=low * 0.5, edge=0)
    p.put("frame_", "wedge", "steel", (0, 0, 0.1), None, length=wide * 1.15, width=wide * 1.1, height=low * 0.2, top_length=wide * 0.05)
    p.put("frame_", "box", "orange", (0, 0, top), None, length=wide * 1.25, width=wide * 1.25, height=wide * 0.2, edge=wide * 0.02)
    p.put("frame_", "box", "steel", (0, 0, top - wide * 0.1), None, length=wide * 0.5, width=wide * 0.5, height=wide * 0.1, edge=0)
    bar = max(0.08, wide * 0.035)
    for x in (-1, 1):
        for y in (-1, 1):
            p.put("frame_", "box", "orange", (x * wide * 0.58, y * wide * 0.58, 0.1), None, length=bar * 2, width=bar * 2, height=top - 0.1, edge=0)
    for h in (0.42, 0.72):
        for s in (-1, 1):
            p.put("frame_", "box", "steel", (0, s * wide * 0.58, top * h), None, length=wide * 1.16, width=bar, height=bar, edge=0)
            p.put("frame_", "box", "steel", (s * wide * 0.58, 0, top * h), None, length=bar, width=wide * 1.16, height=bar, edge=0)
    p.put("frame_", "ring_rail", "yellow", (0, 0, top + wide * 0.2), None, radius=wide * 0.6, height=1.1)
    for y, look in ((-1, "white"), (1, "blue")):
        p.put("frame_", "sphere", look, (-wide * 1.35, y * wide * 0.62, 0.7), None, radius=wide * 0.36)
        p.put("frame_", "cylinder", "silver", (-wide * 0.95, y * wide * 0.3, top * 0.93), None, turn=(0, 90, 0), radius=wide * 0.04, height=wide * 0.8)
    return {"schema_version": 1, "parameters": {}, "features": p.features, "facts": {"mass_kg": e["mass_kg"]}}
