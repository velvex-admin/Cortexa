"""Reads a machine and thinks on: what limits it, what it rests on, what to test, and which principles would help (D-127)."""

from __future__ import annotations

import time
from collections.abc import Callable
from copy import deepcopy
from math import log
from typing import Any

import numpy as np
from scipy.stats import qmc

from cortexa.laboratory import machine
from cortexa.laboratory.blocks import PROCESSES, STORES
from cortexa.mind.principles import PRINCIPLES, Idea, Need, Principle
from cortexa.search.hands import HANDS, together
from cortexa.search.seek import SERIES, Axis, axis, seek

RESERVE = {"body": 0.01, "bus": 0.10, "tank": 0.10, "mover": 0.10}  # margins asked for; 1 % of an absolute temperature is about 3 degrees
LOOKED = 40000  # looks at a machine during one calculation; usual ones need a few thousand
LOOKS, FINER, TURNS, TRIES = 16, 5, 6, 8  # points for each idea; ideas that are fitted; turns of the search; built ones tried in thought
OWN = "a series of its own"  # the second mind never sees the rule by which the owner's machines come out
SIZES = {"body": ("kg",), "bus": ("wh",), "tank": ("kg",), "conduct": ("wk",), "radiate": ("m2", "emits"), "convect": ("m2",), "pump": ("watt",), "boil": ("flow",), "nuclear": ("watt",), "cells": ("m2",), "mirror": ("m2",), "engine": ("wk",), "thermo": ("wk",), "heater": ("watt",),
         "beam": ("watt", "sends", "gets"), "motor": ("newton", "watt"), "brake": ("newton",), "nozzle": ("flow",), "ion": ("watt",), "sail": ("m2",), "rotor": ("across",), "turn": ("rate",), "press": ("flow",), "leak": ("share",)}  # what a designer may change; what the machine must serve and what an art can do stay


def margins(a: dict[str, Any], m: dict[str, Any]) -> list[float]:
    """Room of each goal beyond its reserve; below nought it is missed or too near."""
    kinds = {s["id"]: s["kind"] for s in m["stores"]}
    return [(g["margin"] if g["margin"] is not None else 0.0 if g["met"] else -1.0) - (RESERVE[kinds[g["store"]]] if g["margin"] is not None else 0.0) for g in a["goals"]]


def missed(a: dict[str, Any], m: dict[str, Any]) -> float:
    """Share of the time during which goals that must hold always are broken. It tells a battery that is empty for an hour from one that is empty for a week."""
    by, out = {s["id"]: s for s in a["stores"]}, 0.0
    for g in a["goals"]:
        if g["always"] and not g["met"]:
            y = np.array(by[g["store"]]["y"])
            out += float(np.mean(y < g["value"] if g["is"] == "at_least" else y > g["value"]))
    return out


def answer(m: dict[str, Any]) -> dict[str, Any]:
    """A machine whose calculation crawls is no good idea: it is given up after a fixed number of looks."""
    return machine.answer(m, LOOKED)


_UNTIL: list[float | None] = [None]  # when the thinking must come to an end; None: whenever it is done
LONGEST = 300.0  # seconds that the owner waits at most


def lacks(m: dict[str, Any], more: float = 0.0) -> float:
    """By how much a machine fails; 0 if every goal is reached with its reserve."""
    return both(m, more)[0]


def both(m: dict[str, Any], more: float = 0.0) -> tuple[float, float]:
    """By how much it fails, and the logarithm of what it weighs with everything that is brought along (D-130)."""
    if _UNTIL[0] is not None and time.monotonic() > _UNTIL[0]:
        return 60.0, 0.0  # out of time: no further idea is looked at
    a = answer(m)
    if a["lacks"] or a["never"]:
        return 99.0, 0.0
    if not a["stores"] or a["outcome"] in ("not_converged", "numerical_instability"):
        return 50.0, 0.0
    kg = a["weight"]["brought"]
    heavy = min(log(kg / m["most_kg"]), 3.0) if m.get("most_kg") and kg > m["most_kg"] else 0.0
    return heavy + missed(a, m) + sum(min(max(more * 0.1 * (0.1 if g["unit"] == "K" else 1) - x, 0.0), 5.0) for g, x in zip(a["goals"], margins(a, m), strict=True)) + sum(0.6 for n in a["notes"] if n["bad"]), log(max(kg, 1e-3))


def values_of(m: dict[str, Any]) -> list[tuple[dict[str, Any], Any]]:
    return [(x, v) for x in m["stores"] for v in STORES[x["kind"]].values] + [(x, v) for x in m["processes"] for v in PROCESSES[x["kind"]].values]


