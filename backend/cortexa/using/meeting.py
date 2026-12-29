"""The expectation, the encounter with the true world, and why they differ (D-124)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
from scipy.stats import qmc

from cortexa.evidence.ranges import SERIES
from cortexa.proving.trials import Case
from cortexa.using.effects import GROUND, Fact, meet

COMBINATIONS = 64
FELT = 0.02  # a difference of margin below this is not worth a word


def _day(j: Any, c: Case) -> Any:
    return j.day(c.values, c.course, dusty=c.dusty, harder=c.harder, leave=c.leave)


def _margin(k: Any) -> float:
    """One number for a check, also where it has no margin of its own."""
    if k is None:
        return 0.0
    return float(k.margin) if k.margin is not None else 0.0 if k.passes else -0.5


def foresee(j: Any, cases: list[Case], facts: list[Fact], shift: Callable[[Any, float], Any], n: int = COMBINATIONS) -> dict[str, Any]:
    """What is to be expected with all that is known and all that is not, and what it hangs on."""
    from cortexa.proving import verdict

    kind, expected = j.KIND.id, {f.id: f.expected for f in facts}
    open_ = [f for f in facts if f.high > f.low]
    points = qmc.Sobol(len(open_), scramble=True, rng=SERIES).random(n) if open_ else np.zeros((1, 0))
    # as many below the expected value as above it: a range may be longer on one side
    def at(f: Fact, u: float) -> float:
        return f.low + (f.expected - f.low) * 2 * u if u < 0.5 else f.expected + (f.high - f.expected) * (2 * u - 1)
    was, verdict.DRAWS[0] = verdict.DRAWS[0], False
    try:
        out = []
        for c in cases:
            base = _day(j, meet(kind, c, {}, shift, expected))
            rows = {k.id: {"id": k.id, "name": k.name, "passes": k.passes, "text": k.text, "margin": k.margin, "all": [], "held": 0} for k in base.checks}
            for p in points:
                d = _day(j, meet(kind, c, {f.id: at(f, float(u)) for f, u in zip(open_, p, strict=True)}, shift, expected))
                for k in d.checks:
                    if k.id in rows:
                        rows[k.id]["all"].append(_margin(k))
                        rows[k.id]["held"] += k.passes is not False
            for r in rows.values():
                m = r.pop("all")
                r["low"], r["high"] = (round(float(x), 4) for x in np.quantile(m, [0.05, 0.95]))
                r["held"] = r["held"] / len(points)
            out.append({"name": c.name, "holds": base.holds, "checks": list(rows.values())})
        hangs: dict[str, float] = {}
        for f in open_:
            for c, o in zip(cases, out, strict=True):
                ends = [_day(j, meet(kind, c, {f.id: x}, shift, expected)) for x in (f.low, f.high)]
                for r in o["checks"]:
                    a, b = (next((k for k in e.checks if k.id == r["id"]), None) for e in ends)
                    if a is not None and b is not None:
                        size = min(abs(_margin(a) - _margin(b)), 2.0) + (1.0 if a.passes != b.passes else 0.0)
                        hangs[f.id] = max(hangs.get(f.id, 0.0), size)
    finally:
        verdict.DRAWS[0] = was
    return {"cases": out, "holds": all(o["holds"] for o in out), "sure": min((r["held"] for o in out for r in o["checks"]), default=1.0),
            "hangs": sorted(({"fact": k, "size": round(v, 3)} for k, v in hangs.items() if v > FELT), key=lambda x: -x["size"])}


def face(j: Any, cases: list[Case], facts: list[Fact], shift: Callable[[Any, float], Any], thought: dict[str, Any]) -> dict[str, Any]:
    """The same cases with everything as it truly is. Each surprise with the facts that made it, the strongest first."""
    from cortexa.proving import verdict

    kind, expected, true = j.KIND.id, {f.id: f.expected for f in facts}, {f.id: f.true for f in facts}
    by, out, causes = {f.id: f for f in facts}, [], {}
    was, verdict.DRAWS[0] = verdict.DRAWS[0], False
    try:
        for c, o in zip(cases, thought["cases"], strict=True):
            real = _day(j, meet(kind, c, true, shift, expected))
            found = {k.id: k for k in real.checks}
            base = {k.id: k for k in _day(j, meet(kind, c, {}, shift, expected)).checks}
            alone: dict[str, dict[str, Any]] = {}
            rows = []
            for r in o["checks"]:
                k = found.get(r["id"])
                if k is None:
                    continue
                gap = _margin(k) - _margin(base[r["id"]])
                turned = (k.passes is not False) != (r["passes"] is not False)
                beyond = not r["low"] - FELT <= _margin(k) <= r["high"] + FELT
                row = {"id": k.id, "name": k.name, "expected": {"passes": r["passes"], "margin": r["margin"], "low": r["low"], "high": r["high"], "text": r["text"]},
                       "real": {"passes": k.passes, "margin": k.margin, "text": k.text}, "surprise": "", "causes": []}
                if turned or beyond:
                    row["surprise"] = "better" if gap > 0 else "worse"
                    if not alone:
                        alone = {f: {x.id: x for x in _day(j, meet(kind, c, {f: true[f]}, shift, expected)).checks} for f in true if abs(true[f] - expected[f]) > 1e-12}
                    effects = sorted(((f, _margin(x.get(k.id)) - _margin(base[k.id])) for f, x in alone.items()), key=lambda e: -abs(e[1]))
                    row["causes"] = [f for f, e in effects if e * gap > 0 and abs(e) > max(FELT, 0.15 * abs(gap))][:3]
                    for f in row["causes"]:
                        causes[f] = by[f]
                rows.append(row)
            out.append({"name": c.name, "holds": real.holds, "summary": real.summary, "checks": rows})
    finally:
        verdict.DRAWS[0] = was
    holds = all(o["holds"] for o in out)
    return {"cases": out, "holds": holds, "causes": [{"fact": f.id, "name": f.name, "unit": f.unit, "expected": f.expected, "true": f.true, "tool": f.tool, "ground": f.id.startswith(GROUND)} for f in causes.values()]}
