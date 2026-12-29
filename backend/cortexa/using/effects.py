"""What an invention counts on, what is known, and what is true: every fact that enters its calculation (D-124)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from cortexa.core.fixed import scatter
from cortexa.evidence import ranges
from cortexa.proving import habitat, rover
from cortexa.proving.trials import Case
from cortexa.unknown import field
from cortexa.unknown.questions import TOOLS, Question, of

GROUND = "ground."


@dataclass(frozen=True, slots=True)
class Fact:
    id: str
    name: str
    unit: str
    expected: float
    low: float
    high: float
    true: float
    known: bool  # it has been measured
    tool: str  # what would show it: a tool at the place, or a group of the form on the test stand


def counted(kind: str, v: dict[str, Any], q: Question) -> float:
    """What the design counts on where nobody has measured."""
    if kind == "rover":
        loose = v["ground"] == "loose"
        if q.id == "friction":
            return 35.0
        if q.id == "cohesion":
            return rover.SOILS["firm"].cohesion / 1000
        if q.id == "rolling":
            return 10.5 if loose else 5.0
    if q.id == "water":
        return float(v.get("ice") or q.mid)
    if q.id == "density":
        return habitat.SOIL_DENSITY / 1000
    if q.id == "dust" and kind == "power":
        return float(v.get("dust") or q.mid)
    return q.mid


def touches(kind: str, v: dict[str, Any], dark: bool | None) -> list[Question]:
    """The open questions that matter for this very design."""
    out = []
    for q in of(v["body"], kind):
        if (q.id in ("dust", "light") and v.get("source") != "solar") or (q.id == "density" and not v.get("cover_cm")) or (q.id == "yield" and v.get("process") != "soil"):
            continue
        if q.id == "water" and (v.get("process") not in ("ice", "sabatier") or (v["body"] == "moon" and not dark)):
            continue
        if q.id == "cohesion" and v.get("tyre") != "soft":
            continue
        out.append(q)
    return out


def ground(kind: str, v: dict[str, Any], key: str, place: tuple[float, float], readings: dict[str, list[field.Reading]], dark: bool | None) -> list[Fact]:
    out = []
    for q in touches(kind, v, dark):
        k = field.known(q, *place, readings.get(q.id, []))
        tool = next((t.id for t in sorted(TOOLS, key=lambda t: (t.tells.get(q.id, 9), t.days)) if q.id in t.tells and q.world in t.worlds), "")
        count = counted(kind, v, q)
        out.append(Fact(GROUND + q.id, q.name, q.unit, k.mid if k.measured else count, min(k.low, count) if not k.measured else k.low, max(k.high, count) if not k.measured else k.high,
                        field.truth(key, q.world, q.id, *place), k.measured, tool))
    return out


def novelty(weakest: int | None) -> tuple[float, str]:
    """How much wider the differences of a thing are when its parts are little tried in reality. An assumption of Cortexa."""
    if weakest is None or weakest <= 4:
        return 1.8, "its youngest technology stands at readiness 4 or below"
    return (1.3, f"its youngest technology stands at readiness {weakest}") if weakest <= 6 else (1.0, "all its technologies have been used")


ORDERED = {"mass": 0.10}  # what is ordered in a size is built to within a twentieth; the mass of new machines grows more easily. Assumptions of Cortexa


def article(j: Any, v: dict[str, Any], origins: dict[str, Any], key: str, id: str, wide: float, measured: dict[str, float], without: tuple[str, ...]) -> list[Fact]:
    """How the built thing differs from its drawing. `measured`: what the test stand or a use has shown."""
    place, out = {f.id for f in j.KIND.fields if f.group == "aim"}, []
    entered = {"ice", "yields", "dust"}
    for s in ranges.inputs(j, v, origins, without=without):
        if s.id.startswith("outside.") or s.id in entered or s.id in place - {"uptake", "work_w"}:
            continue
        f = j.KIND.get(s.id)
        half = max(s.high - s.value, s.value - s.low) * wide
        if s.basis == "entered" or (origins.get(s.id) or {}).get("source", f.source) == "Your choice":
            half = min(half, ORDERED.get(s.id, 0.05) * abs(s.value) * wide)
        low, high = s.value - half, s.value + half
        if f.low is not None:
            low = max(low, f.low)
        if f.high is not None:
            high = min(high, 100.0 if s.unit == "%" else f.high)
        true = min(max(s.value + half * scatter(key, "article", id, s.id) / 1.645, f.low if f.low is not None else -1e18), 100.0 if s.unit == "%" else f.high if f.high is not None else 1e18)
        if s.id in measured:
            m = measured[s.id]
            out.append(Fact(s.id, s.name, s.unit, m, m - 0.02 * half, m + 0.02 * half, true, True, f.group))
        else:
            out.append(Fact(s.id, s.name, s.unit, s.value, low, high, true, False, f.group))
    return out


def meet(kind: str, case: Case, given: dict[str, float], shift: Callable[[Any, float], Any], expected: dict[str, float]) -> Case:
    """The case with these facts instead of what the design counts on. `expected`: all facts as they are expected."""
    now = expected | given
    plain = {k: x for k, x in now.items() if not k.startswith(GROUND)}
    g = {k[len(GROUND):]: x for k, x in now.items() if k.startswith(GROUND)}
    out = ranges.changed(case, plain | {f"outside.{k}": g[k] for k in ("warmth", "light", "wind") if k in g}, shift)
    v = dict(out.values)
    if kind == "rover" and "friction" in g:
        usual = next(q.mid for q in of(v["body"], kind) if q.id == "stiffness")
        v["soil"] = rover.real_soil(g["friction"], g.get("cohesion", rover.SOILS["firm"].cohesion / 1000) * 1000, g["stiffness"] / usual, g["rolling"] / 100)
    if "dust" in g:
        v["dust"] = g["dust"] if kind == "power" else 100 * (1 - (1 - v["dust"] / 100) ** (g["dust"] / 0.28))
    if "water" in g:
        v["ice"] = g["water"]
    if "yield" in g:
        v["yields"] = min(v["yields"] * g["yield"], 45.0)
    if "density" in g:
        v["soil_density"] = g["density"] * 1000
    return replace(out, values=v)
