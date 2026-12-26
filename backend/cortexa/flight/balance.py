"""Where a rocket is heavy, where the air takes hold of it, and how far its engines must swing to keep it upright.

A rocket is reckoned as its pieces: every stage with engines at the bottom and tanks that empty from the top, what it carries under the
nose. The air pushes from the side where the body grows wider (Munk 1924) and, less, along the whole flank (Allen and Perkins 1951).
Where that push acts in front of the centre of mass, the rocket would turn over, if its engines did not swing against it.

Left out: bending, the sloshing of the propellant, fins where the register does not name them, and the changes of the push near the speed
of sound, which make it up to half as strong again for a short while.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from cortexa.flight.vehicle import Vehicle

ENGINES = 0.35  # share of the empty mass of a stage that sits at its lower end: engines, thrust frame, tail
FLANK = 0.7  # push of a stream square to a long smooth cylinder at the size of a rocket (Reynolds number above ten million)
# NASA standard of 2008 (TM-2008-215633, 2.3.13): a gust that no balloon shows
GUST = 9.0  # m/s above 1,000 m; 6 m/s below 300 m
WITH_SHEAR = 0.85  # its share when it comes on top of a wind that changes with height


@dataclass(frozen=True, slots=True)
class Piece:
    stage: int  # number in the vehicle; -1: what it carries
    low: float  # m above the lower edge of the rocket
    high: float
    radius: float
    count: int = 1  # boosters
    ring: float = 0.0  # their distance from the axis
    tanks: tuple[tuple[float, float, float], ...] = ()  # share of the propellant, lower and upper edge as shares of the length


@dataclass(frozen=True, slots=True)
class Body:
    pieces: tuple[Piece, ...]
    top: float
    jet: float  # where the engines swing
    slope: float = 0.0  # push of the air per radian and frontal area, measured; 0: reckoned from the shape
    centre: float = 0.0  # where it acts, m

    @property
    def radius(self) -> float:
        return max(p.radius for p in self.pieces if not p.ring)


# Which tank is where: share of the propellant, and its place in the stage. Oxygen is the heavier part; in stages for the ground it mostly
# stands above the kerosene or the hydrogen, in hydrogen stages for space below it, and in those for methane below as well.
TWO = {"lox/rp1": ((0.30, 0.22, 0.47), (0.70, 0.51, 0.97)), "lox/lh2": ((0.145, 0.10, 0.68), (0.855, 0.72, 0.95)), "lox/lh2 above": ((0.85, 0.20, 0.42), (0.15, 0.45, 0.95)),
       "lox/ch4": ((0.78, 0.10, 0.60), (0.22, 0.62, 0.95)), "nto/udmh": ((0.36, 0.15, 0.45), (0.64, 0.50, 0.92)), "solid": ((1.0, 0.05, 0.95),)}
DENSE = {"lox/lh2": 360.0, "lox/rp1": 1020.0, "lox/ch4": 830.0, "nto/udmh": 1180.0, "solid": 1700.0}  # kg/m³, both propellants together


def _figure(f: dict[str, Any], key: str) -> float | None:
    v = (f.get(key) or {}).get("value")
    return float(v) if v is not None else None


def read(entry: dict[str, Any], *, load: float = 0.0, wide: float = 0.0) -> Body:
    """The pieces of a rocket of the register, one above the other. Lengths that are not published follow from the propellant. `load`: how tall
    that is which it carries without a fairing, m; `wide`: how wide."""
    stages, f = entry["stages"], entry["figures"]
    broad = _figure(f, "diameter_m") or 3.5
    sizes: list[tuple[float, float]] = []
    for s in stages:
        g = s["figures"]
        r = (_figure(g, "diameter_m") or broad) / 2
        fuel = _figure(g, "propellant_kg") or 1000.0
        sizes.append((_figure(g, "length_m") or 1.18 * fuel / DENSE.get(s["propellants"], 900.0) / (math.pi * r * r) + 1.6 * r, r))
    main = [i for i, s in enumerate(stages) if s["role"] != "booster"]
    nose = load or _figure(f, "fairing_length_m") or 2.4 * (_figure(f, "fairing_diameter_m") or broad)
    whole = _figure(f, "height_m")
    body = sum(sizes[i][0] for i in main)
    # published lengths often count the ring between two stages twice; with its fairing the rocket has its published height
    share = min(1.0, max(0.6, (whole - (_figure(f, "fairing_length_m") or nose)) / body)) if whole and not load else 1.0
    pieces, z = [], 0.0
    for i in main:
        long, r = sizes[i]
        fuel = stages[i]["propellants"]
        pieces.append(Piece(i, z, z + long * share, r, tanks=TWO.get(f"{fuel} above" if pieces else fuel) or TWO.get(fuel, TWO["nto/udmh"])))
        z += long * share
    for i, s in enumerate(stages):
        if s["role"] == "booster":
            long, r = sizes[i]
            pieces.append(Piece(i, 0.0, long, r, int(s.get("count") or 1), pieces[0].radius + r, TWO.get(s["propellants"], TWO["nto/udmh"])))
    # the only rocket whose forces from the side were read from a wind tunnel, at twice the speed of sound (NASA TM X-53770, figure 22a)
    tunnel = {"slope": 4.41, "centre": 49.2} if entry.get("id") == "saturn-v" else {}
    r = (wide or (_figure(f, "fairing_diameter_m") if not load else None) or broad) / 2
    pieces.append(Piece(-1, z, z + nose, r))
    return Body(tuple(pieces), z + nose, 5.4 if tunnel else 0.5 * pieces[0].radius, **tunnel)


def weigh(v: Vehicle, b: Body, left: dict[int, float], *, aboard: bool = True) -> tuple[float, float, float]:
    """Mass, height of its centre, and how hard it is to turn (kg m²). `left`: share of the propellant that a stage still has; stages that are
    not named are gone."""
    rows: list[tuple[float, float, float]] = []  # mass, height, its own turning
    for p in b.pieces:
        h, r2 = p.high - p.low, p.radius**2
        if p.stage < 0:
            m = v.payload + v.fairing if aboard else 0.0
            rows.append((m, p.low + 0.4 * h, m * (h * h / 18 + r2 / 4)))
            continue
        if p.stage not in left:
            continue
        s = v.stages[p.stage]
        n = s.count
        rows.append((n * s.dry * ENGINES, p.low + 0.08 * h, n * s.dry * ENGINES * (r2 / 4 + p.ring**2 / 2)))
        rows.append((n * s.dry * (1 - ENGINES), p.low + 0.5 * h, n * s.dry * (1 - ENGINES) * (h * h / 12 + r2 / 2 + p.ring**2 / 2)))
        f = left[p.stage]
        for share, lower, upper in p.tanks:
            full = 1.0 if s.solid else f  # a solid burns from the inside outwards over its whole length; a tank empties from the top
            m = n * s.propellant * f * share
            high = (upper - lower) * h * full
            rows.append((m, p.low + lower * h + high / 2, m * (high * high / 12 + r2 / 4 + p.ring**2 / 2)))
    mass = sum(m for m, _, _ in rows)
    centre = sum(m * z for m, z, _ in rows) / mass
    return mass, centre, sum(i + m * (z - centre) ** 2 for m, z, i in rows)


def pushed(b: Body, present: set[int], aboard: bool = True) -> tuple[float, float, float, float]:
    """What the air does from the side: push per radian on the frontal area, and where; the area of the flank, and its middle."""
    if b.slope:
        flank = [(2 * p.radius * (p.high - p.low), (p.high + p.low) / 2) for p in b.pieces]
        area = sum(a for a, _ in flank)
        return b.slope, b.centre, area, sum(a * z for a, z in flank) / area
    front = math.pi * b.radius**2
    here = [p for p in b.pieces if (p.stage in present or (p.stage < 0 and aboard))]
    rows, flank = [], []
    line = sorted((p for p in here if not p.ring), key=lambda p: -p.high)
    before = 0.0
    for p in line:  # from the nose down: every place where the body grows
        grown = math.pi * p.radius**2 - before
        at = p.high - (0.4 * (p.high - p.low) if before == 0 else 0.0)
        rows.append((2 * grown / front, at))
        before = math.pi * p.radius**2
        flank.append((2 * p.radius * (p.high - p.low), (p.high + p.low) / 2))
    for p in here:
        if p.ring:
            rows.append((2 * p.count * math.pi * p.radius**2 / front, p.high - 1.5 * p.radius))
            seen = min(p.count, 2)  # of a ring of boosters two are seen from the side
            flank.append((seen * 2 * p.radius * (p.high - p.low), (p.high + p.low) / 2))
    slope = sum(a for a, _ in rows)
    area = sum(a for a, _ in flank)
    return slope, sum(a * z for a, z in rows) / slope, area, sum(a * z for a, z in flank) / area


def side(b: Body, present: set[int], q: np.ndarray, angle: np.ndarray, aboard: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """The push from the side, N, and the height at which it acts. `angle` in radians between the axis and the stream."""
    slope, at, area, middle = pushed(b, present, aboard)
    front = math.pi * b.radius**2
    a = q * front * slope * np.sin(angle) * np.cos(angle)
    c = q * area * FLANK * np.sin(angle) ** 2 if not b.slope else 0.0 * q
    whole = np.maximum(a + c, 1e-9)
    return a + c, (a * at + c * middle) / whole


def gust(height: np.ndarray) -> np.ndarray:
    """The standard gust at a height above the ground, on top of a wind with shear, m/s."""
    return np.asarray(np.interp(height, [300.0, 1000.0], [6.0, GUST]) * WITH_SHEAR)


def burning(v: Vehicle, spent: np.ndarray) -> list[dict[int, float]]:
    """What is left in every stage while the first ones burn, by the mass that has gone since lift-off."""
    first = [i for i, s in enumerate(v.stages) if s.role in ("booster", "core")] or [0]
    flow = {i: v.stages[i].thrust * v.stages[i].count / max(v.stages[i].isp, 1.0) for i in first}
    whole = sum(flow.values())
    out = []
    for m in spent:
        left = {i: 1.0 for i in range(len(v.stages))}
        for i in first:
            left[i] = max(0.0, 1.0 - float(m) * flow[i] / whole / (v.stages[i].propellant * v.stages[i].count))
        out.append(left)
    return out


def swing(v: Vehicle, b: Body, t: np.ndarray, mass: np.ndarray, thrust: np.ndarray, q: np.ndarray, slant: np.ndarray, *, share: float = 1.0) -> np.ndarray:
    """How far the engines swing to hold the rocket against the air, degrees, for every moment of a climb while its first stage burns.
    `slant`: angle between rocket and stream, degrees; `share`: part of the thrust that can be swung."""
    out = np.zeros(len(t))
    present = set(range(len(v.stages)))
    for i, left in enumerate(burning(v, mass[0] - mass)):
        if thrust[i] <= 0:
            continue
        _, centre, _ = weigh(v, b, left)
        n, at = side(b, present, q[i:i + 1], np.radians(slant[i:i + 1]))
        turn = float(n[0]) * (float(at[0]) - centre) / (share * thrust[i] * (centre - b.jet))
        out[i] = math.degrees(math.asin(max(-1.0, min(1.0, turn))))
    return out


# -- the first seconds, beside the tower ------------------------------------------------------------------------------------------------------

STIFF, CALM = 0.9, 0.8  # how fast and how evenly the steering brings the rocket upright: turning frequency (rad/s) and damping; usual for large rockets
SHEAR = 0.52  # NASA TM-2008-215633, 2.1: the wind near the ground grows with height to the power 0.52 · u^(-3/4), u at 18.3 m
MAST = 18.3


def near_ground(at_ten: float, z: np.ndarray | float) -> np.ndarray:
    """The wind by height above the ground, up to some 300 m, from that at 10 m."""
    u = max(abs(at_ten), 0.3)
    k = 0.25
    for _ in range(20):
        k = min(SHEAR * max(u * (MAST / 10) ** k, 0.5) ** -0.75, 0.6)
    return np.asarray(at_ten * (np.maximum(z, 1.0) / 10.0) ** k)


@dataclass(slots=True)
class Rise:
    """The first seconds: moments, height of the lower edge above the pad, its way sideways (east, north), and the lean (east, north, radians)."""

    t: np.ndarray
    height: np.ndarray
    aside: np.ndarray
    lean: np.ndarray
    swing: float  # the greatest engine angle, degrees


def rise(v: Vehicle, b: Body, east: float, north: float, *, gusty: float = 1.0, lean: tuple[float, float, float, float] | None = None, until: float = 300.0, share: float = 1.0) -> Rise:
    """Straight up in the wind near the ground (at 10 m, towards east and north). `gusty`: how much stronger than the mean it blows all the time.
    `lean`: a wanted lean, degrees towards east and north, between two moments, as the Saturn V leaned away from its tower."""
    left = {i: 1.0 for i in range(len(v.stages))}
    mass, centre, turning = weigh(v, b, left)
    first = [s for s in v.stages if s.role in ("booster", "core")] or [v.stages[0]]
    thrust = sum((s.thrust_sea or s.thrust) * s.count * (s.peak if s.solid else 1.0) for s in first)
    flow = sum(s.thrust * s.count / (s.isp * 9.80665) for s in first)
    present = set(left)
    slope, _, area, middle = pushed(b, present)
    front = math.pi * b.radius**2
    dt, t, z, w = 0.05, 0.0, 0.0, 0.0
    x, u, a, o = np.zeros(2), np.zeros(2), np.zeros(2), np.zeros(2)  # way, speed, lean, turning
    blow = np.array([east, north]) * gusty
    strength = float(np.linalg.norm(blow))
    to = blow / strength if strength else blow
    rows = [(t, z, x.copy(), a.copy())]
    greatest = 0.0
    arm = centre - b.jet
    while z < until and t < 60:
        g = 9.80665
        m = mass - flow * t
        up = thrust / m - g
        if up <= 0:
            break
        air = float(near_ground(strength, z + centre)) * to - u  # against the stream along it
        s = math.hypot(float(np.linalg.norm(air)), w)
        across = float(np.linalg.norm(air))
        q = 0.6 * s * s
        sin = across / s if s > 1e-6 else 0.0
        push = q * (area * FLANK * sin * sin + front * slope * sin * math.sqrt(1 - sin * sin))
        force = push * (air / across) if across > 1e-6 else np.zeros(2)
        wanted = np.zeros(2)
        if lean and lean[2] <= t:
            on = min((t - lean[2]) / 1.25, 1.0) - (min(max(t - lean[3], 0.0) / 1.25, 1.0))
            wanted = np.radians(np.array(lean[:2])) * max(on, 0.0)
        need = -(STIFF**2 * (a - wanted) + 2 * CALM * STIFF * o) * turning - force * (middle - centre)  # turning moment asked of the engines
        angle = np.clip(need / (share * thrust * arm), -0.09, 0.09)
        greatest = max(greatest, math.degrees(float(np.linalg.norm(angle))))
        o = o + (share * thrust * arm * angle + force * (middle - centre)) / turning * dt
        a = a + o * dt
        u = u + (thrust * a - share * thrust * angle + force) / m * dt  # engines swung one way push the tail the other way
        x = x + u * dt
        w += up * dt
        z += w * dt
        t += dt
        rows.append((t, z, x - a * centre, a.copy()))
    return Rise(np.array([r[0] for r in rows]), np.array([r[1] for r in rows]), np.array([r[2] for r in rows]), np.array([r[3] for r in rows]), greatest)


def clearance(r: Rise, b: Body, towers: list[dict[str, Any]], stands: float) -> list[dict[str, Any]]:
    """How near the rocket comes to each tower while it passes it. `stands`: height of its lower edge above the ground on the pad."""
    out = []
    for w in towers:
        place, half, top = np.array([float(w["e"]), float(w["n"])]), float(w.get("w") or 6.0) / 2, float(w["h"])
        still = float(np.linalg.norm(place)) - half - b.radius
        best, when = still, 0.0
        for t, z, x, a in zip(r.t, r.height, r.aside, r.lean, strict=True):
            low, high = stands + z, min(stands + z + b.top, top)
            if low >= top:
                break
            for h in (low, high):  # it is straight, so one of its two ends is the nearest
                at = x + a * (h - low)
                gap = float(np.linalg.norm(place - at)) - half - b.radius
                if gap < best:
                    best, when = gap, float(t)
        gone = next((float(t) for t, z in zip(r.t, r.height, strict=True) if stands + z > top), None)
        out.append({"name": w["name"], "still": round(still, 1), "least": round(best, 1), "at_s": round(when, 1), "past_s": round(gone, 1) if gone is not None else None, "top_m": round(top, 1)})
    return out