# -- reading ----------------------------------------------------------------------------------------------------------------------------------
def read(m: dict[str, Any], tests: int = 0) -> dict[str, Any]:
    """What decides each goal, what is only assumed, and which test would tell most. Each figure is the difference of two calculations."""
    base = answer(m)
    if base["lacks"] or base["never"] or not base["goals"]:
        return {"ready": False, "text": base["summary"] if base["lacks"] or base["never"] else "Say first what the machine is for: without a goal there is nothing to think about.", "goals": [], "count": 1}
    def stand(a: dict[str, Any]) -> list[float]:
        """Margin of each goal, less the share of the time in which it is broken."""
        return [x - (missed({**a, "goals": [g]}, m) if g["always"] else 0.0) for g, x in zip(a["goals"], margins(a, m), strict=True)]

    room, count, goals = stand(base), 1, []
    moved: dict[tuple[str, str], list[float]] = {}
    for x, v in values_of(m):
        y = x["values"][v.id]
        if not y or v.id in ("start",) and y >= 100:
            continue
        more = y * 1.1 if v.most is None or v.lower or y * 1.1 <= v.most else y * 0.9
        a = answer(machine.changed(m, [(x["id"], v.id, more)]))
        count += 1
        if a["goals"] and not a["never"]:
            sign = 1 if more > y else -1
            moved[x["id"], v.id] = [sign * (q - r) for q, r in zip(stand(a), room, strict=True)]
    rows = machine.open_values(m, tests)
    swing: dict[int, list[tuple[float, bool]]] = {}
    for i, r in enumerate(rows):
        ends = []
        for s in (-1, 1):
            y = r["thought"] * (1 + s * r["half"])
            y = y if r["most"] is None else max(y, r["most"]) if r["lower"] else min(y, r["most"])
            a = answer(machine.changed(m, [(r["at"], r["value"], y)]))
            count += 1
            ends.append((stand(a) if a["goals"] else room, [g["met"] for g in a["goals"]] or [g["met"] for g in base["goals"]], [g["found"] for g in a["goals"]]))
        swing[i] = [(abs(ends[1][0][k] - ends[0][0][k]), ends[0][1][k] != ends[1][1][k], ends[0][2][k] if ends[0][2] else None, ends[1][2][k] if ends[1][2] else None) for k in range(len(room))]
    name = {x["id"]: x["name"] for x in (*m["stores"], *m["processes"])}
    about = {(x["id"], v.id): v for x, v in values_of(m)}
    for k, g in enumerate(base["goals"]):
        first = sorted(((key, d[k]) for key, d in moved.items() if abs(d[k]) > 1e-3), key=lambda e: -abs(e[1]))[:4]
        carried = sorted(((i, s[k]) for i, s in swing.items() if s[k][0] > 1e-3), key=lambda e: -e[1][0])[:4]
        whole = sum(s[k][0] ** 2 for s in swing.values()) or 1.0
        goals.append({"text": g["text"], "met": g["met"], "found": g["found"], "unit": g["unit"], "margin": g["margin"],
                      "limits": [{"at": at, "of": name[at], "name": about[at, v].name, "unit": about[at, v].unit, "gain": round(d * 100, 2)} for (at, v), d in first],
                      "rests": [{"at": rows[i]["at"], "of": rows[i]["of"], "name": rows[i]["name"], "unit": rows[i]["unit"], "thought": rows[i]["thought"], "half": rows[i]["half"], "from": s[2], "to": s[3], "turns": s[1], "share": round(s[0] ** 2 / whole, 3), "forecast": rows[i]["forecast"]} for i, s in carried]})
    # the test that takes away most of what is not known, weighed by how thin each goal is
    worth = {i: sum((s[k][0] ** 2 / (sum(q[k][0] ** 2 for q in swing.values()) or 1.0)) * (3.0 if s[k][1] else 1.0 if room[k] < 0.1 else 0.3) for k in range(len(room))) for i, s in swing.items()}
    best = max(worth, key=lambda i: worth[i]) if worth and max(worth.values()) > 0.05 else None
    held = sum(answer(machine.varied(m, OWN, str(i), tests))["outcome"] == "within_limits" for i in range(TRIES))
    test = {k: rows[best][k] for k in ("at", "of", "name", "unit", "thought", "half")} | {"turns": [base["goals"][k]["text"] for k in range(len(room)) if swing[best][k][1]]} if best is not None else None
    return {"ready": True, "text": base["summary"], "goals": goals, "test": test, "held": held, "tries": TRIES, "count": count + TRIES}


