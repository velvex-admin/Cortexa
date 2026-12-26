"""A rocket as it was built: a little different from its drawing, and sometimes with something wrong in it (D-108).

What is wrong is handed in from outside as plain effects; this module knows only what they do to the flight. The flight is planned with the
drawing. Then the rocket as it was built flies that plan as long as it is in thick air, and its guidance does what it can with the rest.
"""

from __future__ import annotations

import copy
import math
from dataclasses import replace
from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE, WEIGHT, Climb, Problem, refine, tell
from cortexa.flight.vehicle import G0, Vehicle


def apply(v: Vehicle, b: dict[str, Any]) -> Vehicle:
    """The rocket with the differences that lie in its parts. `b["stages"]`: by number of the stage, factors of thrust, exhaust speed, empty mass and
    load, `kept` kilograms that never burn, `loses`: from which share of the burn on only which share of the thrust is left."""
    stages = list(v.stages)
    for key, c in (b.get("stages") or {}).items():
        i = int(key)
        if not 0 <= i < len(stages):
            continue
        s, thrust, isp = stages[i], float(c.get("thrust", 1.0)), float(c.get("isp", 1.0))
        load = s.propellant * float(c.get("load", 1.0))
        s = replace(s, thrust=s.thrust * thrust * isp, thrust_sea=s.thrust_sea * thrust * isp, isp=s.isp * isp, dry=s.dry * float(c.get("dry", 1.0)) + float(c.get("heavier_kg", 0.0)), propellant=load, kept=min(s.kept + float(c.get("kept", 0.0)) * s.usable, 0.999 * load))
        if c.get("loses"):
            from_, left = c["loses"]
            if left <= 0.02:  # it stops: what is left in its tanks is dead weight
                s = replace(s, kept=min(s.kept + (1 - from_) * s.usable, 0.999 * load))
            else:
                s = replace(s, lost=(float(from_), float(left)))
        stages[i] = s
    return replace(v, stages=tuple(stages))


def fly(plan: Climb, rocket: Vehicle, day: Any, stuck: bool = False) -> Climb:
    """The planned climb, flown by the rocket as it was built, in the wind of the day. `stuck`: the fairing does not open."""
    p: Problem = plan.problem
    x = plan.x
    if p is None or x is None or not plan.series:
        return plan
    given = p.given | ({"fairing_at": None} if stuck else {})
    d = Problem(rocket, p.pad, p.goal, **given)
    d.steer, d.span, d.wind = p.steer, p.span, day if day is not None else p.wind
    t, nose = plan.series["t"], plan.series["nose"]
    held = t <= p.steer + p.BLEND + 1.0
    got = None
    if d.has_air and d.lift > 1.0:
        d.program = t[held], nose[held].T
    y = x.copy()
    y[6] = min(max(y[6], p.steer + 1.0), d.table.end - 0.1)
    if d.lift <= 1.0:
        return Climb(False, "It does not rise from its pad.", "lift", x=x, table=d.table, problem=d)
    log: list[Any] = []
    d.run(y[:, None], fine=0.5, log=log)
    now = next((e for e in log if float(e[0][0]) >= p.steer - 1e-6), None)
    if now is not None:
        d.state = float(now[0][0]), now[1][:, 0], now[2][:, 0]
        got = d.correct(x)
        if got is None:
            try:
                found = refine(d, x[:, None], 40)
            except LookupError:
                found = None
            got = found[0] if found else None
    d.state = None
    c = tell(d, got, plan.rounds) if got is not None else None
    if c is None or not c.ok:  # it burns what it has, and that is not enough
        z = (got if got is not None else x).copy()
        z[6] = max(min(d.dry_at, d.table.end - 0.05), d.table.last_light + 1.0)
        c = tell(d, z, plan.rounds)
        r, v = c.series["r"][-1], c.series["v"][-1]
        radius = SHAPE[p.pad.world][0]
        need = math.sqrt(WEIGHT[p.pad.world] / (radius + p.goal.height)) - float(np.linalg.norm(v))
        c.ok, c.kind, c.margin_kg, c.margin_ms, c.second = False, "short", 0.0, -need, 0.0
        c.why = f"The engines stop {c.end:,.0f} s after lift-off, {(float(np.linalg.norm(r)) - radius) / 1000:,.0f} km high and at {float(np.linalg.norm(v)):,.0f} m/s. The planned orbit is not reached."
    c.throttled, c.note, c.fitted = plan.throttled, plan.note, plan.fitted
    return c


def moment(c: Climb, where: dict[str, Any], rocket: Vehicle) -> float | None:
    """When something happens: `at_s`, `max_q`, or after a `share` of the burn of a `stage`."""
    if not c.series or c.table is None:
        return None
    t = c.series["t"]
    if "at_s" in where:
        return float(min(where["at_s"], t[-1]))
    if where.get("max_q"):
        return float(t[int(np.argmax(c.series["q"]))])
    i = int(where.get("stage", 0))
    lit = next((e["t"] for e in c.table.events if e["kind"] == "lit" and e["stage"] == i), None)
    if lit is None or lit >= t[-1]:
        return None
    out = next((e["t"] for e in c.table.events if e["kind"] in ("burnt out", "boosters off") and e["stage"] == i and e["t"] > lit), float(t[-1]))
    return float(min(lit + float(where.get("share", 0.5)) * (min(out, float(t[-1])) - lit), t[-1]))


def break_off(c: Climb, at: float, kind: str, why: str) -> Climb:
    """Everything ends at that moment: what the instruments would have written stops there."""
    c = copy.copy(c)
    k = max(int(np.searchsorted(c.series["t"], at)), 2)
    c.series = {key: v[:k] for key, v in c.series.items()}
    t = float(c.series["t"][-1])
    c.events = [e for e in c.events if e["t"] < t] + [{"t": round(t, 2), "kind": "lost", "stage": 0, "name": "The rocket", "dropped_kg": 0.0, "mass_kg": float(c.series["mass"][-1])}]
    c.end, c.ok, c.kind, c.why, c.state = t, False, kind, why, None
    c.peak_q, c.peak_g = float(c.series["q"].max()), float(c.series["g"].max())
    return c


def series(c: Climb) -> dict[str, Any]:
    """The planned climb, thinned, to be laid beside what was measured."""
    t = c.series["t"]
    pick = np.unique(np.concatenate([np.searchsorted(t, np.arange(0.0, float(t[-1]), 2.0)), [len(t) - 1]]))
    pick = pick[pick < len(t)]
    out = {k: np.round(c.series[k][pick], n).tolist() for k, n in (("t", 2), ("height", 0), ("speed", 1), ("g", 3), ("q", 0), ("thrust", 0), ("mass", 0))}
    pieces = c.table.pieces if c.table else []
    out["stage"] = [int(next((q.stage for q in pieces if x < q.end - 1e-6), pieces[-1].stage if pieces else 0)) for x in out["t"]]
    out["lit"] = [[e["stage"], e["t"]] for e in (c.table.events if c.table else []) if e["kind"] == "lit"]
    out["ends"] = [[e["stage"], e["t"]] for e in (c.table.events if c.table else []) if e["kind"] in ("burnt out", "boosters off", "dropped")]
    return out


__all__ = ["G0", "apply", "break_off", "fly", "moment", "series"]
