"""A drive over the real ground of the Moon or Mars: the way with the least energy that is nowhere too steep, and what it costs.

The ground comes from the measured heights. Between its points it is taken as even; stones, small craters and loose spots are not
in the maps, so a real way is longer: Apollo 17 drove 11 and 14 percent farther by its counter than the way that was mapped later.
The forces on the wheels are those of the proving ground (`proving/rover.py`).
"""

from __future__ import annotations

import heapq
import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.proving import rover

SIDE = 161  # points along each side of the ground that is looked at
ROOM = 1.7  # how much wider that ground is than the straight way
STEEPEST = 45
AROUND = [(i, j) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2) if math.gcd(i, j) == 1]  # 16 directions
DETOUR = 1.12  # by how much the counter of Apollo 17 said more than the mapped way
EYE = 2.0  # m: height of the antennas above the ground on both ends


@dataclass(frozen=True, slots=True)
class Ground:
    lat: np.ndarray
    lon: np.ndarray
    height: np.ndarray
    step: float  # m between two points
    spacing: float  # m between two measured points of the map
    radius: float
    source: str

    @property
    def steep(self) -> np.ndarray:
        """Degrees of slope at every point."""
        a, b = np.gradient(self.height, self.step)
        return np.degrees(np.arctan(np.hypot(a, b)))


def costs(v: dict[str, Any], weight: float) -> tuple[np.ndarray, np.ndarray]:
    """Wh for each metre at slopes from -45 to 45 degrees along the way, with what the electronics use meanwhile; and only what the wheels use."""
    soil = rover.SOILS[v["ground"]]
    power = np.array([rover.drive(v, soil, weight, v["speed"], float(s)).power for s in range(-STEEPEST, STEEPEST + 1)])
    metres = v["speed"] * 1000.0  # an hour
    return (power + v["work_w"]) / metres, power / metres


def limit(v: dict[str, Any], weight: float) -> tuple[float, str]:
    """The steepest ground it may touch, and what sets it."""
    holds = rover.slope_at(v, rover.SOILS[v["ground"]], weight)
    ways = [(holds, "its wheels slip by a fifth"), (float(v["climb"]), "it is not to climb more")]
    if v.get("track") and v.get("base") and v.get("high"):
        ways.append((rover.overturns(v) * 0.6, "it is to keep far from falling over"))
    return min(ways)


def _cell(g: Ground, lat: float, lon: float) -> tuple[int, int]:
    far = np.hypot(g.lat - lat, ((g.lon - lon + 180) % 360 - 180) * math.cos(math.radians(lat)))
    i, j = np.unravel_index(int(np.argmin(far)), far.shape)
    return int(i), int(j)


def find(g: Ground, begin: tuple[int, int], end: tuple[int, int], cost: np.ndarray, most: float) -> list[tuple[int, int]] | None:
    """The cheapest way from point to point (A*). `cost`: Wh a metre for each degree of slope; nothing steeper than `most` is touched."""
    h, n = g.height, g.height.shape[0]
    free = g.steep <= most
    free[begin] = free[end] = True
    least = float(np.nanmin(cost[np.isfinite(cost)]))
    best = np.full(h.shape, np.inf)
    came: dict[tuple[int, int], tuple[int, int]] = {}
    best[begin] = 0.0
    heights, usable, price = h.tolist(), free.tolist(), cost.tolist()
    moves = [(i, j, math.hypot(i, j) * g.step) for i, j in AROUND]
    queue = [(0.0, begin)]
    done = np.zeros(h.shape, bool)
    while queue:
        _, at = heapq.heappop(queue)
        if at == end:
            way = [at]
            while at in came:
                at = came[at]
                way.append(at)
            return way[::-1]
        if done[at]:
            continue
        done[at] = True
        i, j = at
        here, spent = heights[i][j], best[at]
        for di, dj, far in moves:
            a, b = i + di, j + dj
            if not (0 <= a < n and 0 <= b < n) or not usable[a][b] or di % 2 == 0 and dj % 2 == 0:
                continue
            if abs(di) == 2 or abs(dj) == 2:  # no cutting across ground that is too steep
                if not usable[i + (di > 0) - (di < 0) if abs(di) == 2 else i][j + (dj > 0) - (dj < 0) if abs(dj) == 2 else j]:
                    continue
            up = heights[a][b] - here
            slope = math.degrees(math.atan2(up, far))
            if abs(slope) > most:
                continue
            k = slope + STEEPEST
            low = int(k)
            each = price[low] + (k - low) * (price[min(low + 1, 2 * STEEPEST)] - price[low])
            total = spent + each * math.hypot(far, up)
            if total < best[a, b]:
                best[a, b] = total
                came[(a, b)] = at
                heapq.heappush(queue, (total + least * math.hypot(a - end[0], b - end[1]) * g.step, (a, b)))
    return None


