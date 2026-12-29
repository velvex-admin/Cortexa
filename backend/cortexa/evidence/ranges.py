"""A result with the uncertainty of what went into it (D-90).

Every value of an invention that is not a decision may lie in a range around the entered one. The same test is calculated for 256
combinations from these ranges, and once for each value at either end while the others stay. The combinations come from a fixed
series (Sobol) that fills the ranges evenly: the same inputs always give the same combinations and the same answer.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import numpy as np
from scipy.stats import qmc

from cortexa.proving.trials import Case

COMBINATIONS = 256
SERIES = 20261231  # which of the series is used: always the same one
ENOUGH = 0.95  # share of the combinations that must hold before a result counts as robust
# Half the width of a range where nobody has published one. An assumption of Cortexa, which the owner can change.
SHARE = {"published": 0.05, "measured": 0.10, "entered": 0.10, "estimate": 0.25}
STEP = {"°C": {"published": 2.0, "measured": 3.0, "entered": 3.0, "estimate": 5.0}, "°": {"published": 1.0, "measured": 2.0, "entered": 2.0, "estimate": 3.0},
        "dB": {"published": 0.5, "measured": 1.0, "entered": 1.0, "estimate": 2.0}}
STEP["dBi"] = STEP["dBm"] = STEP["dB"]
SURE = ("", "text", "MHz")  # units of what is counted, named or tuned
DECIDED = {  # set by a decision or held by a regulator, and therefore known
    "suit": ("pressure",),
    "rover": ("low_c", "high_c"),
    "habitat": ("kpa", "oxygen_pct", "low_c", "high_c"),
    "power": ("cleaned", "depth", "low_c", "high_c"),
    "plant": ("out_kpa", "ampere", "soil_c"),
    "relay": ("low_km", "high_km", "tilt", "perigee", "margin", "fastest", "far_margin", "far_fastest")}
BUILT = {"rover": ("base", "track", "wheel_d", "wheel_w", "area"), "habitat": ("across", "long", "thick_mm"), "power": ("area", "radiator"), "relay": ("dish",)}  # as large as it is drawn
DRAWN = 0.02
PEOPLE = {"suit": ("uptake", "work_w")}  # part of the task, but no two people are the same
OUTSIDE = (  # what the comparisons with measured places leave open
    ("outside.warmth", "Temperature of the surroundings", "K", 0.0, 8.0, "Largest usual difference from Curiosity, Viking and Diviner"),
    ("outside.light", "Sunlight", "%", 100.0, 8.0, "Comparison with NASA TM-102299 and the energy of Opportunity"),
    ("outside.wind", "Wind", "%", 100.0, 50.0, "The map gives averages over 300 km"))


@dataclass(frozen=True, slots=True)
class Input:
    id: str
    name: str
    unit: str
    value: float
    low: float
    high: float
    basis: str
    why: str


def inputs(j: Any, values: dict[str, Any], origins: dict[str, Any], wide: dict[str, float] | None = None, without: tuple[str, ...] = ()) -> list[Input]:
    """What is uncertain, and by how much. `wide`: half widths of the owner's own, in per cent of the value (in the unit itself for temperatures, angles and dB). `without`: fields that stand for what is not known at all."""
    wide, kind, out = wide or {}, j.KIND, []
    exact = (set(kind.aim) - set(PEOPLE.get(kind.id, ()))) | set(DECIDED.get(kind.id, ()))
    for f in kind.shown(values):
        v = values.get(f.id)
        if f.options or f.unit in SURE or f.id in without or (f.id in exact and f.id not in wide) or not isinstance(v, int | float) or v == 0:
            continue
        o = origins.get(f.id) or {}
        basis = o.get("basis") or f.basis or "entered"
        basis = basis if basis in SHARE else "estimate"
        steps = STEP.get(f.unit)
        half = steps[basis] if steps else SHARE[basis] * abs(v)
        why = {"published": "a published value", "measured": "a measured value", "entered": "a value that you entered", "estimate": "an estimate"}[basis]
        if f.id in BUILT.get(kind.id, ()):
            half, why = DRAWN * abs(v), "a dimension: built as it is drawn"
        if f.id in wide:
            half, why = (wide[f.id] if steps else wide[f.id] / 100 * abs(v)), "your own range"
        low, high = max(v - half, f.low if f.low is not None else -np.inf), min(v + half, f.high if f.high is not None else np.inf)
        ends = getattr(j, "NEVER_BELOW", {}).get(f.id)
        if ends is not None and v >= ends:
            low = max(low, ends)
        if f.unit in ("%", "share"):
            high = min(high, 100.0 if f.unit == "%" else 1.0)
        if high > low:
            out.append(Input(f.id, f.name, f.unit, float(v), float(low), float(high), basis, why))
    if not hasattr(j, "space"):
        out += [Input(id, name, unit, mid, mid - half, mid + half, "measured", why) for id, name, unit, mid, half, why in OUTSIDE if not (id == "outside.wind" and values.get("body") == "moon")]
    return out


def changed(case: Case, given: dict[str, float], ground_shift: Callable[[Any, float], Any]) -> Case:
    """A case with some of its values replaced."""
    c = case.course
    if "outside.warmth" in given and given["outside.warmth"]:
        c = replace(ground_shift(c, given["outside.warmth"]), facts=c.facts)
    light, wind = given.get("outside.light", 100.0) / 100, given.get("outside.wind", 100.0) / 100
    if light != 1 or wind != 1:
        c = replace(c, beam=c.beam * light, spread=c.spread * light, wind=c.wind * wind)
    return replace(case, course=c, values=case.values | {k: v for k, v in given.items() if not k.startswith("outside.")})


