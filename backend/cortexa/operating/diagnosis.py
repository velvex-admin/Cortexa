"""Finding the cause of a fault from the measured values alone (D-89).

What is measured is compared with what would be measured if nothing were wrong. From the first day on which the two differ by
more than the instruments can err, every possible fault is laid into the calculation, its size fitted, and what it would give
is compared with the readings. The cause is the fault that explains all of them. Where two explain them equally well, both are
named, and the value that would tell them apart.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from typing import Any

import numpy as np

from cortexa.operating import faults as breaks
from cortexa.operating.base import Channel, Model, Result

WINDOWS = (20, 70)  # days of readings that are compared; more of them only where the first do not decide
EQUAL = 1.5  # two causes are told apart when one leaves half as much again unexplained
GOOD = 1.0  # readings differ from a true cause by less than their own error

LIMITS = [
    "The search compares the readings with the calculation from which they came. It shows that the method separates the causes; real machines also differ from their calculation when nothing is wrong.",
    "One fault at a time is sought. Two at once are only noticed, not named.",
    "Only the listed faults are tried. A cause that is not among them cannot be found.",
]

Tell = Callable[[float, str], None]


def readings(r: Result) -> dict[str, np.ndarray]:
    """What the instruments show: each value to the nearest step that they can tell."""
    return {id: np.round(c.y / c.exact) * c.exact for id, c in r.channels.items()}


def strange(seen: dict[str, np.ndarray], well: Result) -> tuple[int | None, list[str]]:
    """The first day on which a reading leaves the expected value by more than its error, and all values that do in the days after it."""
    off = {id: np.abs(seen[id] - c.y) > 1.5 * c.exact for id, c in well.channels.items()}
    first = min((int(np.argmax(o)) for o in off.values() if o.any()), default=None)
    if first is None:
        return None, []
    return first, [id for id, o in off.items() if o[first:first + WINDOWS[0]].any()]


def _apart(seen: dict[str, np.ndarray], first: int, channels: dict[str, Channel]) -> tuple[float, dict[str, float]]:
    """How far a course lies from the readings, in errors of the instruments: over all values, and for each."""
    each = {id: float(np.sqrt(np.mean(np.minimum(np.abs(seen[id][first:first + len(c.y)] - c.y) / c.exact, 1e3) ** 2))) for id, c in channels.items()}
    return float(np.sqrt(np.mean([x * x for x in each.values()]))), each


def find(m: Model, seen: dict[str, np.ndarray], tell: Tell = lambda f, t: None) -> dict[str, Any]:
    """The causes that could explain the readings, the best first."""
    known = m.plan["faults"]  # faults that are already named in the plan belong to what is expected
    well = m.run(known)
    first, odd = strange(seen, well)
    if first is None:
        return {"day": None, "odd": [], "causes": [], "text": "Every reading agrees with what is expected. No fault can be seen in these values."}
    every = [(p, f) for p in m.plan["parts"] for f in breaks.fitting(p)]
    last = first + 1

    def misses(p: dict[str, Any], f: breaks.Fault, size: float, day: int) -> tuple[float, dict[str, float]]:
        r = m.run([*known, {"day": day, "part": p["id"], "fault": f.id, "size": size, "lasts": 0}], min(first, day), last, well, m.group(p["id"]))
        cut = max(first - day, 0)
        return _apart(seen, first, {id: replace(c, y=c.y[cut:]) for id, c in r.channels.items()})

    def best(p: dict[str, Any], f: breaks.Fault, day: int, around: float | None = None) -> tuple[float, float]:
        """The size with the least left over: a coarse row over the whole range, then closer and closer."""
        if around is not None:
            row = np.unique(np.clip(np.array([0.7, 0.85, 1.0, 1.15, 1.3]) * around, f.low, f.high))
        elif f.adds or f.high > 100:
            usual = breaks.usual(p, f)
            row = np.geomspace(max(f.low, usual / 100), min(f.high, usual * 100), 9)
        else:
            row = np.linspace(f.low, f.high, 8)
        size, least = float(row[0]), np.inf
        for _ in range(3):
            miss = [misses(p, f, float(s), day)[0] for s in row]
            k = int(np.argmin(miss))
            if miss[k] < least:
                size, least = float(row[k]), miss[k]
            row = np.linspace(row[max(k - 1, 0)], row[min(k + 1, len(row) - 1)], 6)
        return size, least

    tried: list[tuple[float, dict[str, Any], breaks.Fault, float, int]] = []
    left = 0.0
    for turn, window in enumerate(WINDOWS):
        last = min(first + window, m.days)
        left, _ = _apart(seen, first, {id: replace(c, y=c.y[first:last]) for id, c in well.channels.items()})
        found = []
        for k, (p, f) in enumerate(every):
            tell((turn + k / len(every)) / len(WINDOWS), f"Trying: {p['name']}, {f.name.lower()}")
            size, least = best(p, f, first)
            day = first
            if least < 5:  # a fault may have begun some days before it could be seen
                for early in (1, 2, 4, 8, 16):
                    if first - early < 1 or least < 0.35:
                        break
                    s, x = best(p, f, first - early, size)
                    if x < least:
                        least, size, day = x, s, first - early
            if least < 0.7 * left:  # otherwise it explains no more than no fault at all
                found.append((least, p, f, size, day))
        tried = sorted(found, key=lambda x: x[0]) or tried
        close = [(p, f) for least, p, f, _, _ in tried if least < max(tried[0][0], 0.5) * EQUAL]
        if len(close) < 2 or last == m.days:
            break
        every = close  # more days of readings may tell the rest apart
    if not tried:
        return {"day": first, "odd": [{"id": id, "name": well.channels[id].name} for id in odd], "causes": [], "sure": False, "unexplained": round(left, 1),
                "text": f"From day {first} on, {len(odd)} of the values differ from what is expected, but no single fault explains them. There may be two faults at once."}

    causes = []
    for least, p, f, size, day in tried[:6]:
        _, each = misses(p, f, size, day)
        causes.append({"part": p["id"], "name": p["name"], "fault": f.id, "what": f.name, "about": f.about, "size": float(f"{size:.2g}"), "unit": f.unit, "day": day, "left": round(least, 2),
                       "against": sorted(((id, round(x, 1)) for id, x in each.items() if x > 2), key=lambda x: -x[1])[:4]})
    top = causes[0]
    equal = [c for c in causes[1:] if c["left"] < max(top["left"], 0.5) * EQUAL]
    names = {id: (f"{next(q['name'] for q in m.plan['parts'] if q['id'] == c.part)}: {c.name.lower()}" if c.part else c.name) for id, c in well.channels.items()}
    text = f"From day {first} on, {len(odd)} of {len(names)} values differ from what is expected. "
    if top["left"] > 3 * GOOD:
        text += f"No single fault explains them. The nearest is: {top['name']}, {top['what'].lower()}. There may be two faults at once."
    elif equal:
        text += "These values allow more than one cause: " + "; ".join(f"{c['name']}, {c['what'].lower()} (about {c['size']:g} {c['unit']})" for c in [top, *equal]) + "."
    else:
        text += f"The cause is: {top['name']}, {top['what'].lower()}, about {top['size']:g} {top['unit']}, since about day {top['day']}. It explains every value within the error of its instrument." if top["left"] <= GOOD else \
            f"The most likely cause is: {top['name']}, {top['what'].lower()}, about {top['size']:g} {top['unit']}, since about day {top['day']}. Small differences remain."
    return {"day": first, "odd": [{"id": id, "name": names[id]} for id in odd], "unexplained": round(left, 1), "causes": causes, "names": names, "text": text, "sure": not equal and top["left"] <= 3 * GOOD}


def drill(plan: dict[str, Any], number: int, m: Model | None = None) -> dict[str, Any]:
    """The fault of a numbered exercise. The same number is always the same fault; nothing is left to chance.
    With a model its size is raised until some instrument shows it, if any can."""
    every = [(p, f) for p in plan["parts"] for f in breaks.fitting(p)]
    # steps that share no factor with the length of the list reach every fault once before any comes again
    n = len(every)
    step = next(k for k in (7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43) if np.gcd(k, n) == 1)
    p, f = every[(number * step) % n]
    share = (0.6, 1.0, 0.8, 1.4)[number % 4]
    size = min(max(breaks.usual(p, f) * share, f.low), f.high if f.acts in ("dust", "leak") or f.adds else 95.0)
    day = 5 + (number * 17) % max(min(plan["days"] - 30, 120), 1) if plan["days"] > 40 else max(plan["days"] // 3, 1)
    out = {"day": int(day), "part": p["id"], "fault": f.id, "size": round(size, 1), "lasts": 0, "hidden": True}
    if m is not None:
        well, most = m.run(plan["faults"]), f.high if f.adds or f.high > 100 else 95.0
        while strange(readings(m.run([*plan["faults"], out])), well)[0] is None and out["size"] < most:
            out["size"] = round(min(out["size"] * 1.5, most), 1)
    return out