def sees(g: Ground, a: tuple[int, int], b: tuple[int, int]) -> bool:
    """Whether two antennas of two metres see each other over the ground, on a round world."""
    n = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
    if n < 2:
        return True
    s = np.linspace(0, 1, 2 * n + 1)[1:-1]
    i, j = a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])
    i0, j0 = np.minimum(i.astype(int), SIDE - 2), np.minimum(j.astype(int), SIDE - 2)
    u, w = i - i0, j - j0
    h = g.height
    there = (1 - u) * ((1 - w) * h[i0, j0] + w * h[i0, j0 + 1]) + u * ((1 - w) * h[i0 + 1, j0] + w * h[i0 + 1, j0 + 1])
    far = math.hypot(a[0] - b[0], a[1] - b[1]) * g.step
    line = h[a] + EYE + s * (h[b] - h[a]) - s * (1 - s) * far * far / 2 / g.radius
    return bool((there <= line).all())


def plan(g: Ground, v: dict[str, Any], gravity: float, begin: tuple[float, float], end: tuple[float, float]) -> dict[str, Any]:
    """`v`: a rover as the proving ground describes it, with the speed, the ground and the steepest slope that is wanted."""
    weight = (v["mass"] + v["cargo"]) * gravity
    most, why = limit(v, weight)
    if most <= 0.5:
        raise CortexaError("This rover does not move on such ground: its wheels only spin.")
    whole, wheels = costs(v, weight)
    a, b = _cell(g, *begin), _cell(g, *end)
    if a == b:
        raise CortexaError("Beginning and end lie on the same point of the map. Choose places farther apart.")
    steep = g.steep
    way = find(g, a, b, whole, most)
    straight = math.hypot(a[0] - b[0], a[1] - b[1]) * g.step
    out: dict[str, Any] = {"straight_m": round(straight), "most_deg": round(most, 1), "why_most": why, "step_m": round(g.step, 1), "spacing_m": round(g.spacing, 1), "source": g.source,
                           "ends": [round(float(steep[a]), 1), round(float(steep[b]), 1)]}
    if way is None:
        blocked = "the end itself lies" if steep[b] > most else "the beginning itself lies" if steep[a] > most else "everywhere between them the ground lies"
        return out | {"ok": False, "why": f"No way was found that is nowhere steeper than {most:.0f}°: {blocked} on steeper ground, as the map shows it."}
    i, j = np.array(way).T
    h = g.height[i, j]
    flat = np.hypot(np.diff(i), np.diff(j)) * g.step
    up = np.diff(h)
    each = np.hypot(flat, up)
    slope = np.degrees(np.arctan2(up, flat))
    use = np.interp(slope, np.arange(-STEEPEST, STEEPEST + 1), wheels) * each
    far = np.r_[0.0, np.cumsum(each)]
    hours = far[-1] / 1000 / v["speed"]
    seen = np.array([sees(g, a, p) for p in way])
    energy = np.r_[0.0, np.cumsum(use + v["work_w"] * each / 1000 / v["speed"])]
    away = np.hypot(i - a[0], j - a[1]) * g.step
    out |= {"ok": True, "why": "", "way_m": round(float(far[-1])), "counter_m": round(float(far[-1]) * DETOUR), "hours": round(hours, 2), "wheels_wh": round(float(use.sum()), 1), "energy_wh": round(float(energy[-1]), 1),
            "up_m": round(float(up[up > 0].sum()), 1), "down_m": round(float(-up[up < 0].sum()), 1), "steepest_deg": round(float(np.abs(slope).max()), 1), "farthest_m": round(float(away.max())),
            "seen": round(float(np.sum((seen[1:] & seen[:-1]) * each) / far[-1]), 3), "battery_wh": v["battery"], "spare_wh": round(v["battery"] - float(energy[-1]) * DETOUR, 1)}
    out["path"] = {"lat": np.round(g.lat[i, j], 6).tolist(), "lon": np.round(g.lon[i, j], 6).tolist(), "height": np.round(h, 1).tolist(), "far": np.round(far, 1).tolist(), "slope": np.round(np.r_[slope, slope[-1]], 1).tolist(),
                   "energy": np.round(energy, 1).tolist(), "seen": seen.astype(int).tolist()}
    return out