# -- proposing --------------------------------------------------------------------------------------------------------------------------------
def needs(m: dict[str, Any], a: dict[str, Any]) -> list[Need]:
    """One need for each goal that is missed or too near, the worst first."""
    out = []
    span = max(m["hours"] * 3600, 1.0)
    # a part that grows hotter than it can bear is a need of its own, also where no goal speaks of it
    hot = [{"store": n["at"], "is": "at_most", "value": next(s for s in m["stores"] if s["id"] == n["at"])["values"]["bears"] - 5, "found": next(s for s in a["stores"] if s["id"] == n["at"])["most"], "always": True} for n in a["notes"] if n["bad"]]
    for g, x in [*zip(a["goals"], margins(a, m), strict=True), *((g, -0.5) for g in hot)]:
        if x >= 0:
            continue
        s = next(q for q in m["stores"] if q["id"] == g["store"])
        # a part that has overheated passes nothing on any more: what counts is the strongest flow it ever saw
        through = sum(f["most"] if s["kind"] == "body" else abs(f["watt"]) for f in a["flows"] if f.get("watt") and g["store"] in (f["from"], f["to"])) / 2
        gap = abs(g["found"] - g["value"])
        lacking = gap * s["values"]["kg"] * s["values"]["cp"] / span if s["kind"] == "body" else gap * 3600 / span if s["kind"] == "bus" else 0.5 * s["values"]["kg"] * g["value"] ** 2 / span if s["kind"] == "mover" else 0.0
        users = sum(p["values"]["watt"] for p in m["processes"] if p["ports"].get("bus") == g["store"] and p["kind"] in ("load", "heater", "pump", "ion"))
        out.append((x, Need(m, g["store"], max(through, lacking, users, 1e-3), g)))
    return [n for _, n in sorted(out, key=lambda e: e[0])]


def join(m: dict[str, Any], idea: Idea, mark: str) -> tuple[dict[str, Any], list[Axis]]:
    """The machine with an idea built in. `mark` keeps the names of its blocks apart from those that are there."""
    own = {s["id"] for s in idea.adds} | {p["id"] for p in idea.does}
    new = lambda id: f"{mark}{id}" if id in own else id  # noqa: E731
    out = deepcopy(m)
    out["stores"] += [{**s, "id": new(s["id"])} for s in idea.adds]
    out["processes"] += [{**p, "id": new(p["id"]), "ports": {k: new(x) for k, x in p["ports"].items()}} for p in idea.does]
    for id, ports in idea.joins.items():
        if id == "+carries":
            for mover, tank in ports.items():
                s = next(x for x in out["stores"] if x["id"] == mover)
                s["carries"] = [*s.get("carries", []), new(tank)]
        else:
            next(p for p in out["processes"] if p["id"] == id)["ports"].update(ports)
    # what lies outside the bounds of a block is brought to its edge; the calculation then says that it does not help
    spec = {(x["id"], v.id): v for x, v in values_of(out)}
    for x, v in values_of(out):
        if v.id in x["values"]:
            x["values"][v.id] = min(max(x["values"][v.id], v.low), v.high)
    # far beyond what anybody has shown a size is a dream and not an idea: at most twenty times
    top = lambda s: min(s.high, 20 * s.shown) if s.shown and not s.lower else s.high  # noqa: E731
    edges = [(new(id), v, max(low, spec[new(id), v].low, 1e-9), min(high, top(spec[new(id), v]))) for id, v, low, high in idea.sizes]
    return machine.clean(out), [axis(f"{id}.{v}", min(low, high), max(high, min(low, high) * 1.001, 2e-9)) for id, v, low, high in edges]


def sized(m: dict[str, Any], x: dict[str, float]) -> dict[str, Any]:
    return machine.changed(m, [(*k.split(".", 1), v) for k, v in x.items()]) if x else m


def present_axes(m: dict[str, Any], wide: float = 4.0) -> list[Axis]:
    """The sizes that are there already, each from a quarter to four times: what the present search would change."""
    out = []
    goods = {g["store"] for g in m["goals"]}
    for x in (*m["stores"], *m["processes"]):
        for v in SIZES.get(x["kind"], ()):
            y = x["values"].get(v)
            spec = next(q for q in (STORES.get(x["kind"]) or PROCESSES[x["kind"]]).values if q.id == v)
            if y and not (x["kind"] == "tank" and x["id"] in goods):
                out.append(axis(f"{x['id']}.{v}", max(y / wide, spec.low), min(y * wide, spec.high, spec.most if spec.most is not None and not spec.lower else np.inf)))
    return out


