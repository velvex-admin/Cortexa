"""What is possible: every day of departure, every length of the ways and of the stay, with and without Venus (D-129).

For the ship of the plan the mass before it leaves and the dose of the crew are worked out for some millions of journeys. Shown are those that nothing beats:
whoever wants less of the one must accept more of the other. The single journey is then calculated in full by `run.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from math import ceil, sqrt
from typing import Any

import numpy as np

from cortexa.expedition import people, travel
from cortexa.expedition.run import DIRECT, SUPPER
from cortexa.flight import orbits
from cortexa.flight.aboard import CAREER, FOOD, OXYGEN, WATER
from cortexa.flight.ascent import SHAPE, WEIGHT
from cortexa.operating.upkeep import spares

STEP = 20.0  # days between two departures, and between two lengths of a way
WAYS = np.arange(100.0, 401.0, STEP)
STAYS = np.array([20.0, 40.0, 60.0, 100.0, 200.0, 300.0, 400.0, 460.0, 500.0, 540.0, 580.0, 620.0, 700.0])
PASSES = 14  # days of the passage of Venus that are tried on each way
FAR = 5600.0  # last day of departure: spring of 2042


def _legs(sky: travel.Skies, a: str, b: str, starts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Speed against the planet that is left, against the one that is reached, and what the engines add on the way (0 without Venus)."""
    d, w = (x.ravel() for x in np.meshgrid(starts, WAYS, indexing="ij"))
    s, e = sky._all(a, d), sky._all(b, d + w)
    v1, v2 = orbits.lambert(travel.SUN, s[:, :3], e[:, :3], w * travel.DAY)
    shape = (len(starts), len(WAYS))
    return np.linalg.norm(v1 - s[:, 3:], axis=1).reshape(shape), np.linalg.norm(v2 - e[:, 3:], axis=1).reshape(shape), np.zeros(shape)


