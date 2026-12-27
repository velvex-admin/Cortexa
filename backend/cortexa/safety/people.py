"""People under the path: how many casualties are to be expected (D-115)."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.safety.fall import pieces

WHERE = "WorldPop, global mosaic 2020 at 1 km (CC BY 4.0), summed to tenths of a degree"
RATES = "NASA/TM-2017-219497: 0.021 failures for each liquid stage, 0.012 for each solid one"
LIQUID, SOLID = 0.021, 0.012
AIMED = 6500.0  # m/s over the ground: a stage let go so fast is taken to be aimed at the open sea, as the core stage of SLS is
CLEARED = 12.0  # km around the pad within which nobody is counted: an assumption, about one square of the table
# largest expected number of casualties that is allowed for one flight, by country of the rule
LIMITS: dict[str, tuple[float, str]] = {
    "US": (1e-4, "United States, 14 CFR 450.101: at most 1 in 10,000 a launch"), "JP": (1e-4, "Japan: at most 1 in 10,000"), "FR": (2e-5, "France, technical regulation: at most 1 in 50,000 for one victim"),
}
RULES = {"US": ("cape", "ksc", "ccsfs", "vandenberg", "wallops", "starbase", "kodiak", "mahia"), "JP": ("tanegashima", "uchinoura", "kii"), "FR": ("kourou", "csg")}


@lru_cache(maxsize=1)
def table() -> np.ndarray:
    """People in each tenth of a degree, from the north pole down and from 180° west on."""
    d = np.load(Path(__file__).parent / "people.npz")
    out = np.zeros(1800 * 3600)
    out[np.cumsum(d["gap"].astype(np.int64))] = d["people"].astype(float)
    return out.reshape(1800, 3600)


def dense(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """People for each square kilometre at a place, over about 11 km."""
    lat, lon = np.atleast_1d(np.asarray(lat, float)), np.atleast_1d(np.asarray(lon, float))
    i = np.clip(((90 - lat) * 10).astype(int), 0, 1799)
    j = ((lon + 180) * 10).astype(int) % 3600
    area = (111.32 / 10) ** 2 * np.cos(np.radians(90 - (i + 0.5) / 10))
    return np.asarray(table()[i, j] / np.maximum(area, 1.0))


def rule(place: str | None) -> tuple[float, str] | None:
    """None: this site has a country, and that country has published no number."""
    if not place:
        return LIMITS["US"][0], "For a place of your own Cortexa applies the number of the United States and Japan: at most 1 in 10,000"
    c = next((k for k, v in RULES.items() if place in v), None)
    return LIMITS.get(c or "")


def chance(stages: list[dict[str, Any]], record: tuple[float, float] | None, flown: int) -> list[float]:
    """How likely each stage is to fail in this flight, as an agency would take it: the general rates of each kind of stage; for one of the first five flights
    of a type as new rockets have failed; for a type with more than twenty flights its own record, if that is better."""
    from cortexa.faults.rule import YOUNG
    base = np.array([SOLID if s["solid"] else LIQUID for s in stages], float)
    n = (record[0] if record else 0) + flown
    whole = float(base.sum())
    if n < len(YOUNG):
        whole = max(whole, YOUNG[int(n)])
    elif record and n > 20:
        whole = min(whole, (max(record[0] - record[1], 0) + 1) / (n + 2))
    return list(base / base.sum() * whole)


def survives(speed: np.ndarray) -> np.ndarray:
    """The share of the hit area that reaches the ground when a stage breaks up at this speed. An assumption: all of it below 2.5 km/s, and seven percent
    from 7 km/s on, because the rest burns up; so much came down of the upper stage of a Delta II, whose pieces were found."""
    return np.asarray(np.exp(np.interp(speed, [2500.0, 7000.0], [0.0, np.log(0.07)])))


def expected(track: dict[str, Any], stages: list[dict[str, Any]], odds: list[float], drops: list[dict[str, Any]] | None = None, pad: tuple[float, float] | None = None) -> dict[str, Any]:
    """The sum over the climb: how likely it fails in this second, times the area in which its pieces hit, times the people who live there.
    `drops`: stages that come down as planned: name, dry_kg, lat, lon."""
    if not track["t"]:
        return {"casualties": 0.0, "worst": [], "over": 0.0}
    t, stage = np.array(track["t"]), np.array(track["stage"], int)
    people = dense(np.array(track["lat"]), np.array(track["lon"]))
    if pad:  # around the pad the range is cleared before a launch
        off = np.hypot(np.array(track["lat"]) - pad[0], (np.array(track["lon"]) - pad[1]) * math.cos(math.radians(pad[0]))) * 111.32
        people = np.where(off < CLEARED, 0.0, people)
    fast = np.array(track["speed"], float)
    dt = np.diff(np.append(t, min(t[-1] + (t[1] - t[0] if len(t) > 1 else 1.0), track["end"] + 1)))
    out = np.zeros(len(t))
    for i, s in enumerate(stages):
        mine = stage == i
        burn = float(dt[mine].sum())
        if not burn:
            continue
        above = sum(float(x["dry_kg"]) for x in stages[i:])
        # when nothing falls back any more, a failure harms nobody below: that share of the burn does not count here
        whole = float(s.get("burn_s") or burn)
        out[mine] = odds[i] * dt[mine] / max(whole, burn) * pieces(above)[1] * survives(fast[mine]) / 1e6 * people[mine]
    planned = []
    for d in drops or []:
        if float(d.get("speed") or 0) > AIMED:  # almost in orbit: a little more or less burn moves its place by thousands of kilometres, so its makers choose the sea
            planned.append({**d, "people_km2": 0.0, "casualties": 0.0, "aimed": True})
            continue
        around = float(dense(np.array([d["lat"] + a for a in (-0.25, 0, 0.25) for _ in range(3)]), np.array([d["lon"] + b for _ in range(3) for b in (-0.25, 0, 0.25)])).mean())
        planned.append({**d, "people_km2": round(around, 1), "casualties": around * pieces(float(d["dry_kg"]), full=False)[1] * float(survives(np.array(float(d.get("speed") or 0)))) / 1e6})
    worst = sorted(range(len(t)), key=lambda k: -out[k])[:3]
    return {"casualties": float(out.sum() + sum(p["casualties"] for p in planned)), "climb": float(out.sum()), "planned": planned, "inhabited_s": round(float(dt[people > 0.5].sum()), 1),
            "worst": [{"t": float(t[k]), "lat": track["lat"][k], "lon": track["lon"][k], "people_km2": round(float(people[k]), 1)} for k in worst if out[k] > 0]}