def _small(axes: list[Axis]) -> Callable[[dict[str, float]], float]:
    """Of two that hold, the smaller one."""
    return lambda x: sum(log(max(x[a.id], 1e-12) / a.low) / max(log(a.high / a.low), 1e-9) for a in axes) / max(len(axes), 1)


def _look(task: tuple[dict[str, Any], list[Axis], float]) -> tuple[float, dict[str, float], int]:
    """A first look at an idea: the best of a few sizes spread evenly."""
    m, axes, more = task
    if not axes:
        return lacks(m, more), {}, 1
    points = qmc.Sobol(len(axes), scramble=True, rng=SERIES).random(LOOKS)
    best = (np.inf, {}, 0.0)
    for u in points:
        x = {a.id: a.at(float(q)) for a, q in zip(axes, u, strict=True)}
        y, kg = both(sized(m, x), more)
        if (y, kg) < (best[0], best[2]):
            best = (y, x, kg)
    return best[0], best[1], LOOKS


def fit(m: dict[str, Any], axes: list[Axis], start: dict[str, float], more: float, turns: int = TURNS, near: float = 0.35, crowd: int = 5) -> tuple[dict[str, float], float, int]:
    x, s, n = seek(axes, lambda _: -np.inf, lambda x, _: both(sized(m, x), more), [start], turns, near=near, patience=4, crowd=crowd)
    return x, s[0], n


def holds(m: dict[str, Any], key: str = OWN, tries: int = TRIES) -> int:
    return sum(answer(machine.varied(m, key, str(i)))["outcome"] == "within_limits" for i in range(tries))


def _finish(task: tuple[dict[str, Any], list[Axis], dict[str, float]]) -> tuple[dict[str, float], float, int, int]:
    """The sizes of an idea, with more reserve as long as built ones would fail."""
    m, axes, start = task
    count, best = 0, None
    for more in (0.0, 1.5, 4.0):
        x, s, n = fit(m, axes, best[0] if best else start, more) if axes else ({}, lacks(m, more), 1)
        count += n
        h = holds(sized(m, x)) if s < 0.5 else 0
        count += TRIES
        if best is None or h > best[2]:
            best = (x, s, h)
        if h == TRIES or not axes or s >= 0.5:
            break
    # with more reserve asked for, "s" speaks of that reserve; what counts is whether the goals themselves are met
    return best[0], lacks(sized(m, best[0]), -1.0), best[2], count