def _past(sky: travel.Skies, a: str, b: str, starts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The same past Venus, on the day of the passage that costs least."""
    share = np.linspace(0.15, 0.85, PASSES)
    d, w, x = (q.ravel() for q in np.meshgrid(starts, WAYS, share, indexing="ij"))
    when = np.round(x * w / 5) * 5
    s, m, e = sky._all(a, d), sky._all("venus", d + when), sky._all(b, d + w)
    v1, v2 = orbits.lambert(travel.SUN, s[:, :3], m[:, :3], when * travel.DAY)
    w1, w2 = orbits.lambert(travel.SUN, m[:, :3], e[:, :3], (w - when) * travel.DAY)
    burn, _ = travel.swing(np.nan_to_num(v2 - m[:, 3:], nan=1e6), np.nan_to_num(w1 - m[:, 3:], nan=-1e6))
    out, into = np.linalg.norm(v1 - s[:, 3:], axis=1), np.linalg.norm(w2 - e[:, 3:], axis=1)
    whole = np.nan_to_num(out**2 / 2e4 + into**2 / 2e4 + burn, nan=9e15).reshape(len(starts), len(WAYS), PASSES)  # far speeds count by their square: near the planets they cost little
    i = whole.argmin(axis=2)[..., None]
    pick = lambda y: np.take_along_axis(np.nan_to_num(y, nan=9e6).reshape(whole.shape), i, axis=2)[..., 0]  # noqa: E731
    return pick(out), pick(into), pick(burn)


def _burns(world: str, orbit: tuple[float, float], far: np.ndarray) -> np.ndarray:
    g, (r, top) = WEIGHT[world], orbit
    return np.nan_to_num(np.sqrt(far**2 + 2 * g / r) - sqrt(2 * g / r - 2 * g / (r + top)), nan=9e9)


def possible(v: dict[str, Any], sky: travel.Skies, tell: Callable[[float, str], None] = lambda *_: None, far: float = FAR) -> dict[str, Any]:
    if v["drive"] == "hybrid":
        return {"rows": [], "picks": [], "text": "This search is made for engines that push hard. For electric engines the path under little thrust would have to be sought for every single journey."}
    orbit, around, high = travel.mars_orbit(v["orbit"]), travel.ORBITS[v["begins"]], travel.ORBITS["high"]
    starts = np.arange(0.0, far + 1, STEP)
    later = np.arange(0.0, far + WAYS[-1] + STAYS[-1] + 1, STEP)
    tell(0.05, "The ways there")
    there = [_legs(sky, "earth", "mars", starts), _past(sky, "earth", "mars", starts)]
    tell(0.3, "The ways home")
    home = [_legs(sky, "mars", "earth", later), _past(sky, "mars", "earth", later)]
    tell(0.75, "The ship for each journey")
    c = v["isp"] * travel.G0
    leaves = [(_burns("earth", around, o), _burns("mars", orbit, i) + 0 * b, b) for o, i, b in there]
    direct = v["ends"] == "direct"
    fast = [np.sqrt(i**2 + 2 * WEIGHT["earth"] / 6.5e6) > DIRECT for _, i, _ in home]
    comes = [(_burns("mars", orbit, o), np.where(f, 9e9, 0.0) if direct else _burns("earth", high, i), b) for (o, i, b), f in zip(home, fast, strict=True)]
    each = (OXYGEN * (1 - v["oxygen_back"] / 100) + WATER * (1 - v["water_back"] / 100) + FOOD) * SUPPER * (1 + v["food_more"] / 100)
    above, days = max(v["crew"] - v["down"], 0.0), np.arange(200.0, 1601.0, 200.0)
    parts = np.array([spares(d, v["sure"] / 100)[0] for d in days])
    dead, tanks, crew = v["house"] * 1000 + v["capsule"] * 1000, v["tanks"] / 100, v["crew"]
    left = people.cover(v.get("cover", 0.0), v.get("outside", 3.0))
    # the dose as a sum over days, so that each journey is two differences
    grid = np.arange(0.0, later[-1] + WAYS[-1] + STEP, STEP)
    calm = np.array([people.quiet(d + STEP / 2) for d in grid])
    low, more = zip(people.DOSE["deep"][:2], people.DOSE["mars"][:2], strict=True)
    deep, ground = (np.r_[0.0, np.cumsum(STEP * (a + (b - a) * calm))] for a, b in ((low[0], more[0]), (low[1] * left, more[1] * left)))

    def grows(m: np.ndarray, speed: np.ndarray) -> np.ndarray:
        rest = 1 - (1 + tanks) * (1 - np.exp(-np.minimum(speed, 1e6) / c))
        return np.where(rest > 0.02, m / np.maximum(rest, 0.02), np.inf)
    rows: list[tuple[float, ...]] = []
    g, s, b = np.meshgrid(np.arange(len(WAYS)), np.arange(len(STAYS)), np.arange(len(WAYS)), indexing="ij")
    whole = WAYS[g] + STAYS[s] + WAYS[b]
    spare = np.interp(whole, days, parts)
    for i, day in enumerate(starts):
        arrive = i + (WAYS[g] / STEP).astype(int)
        away = arrive + (STAYS[s] / STEP).astype(int)
        gets = (deep[arrive] - deep[i]) + (ground[away] - ground[arrive]) + (deep[away + (WAYS[b] / STEP).astype(int)] - deep[away])
        best = None
        for j, (h1, h2, h3) in enumerate(comes):
            m = grows(dead + spare, h2[away, b])
            m = grows(m, h3[away, b]) + each * crew * WAYS[b]
            m = grows(m, h1[away, b]) + each * above * STAYS[s]
            for k, (t1, t2, t3) in enumerate(leaves):
                if j and k:
                    continue
                n = grows(m, t2[i, g])
                n = grows(n, t3[i, g]) + each * crew * WAYS[g]
                n = grows(n, t1[i, g])
                best = (n, np.full(n.shape, j - k)) if best is None else (np.minimum(best[0], n), np.where(n < best[0], j - k, best[1]))
        assert best is not None
        # of each departure only what nothing of the same day beats
        order = np.argsort(best[0], axis=None)
        least = np.inf
        for q in order:
            mass, d = best[0].flat[q], gets.flat[q]
            if not np.isfinite(mass) or mass > 5e6:
                break
            if d < least - 5:
                least = d
                rows.append((float(day), float(WAYS[g.flat[q]]), float(STAYS[s.flat[q]]), float(WAYS[b.flat[q]]), float(best[1].flat[q]), float(mass), float(d)))
    tell(0.95, "What nothing beats")
    full = 1 + 0.6 * v["ship_more"] / 100
    out = [{"wait": r[0], "go": r[1], "stay": r[2], "back": r[3], "past": {0: "no", 1: "home", -1: "out"}[int(r[4])], "mass": round(r[5] * full), "launches": ceil(r[5] * full / 1000 / v["lift"]), "dose": round(r[6]), "days": round(r[1] + r[2] + r[3])} for r in rows]
    front, least = [], np.inf
    for r in sorted(out, key=lambda r: (r["mass"], r["dose"])):
        if r["dose"] < least - 4:
            least = r["dose"]
            front.append(r)
    keeps = min((r for r in out if r["dose"] <= CAREER), key=lambda r: r["mass"], default=None)
    allowed = [r for r in out if r["dose"] <= v["dose"] and r["launches"] <= v["launches"]]
    picks = [("lightest", "The lightest ship of all", min(out, key=lambda r: r["mass"], default=None)), ("career", f"The lightest that keeps NASA's {CAREER:g} mSv", keeps), ("dose", "The least radiation within your launches", min((r for r in out if r["launches"] <= v["launches"]), key=lambda r: r["dose"], default=None)),
             ("short", "The shortest within your launches and your dose", min(allowed, key=lambda r: (r["days"], r["mass"]), default=None))]
    each_day = {}
    for r in out:
        if r["wait"] not in each_day or r["mass"] < each_day[r["wait"]]["mass"]:
            each_day[r["wait"]] = r
    text = (f"NASA's {CAREER:g} mSv can be kept: {keeps['launches']} launches for the ship, {keeps['days']} days away, setting out on day {keeps['wait']:g}." if keeps else f"With this ship and this house no journey keeps NASA's {CAREER:g} mSv. The least is {min((r['dose'] for r in out), default=0)}.") if out else "With this drive no journey can be made."
    return {"rows": front, "picks": [{"id": i, "name": n, **r} if r else {"id": i, "name": n, "none": True} for i, n, r in picks], "days": [{"day": d, "mass": r["mass"], "dose": r["dose"], "past": r["past"]} for d, r in sorted(each_day.items())], "text": text, "looked": int(len(starts) * whole.size * 3)}