def combinations(spans: list[Input], n: int = COMBINATIONS) -> Any:
    """Always the same combinations of values from the ranges, spread evenly over all of them."""
    low, high = np.array([s.low for s in spans]), np.array([s.high for s in spans])
    return low + qmc.Sobol(len(spans), scramble=True, rng=SERIES).random(n) * (high - low) if spans else np.zeros((0, 0))


def calculate(j: Any, cases: list[Case], spans: list[Input], shift: Callable[[Any, float], Any], n: int = COMBINATIONS, tell: Callable[[float, str], None] = lambda _a, _b: None, alone: bool = True) -> dict[str, Any]:
    """Every case, for all combinations and, if `alone`, for each value alone."""
    def one(c: Case) -> Any:
        return j.day(c.values, c.course, dusty=c.dusty, harder=c.harder, leave=c.leave, **({"light": c.light} if c.light is not None else {}))

    points = combinations(spans, n)
    out, total = [], len(cases) * (len(points) + (2 * len(spans) if alone else 0) + 1)
    done = 0

    def step(text: str) -> None:
        nonlocal done
        done += 1
        if done % 16 == 0:
            tell(done / total, text)

    for case in cases:
        base = one(case)
        names = [k.id for k in base.checks]
        single = {k.id: k for k in base.checks}
        passes, margins, held = {k: np.ones(len(points), bool) for k in names}, {k: np.full(len(points), np.nan) for k in names}, np.ones(len(points), bool)
        for r, p in enumerate(points):
            d = one(changed(case, {s.id: float(x) for s, x in zip(spans, p, strict=True)}, shift))
            held[r] = d.holds
            for k in d.checks:
                if k.id in passes:
                    passes[k.id][r] = k.passes is not False
                    margins[k.id][r] = np.nan if k.margin is None else k.margin
            step(f"{case.name}: combination {r + 1} of {len(points)}")
        swings: dict[str, list[dict[str, Any]]] = {k: [] for k in names}
        for s in spans if alone else ():
            ends = []
            for x in (s.low, s.high):
                d = one(changed(case, {s.id: x}, shift))
                ends.append({k.id: k for k in d.checks})
                step(f"{case.name}: {s.name.lower()} alone")
            for k in names:
                a, b = (e.get(k) for e in ends)
                if a is None or b is None:
                    continue
                m = [None if x.margin is None else round(float(x.margin), 4) for x in (a, b)]
                size = abs((m[1] or 0) - (m[0] or 0)) + (1.0 if a.passes != b.passes else 0.0)
                if size > 1e-4:
                    swings[k].append({"input": s.id, "at_low": m[0], "at_high": m[1], "holds_low": a.passes is not False, "holds_high": b.passes is not False, "size": round(size, 4)})
        rows = []
        for k in names:
            m = margins[k][~np.isnan(margins[k])]
            few = [round(float(x), 4) for x in np.quantile(m, [0.05, 0.5, 0.95])] if len(m) else None
            rows.append({"id": k, "name": single[k].name, "single": None if single[k].margin is None else round(float(single[k].margin), 4), "passes": single[k].passes, "holds": float(passes[k].mean()) if len(points) else 1.0,
                         "range": few, "least": round(float(m.min()), 4) if len(m) else None, "swings": sorted(swings[k], key=lambda x: -x["size"])[:8]})
        out.append({"name": case.name, "holds": float(held.mean()) if len(points) else float(base.holds), "single": base.holds, "checks": rows})
    return verdict(out, spans, len(points))


def verdict(cases: list[dict[str, Any]], spans: list[Input], n: int) -> dict[str, Any]:
    """The weakest case, the first thing that fails, and the value that must be known better."""
    names = {s.id: s for s in spans}
    worst = min(cases, key=lambda c: c["holds"])
    by = sorted(worst["checks"], key=lambda k: (k["holds"], k["range"][0] if k["range"] else 9.0))
    weak = by[0] if by else None
    key = weak["swings"][0]["input"] if weak and weak["swings"] else None
    count = round(worst["holds"] * n)
    where = f" in the weakest case ({worst['name'][0].lower() + worst['name'][1:]})" if len(cases) > 1 else ""
    text = f"Holds in {'all' if count == n else count} {'' if count == n else 'of '}{n} combinations{where}."
    if weak and weak["holds"] < 1:
        text += f" What fails most often: {weak['name'].lower()}, in {round((1 - weak['holds']) * n)} of them."
    elif weak and weak["range"]:
        text += f" The thinnest margin is that of {weak['name'].lower()}: {weak['range'][0] * 100:.0f} to {weak['range'][2] * 100:.0f} % in nine of ten combinations."
    if key:
        s = names[key]
        text += f" It depends most on: {s.name[0].lower() + s.name[1:]}. Know this value better first."
    return {"outcome": "within_limits" if worst["holds"] >= ENOUGH else "exceeds_limit", "summary": text, "combinations": n, "enough": ENOUGH, "key": key, "weakest": {"case": worst["name"], "check": weak["id"] if weak else None},
            "inputs": [{k: getattr(s, k) for k in ("id", "name", "unit", "value", "low", "high", "basis", "why")} for s in spans], "cases": cases}


ASSUMPTIONS = [
    "The share of the combinations is itself known to about four parts in a hundred, because 256 of them are calculated and not all.",
    "Every value in a range counts as equally likely, and the values are taken as independent of each other.",
    "Where no range is published, half its width is 5 % of a published value, 10 % of a measured or entered one, 25 % of an estimate, 2 % of a dimension that is built as drawn; for temperatures, angles and decibels fixed steps. This is an assumption of Cortexa.",
]
LIMITS = [
    "The ranges cover the values that go in, not mistakes in the method. How far the method itself agrees with reality stands under the comparisons.",
    "Decisions (place, task, number of people or wheels, settings) are taken as fixed.",
]