def square(lat: float, lon: float, wide: float, radius: float) -> tuple[np.ndarray, np.ndarray]:
    """Latitudes and longitudes of the points of a square on the ground: rows from north to south."""
    away = np.linspace(-wide / 2, wide / 2, SIDE)
    east, north = np.meshgrid(away, -away)
    la, lo = math.radians(lat), math.radians(lon)
    up, e = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]), np.array([-math.sin(lo), math.cos(lo), 0.0])
    p = up * radius + east[..., None] * e + north[..., None] * np.cross(up, e)
    return np.degrees(np.arctan2(p[..., 2], np.hypot(p[..., 0], p[..., 1]))), np.degrees(np.arctan2(p[..., 1], p[..., 0]))


@lru_cache(maxsize=1)
def littrow() -> dict[str, dict[str, Any]]:
    """The way of the Apollo rover from its lander to two stops of Apollo 17, over the ground as it was measured from orbit (`tools/derive/littrow.py`)."""
    v = rover.KIND.begin() | rover.APOLLO | {"mass": 210.0, "cargo": 490.0, "ground": "firm", "climb": 23.0, "battery": 8712.0, "work_w": 100.0, "track": None, "high": None}
    out = {}
    for name, x in json.loads(Path(__file__).with_name("littrow.json").read_text()).items():
        lat, lon = square(x["lat"], x["lon"], x["wide"], 1737400.0)
        g = Ground(lat, lon, np.array(x["height_dm"], float) / 10 + x["base"], x["wide"] / (SIDE - 1), x["spacing"], 1737400.0, x["source"])
        r = plan(g, v | {"speed": {"2": 6.8, "6": 6.6}[name]}, 1.622, tuple(x["lander"]), tuple(x["stop"]))
        out[name] = r | {"rises": r["path"]["height"][-1] - r["path"]["height"][0]}
    return out


REAL = ("apollo-lrv", "perseverance", "curiosity", "opportunity")  # rovers of the register whose figures suffice
FASTER = {"apollo-lrv": 8.0}  # km/h of a real drive, where the greatest speed is not the usual one
ASSUMED = [
    "The way is the one with the least energy over the measured heights, and nowhere steeper than the rover may go.",
    f"The counter of a real rover says more than the way on the map: {(DETOUR - 1) * 100:.0f} percent are added, between the 11 and 14 percent of Apollo 17.",
    f"Both antennas for the direct radio stand {EYE:g} m above the ground.",
]
LIMITS = [
    "Stones, small craters and loose spots that the maps do not show are not avoided.",
    "The rover drives at one speed. Turning, stopping to look, and driving blind or by itself are not calculated.",
    "Charging on the way, warmth and the night belong to the proving ground of the rover.",
    "Nothing here is approved for a real drive.",
]