def propose(m: dict[str, Any], tell: Callable[[float, str], None] = lambda *_: None, hands: int = HANDS, keep: int = 5, seconds: float | None = None) -> dict[str, Any]:
    """Every principle that could help is joined to the machine and calculated; the best are fitted, and crossed where one is not enough."""
    a = answer(m)
    if a["lacks"] or a["never"] or not a["goals"]:
        return {"found": [], "count": 1, "looked": 0, "text": a["summary"]}
    count, looked = 1, 0
    _UNTIL[0] = time.monotonic() + seconds if seconds else None
    wants = needs(m, a)
    if not wants:
        return {"found": [], "count": 1, "looked": 0, "text": "Every goal is reached with its reserve. There is nothing to repair; ask for more, and the second mind has work."}

    def ideas(m: dict[str, Any], wants: list[Need], mark: str, trail: list[tuple[Principle | None, Idea | None]]) -> list[dict[str, Any]]:
        out, seen = [], set()
        for n in wants:
            for p in PRINCIPLES:
                if (n.store(n.at)["kind"], n.goal["is"]) not in p.helps:
                    continue
                for i in p.make(n):
                    joined, axes = join(m, i, mark)
                    k = (p.id, n.at, str(i.joins), str([d["ports"] for d in i.does]), str([d.get("name") for d in i.does]))
                    if k not in seen:
                        seen.add(k)
                        out.append({"m": joined, "axes": axes, "trail": [*trail, (p, n.at)]})
        return out

    pool = [{"m": m, "axes": present_axes(m), "trail": [(None, "")]}, *ideas(m, wants, "a", [])]
    looked += len(pool)
    tell(0.05, f"{len(pool)} ideas")
    for d, (s, x, n) in zip(pool, together([(d["m"], d["axes"], 0.0) for d in pool], lambda t, _: _look(t), lambda f: tell(0.05 + 0.25 * f, f"{len(pool)} ideas"), hands), strict=True):
        d |= {"s": s, "x": x}
        count += n
    pool.sort(key=lambda d: (d["s"], len(d["axes"])))
    # crossed: where no idea alone reaches everything, the best ones are joined with a second
    if pool[0]["s"] > 0.02:
        pairs = []
        for d in pool[:4]:
            half = sized(d["m"], d["x"])
            b = answer(half)
            count += 1
            if b["goals"]:
                for e in ideas(half, needs(half, b), "b", d["trail"]):
                    pairs.append(e | {"axes": [*[q for q in d["axes"]][:3], *e["axes"]][:6], "x0": d["x"]})
        looked += len(pairs)
        for d, (s, x, n) in zip(pairs, together([(d["m"], [q for q in d["axes"] if q.id not in d["x0"]], 0.0) for d in pairs], lambda t, _: _look(t), lambda f: tell(0.3 + 0.25 * f, f"{len(pairs)} pairs of ideas"), hands), strict=True):
            d |= {"s": s, "x": {**{k: v for k, v in d.pop("x0").items() if any(q.id == k for q in d["axes"])}, **x}}
            count += n
        pool = sorted([*pool, *pairs], key=lambda d: (d["s"], len(d["axes"])))
    # different principles first, not the same one at another place
    top, seen = [], set()
    for d in pool:
        k = tuple(p.id if p else "" for p, _ in d["trail"])
        if d["s"] < 5 and seen.isdisjoint({k}):
            seen.add(k)
            top.append(d)
        if len(top) == FINER:
            break
    done = together([(d["m"], d["axes"], d["x"]) for d in top], lambda t, _: _finish(t), lambda f: tell(0.55 + 0.4 * f, "The best ones thoroughly"), hands)
    found = []
    for d, (x, s, h, n) in zip(top, done, strict=True):
        count += n
        whole = sized(d["m"], x)
        b = answer(whole)
        count += 1
        old = {q["id"] for q in (*m["stores"], *m["processes"])}
        found.append({"plan": whole, "holds": b["outcome"] == "within_limits", "kg": b["weight"]["brought"] if b.get("weight") else None, "held": h, "tries": TRIES, "class": b["class"], "summary": b["summary"], "short": s,
                      "principles": [{"id": p.id, "name": p.name, "says": p.says, "real": list(p.real)} if p else {"id": "sizes", "name": "Other sizes, nothing new", "says": "", "real": []} for p, _ in d["trail"]],
                      "added": [{"id": q["id"], "name": q["name"], "kind": q["kind"]} for q in (*whole["stores"], *whole["processes"]) if q["id"] not in old],
                      "sizes": [{"of": next(q["name"] for q in (*whole["stores"], *whole["processes"]) if q["id"] == k.split(".")[0]), "name": next(v.name for q, v in values_of(whole) if q["id"] == k.split(".")[0] and v.id == k.split(".")[1]),
                                 "unit": next(v.unit for q, v in values_of(whole) if q["id"] == k.split(".")[0] and v.id == k.split(".")[1]), "value": y} for k, y in x.items()],
                      "goals": [{k: g[k] for k in ("text", "found", "unit", "met", "margin")} for g in b["goals"]]})
    found.sort(key=lambda f: (not f["holds"], -f["held"], f["class"] == "Forecast", f["kg"] or 1e12))
    good = sum(f["holds"] for f in found)
    late, _UNTIL[0] = _UNTIL[0] is not None and time.monotonic() > _UNTIL[0], None
    tell(1.0, "Done")
    return {"found": found[:keep], "count": count, "looked": looked, "text": f"{looked} ideas were calculated, {count} calculations in all. " + (f"{good} of the best {len(found)} reach every goal." if good else "None of them reaches every goal; the nearest are shown with what they lack.") + (" The time ran out before every idea was looked at to the end." if late else "")}


def before(m: dict[str, Any], budget: int) -> tuple[dict[str, Any], int]:
    """What the search of D-91 makes of the same question with as many calculations: other sizes, nothing new."""
    axes = present_axes(m)
    if not axes:
        return m, 1
    small, crowd = _small(axes), 7
    turns = max(budget // max(16, crowd * len(axes)) - 1, 2)
    x, _, n = seek(axes, lambda _: -np.inf, lambda x, _: (lacks(sized(m, x)), small(x)), [{a.id: a.at(a.share(dict(((f"{q['id']}.{v}"), y) for q in (*m["stores"], *m["processes"]) for v, y in q["values"].items())[a.id])) for a in axes}], turns)
    return sized(m, x), n
