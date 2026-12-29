"""Invents from an empty sheet: from the goal backwards, block by block, without a written recipe (D-130).

It asks what is wanted, tries every block that could give it, looks what the new block lacks in its turn, and goes on until nothing is lacking. What a block can do is
not written here either: each one is tried once between plain stores, and the books say which store it fills and which it empties. Of all the ways it keeps the best
few of different kinds, sizes them for the least weight, takes away what is not needed, and tries each on machines built in thought.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import product
from math import isfinite, log, log10
from typing import Any

import numpy as np
from scipy.stats import qmc

from cortexa.laboratory import machine, matter
from cortexa.laboratory.blocks import PROCESSES, STORES
from cortexa.laboratory.known import does, store
from cortexa.mind import thinking
from cortexa.search.hands import HANDS, together
from cortexa.search.seek import SERIES, Axis, axis, seek

# reactions of the textbooks; whether one runs in a given apparatus is for a test to say
REACTIONS = ("2 H2O -> O2 + 2 H2", "2 H2 + O2 -> 2 H2O", "CO2 + 4 H2 -> CH4 + 2 H2O", "2 CO2 -> O2 + 2 CO", "CO2 + H2 -> CO + H2O", "FeTiO3 + H2 -> H2O + Fe + TiO2", "CH4 + 2 O2 -> CO2 + 2 H2O", "CH4 -> C + 2 H2", "CO2 + 2 H2 -> C + 2 H2O",
             "2 FeTiO3 -> O2 + 2 Fe + 2 TiO2", "SiO2 + 2 CH4 -> Si + 2 CO + 4 H2", "2 CO + O2 -> 2 CO2")
_WATCH: list[Callable[..., None]] = []  # for tests: is told what each step keeps
PASSIVE = ("load", "people", "leak", "rub", "convect")  # what a designer does not add to help himself; convection comes with the air
PATIENCE, HASTE, POINTS, LOOKS, WIDE, DEEP, FINE = 9000, 6000, 90, 8, 9, 5, 5  # looks at a machine, and at one that is only tried; moments that are kept; sizes tried for a new block; ways kept; blocks added at most, one after another; ways that are sized to the end
LONGEST = 420.0  # seconds that the owner waits at most
NEW = {"body": {"kg": 30.0, "cp": 900.0, "t0": 300.0, "bears": 450.0}, "bus": {"wh": 1000.0, "start": 50.0}, "tank": {"kg": 0.0, "room": 100.0}}
HOT = {"kg": 60.0, "cp": 500.0, "t0": 1000.0, "bears": 1200.0}


# -- what a block can do ----------------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def effects() -> dict[tuple[str, str], int]:
    """(block, port) -> +1 if the block fills or warms the store on this port, -1 if it empties or cools it. Found by trying."""
    out: dict[tuple[str, str], int] = {}
    for k, p in PROCESSES.items():
        if k in PASSIVE or k == "turn":
            continue
        stores, ports, at = [], {}, {}
        for i, port in enumerate(p.ports):
            kind = port.kinds[0]
            if kind not in STORES:
                continue
            warm = port.id in ("hot", "from", "body")
            v = {"body": {"kg": 1e4, "cp": 1000.0, "t0": 600.0 if warm else 300.0, "bears": 6000.0}, "bus": {"wh": 1e6, "start": 50.0}, "tank": {"kg": 500.0, "room": 1e4, "t": 293.0}, "mover": {"kg": 1000.0, "v0": 5.0 if k == "brake" else 0.0}}[kind]
            stores.append(store(f"s{i}", kind, port.name, "H2" if k == "nozzle" else "Xe" if kind == "tank" else "", **v))
            ports[port.id], at[port.id] = f"s{i}", f"s{i}"
        if k == "pump":
            for s in stores:
                s["values"]["t0" if s["kind"] == "body" else "wh"] = 300.0 if s["kind"] == "body" else 1e6
        m = machine.clean({"place": "space" if k != "rotor" else "mars", "hours": 1, "stores": stores, "processes": [does("x", k, ports=ports)], "goals": []})
        if machine.lacks(m):
            continue
        a = machine.answer(m, PATIENCE)
        for s in a["stores"]:
            d = s["last"] - s["first"]
            if abs(d) > 1e-9 * max(abs(s["first"]), 1.0):
                out[k, next(p for p, i in at.items() if i == s["id"])] = 1 if d > 0 else -1
    return out


@dataclass(slots=True)
class Way:
    m: dict[str, Any]
    axes: list[Axis]
    x: dict[str, float]
    lack: float = 99.0
    kg: float = 1e9
    added: list[str] = field(default_factory=list)  # kinds of the blocks, in their order
    trail: list[str] = field(default_factory=list)  # why each was added
    before: tuple[float, float] = (99.0, 1e9)  # what the way lacked and weighed without its last block

    def whole(self) -> dict[str, Any]:
        return sized(self.m, self.x)


def sized(m: dict[str, Any], x: dict[str, float]) -> dict[str, Any]:
    """The machine with these sizes. A tank that was added is no larger than what it holds at the beginning."""
    out = thinking.sized(m, x)
    return {**out, "stores": [{**s, "values": {**s["values"], "room": 1.05 * s["values"]["kg"]}} if s["kind"] == "tank" and s["values"]["kg"] > 0 and re.match(r"[a-g]\d", s["id"]) else s for s in out["stores"]]}


def _enough(m: dict[str, Any], patience: int) -> int:
    """Where the Sun rises and sets often, an honest calculation needs more looks: it begins anew each time."""
    days = m["hours"] / m["around"]["day_h"] if m["around"]["day_h"] and 0 < m["around"]["lit"] < 100 else 0.0
    return int(patience * (1 + min(days, 400) / 8))


def look(m: dict[str, Any], more: float = 0.0, patience: int = PATIENCE) -> tuple[float, float, dict[str, Any]]:
    """What it still lacks, its weight in kg, and the answer itself."""
    a = machine.answer(m, _enough(m, patience), POINTS)
    if a["lacks"] or a["never"]:
        return 99.0, 1e9, a
    if not a["stores"] or a["outcome"] in ("not_converged", "numerical_instability") or "weight" not in a:
        return 50.0, 1e9, a
    rooms = thinking.margins(a, m)
    s = thinking.missed(a, m) + sum(min(max(more * 0.1 * (0.1 if g["unit"] == "K" else 1) - x, 0.0), 1.0) for g, x in zip(a["goals"], rooms, strict=True)) + sum(0.6 for n in a["notes"] if n["bad"])
    kg = a["weight"]["brought"]
    if m.get("most_kg") and kg > m["most_kg"]:
        s += min(log10(kg / m["most_kg"]), 2.0)
    return s, kg, a


def price(lack: float, kg: float) -> float:
    return lack + 0.03 * log10(max(kg, 1.0))


OWED = 0.22  # what each thing costs that an idea still needs for itself


def _granted(m: dict[str, Any], ids: set[str]) -> dict[str, Any]:
    """The same machine, in which these stores never run empty and never change their warmth."""
    stores = []
    for x in m["stores"]:
        v = dict(x["values"])
        if x["id"] in ids:
            if x["kind"] == "bus":
                v |= {"wh": 1e4 * v["wh"], "start": 60.0}
            elif x["kind"] == "tank":
                v |= {"kg": max(v["kg"], 0.01 * v["room"], 1.0) * 1e4, "room": 3e4 * max(v["room"], 1.0)}
            elif x["kind"] == "body":
                v |= {"kg": 1e5 * v["kg"]}
        stores.append({**x, "values": v})
    return {k: v for k, v in m.items() if k != "most_kg"} | {"stores": stores}


def hope(m: dict[str, Any], firm: frozenset[str], patience: int = PATIENCE) -> tuple[float, float]:
    """What a way lacks, and its weight. An idea that needs something in its turn, a heat pump its electricity, an engine its heat, is also judged as if it had that already:
    otherwise every good idea that needs a second one would look as useless as a bad one. `firm`: stores that the sheet itself asks to fill: each is judged for itself, with
    everything else granted, and none of them is ever free."""
    s, kg, a = look(m, 0.0, patience)
    if s < 0.02 or s > 40:
        return s, kg
    open_ = {w[0] for w in wants(m, a)}
    asked = [g for g, x in zip(a["goals"], thinking.margins(a, m), strict=True) if x < 0]
    goals = {g["store"] for g in asked} & firm  # what the block itself has emptied is owed, not asked
    if not open_ - goals and len(goals) < 2:
        return s, kg
    total, seen = 0.0, set(open_ - goals)
    for at in goals:
        b = machine.answer(_granted(m, (open_ | goals) - {at}), _enough(m, patience), POINTS)
        if not b["stores"] or b["outcome"] in ("not_converged", "numerical_instability"):
            return s, kg
        mine = [(g, x) for g, x in zip(b["goals"], thinking.margins(b, m), strict=True) if g["store"] == at]
        total += thinking.missed({**b, "goals": [g for g, _ in mine]}, m) + sum(min(max(-x, 0.0), 1.0) for _, x in mine) + (0.6 if any(n["bad"] and n["at"] == at for n in b["notes"]) else 0.0)
        seen |= {w[0] for w in wants(_granted(m, (open_ | goals) - {at}), b)} - goals
    if not goals:  # everything the sheet asks is reached; only what the machine needs for itself is open
        total = 0.0
    return min(s, total + OWED * len(seen) + 0.1 * max(len(goals) - 1, 0)), kg


# -- what is wanted ----------------------------------------------------------------------------------------------------------------------------
def wants(m: dict[str, Any], a: dict[str, Any]) -> list[tuple[str, int, float, str]]:
    """Store, whether more (+1) or less (-1) is wanted, watts or kilograms an hour that are missing, and why. The goals first, then what the blocks themselves run out of."""
    out: list[tuple[str, int, float, str]] = []
    names = {s["id"]: s["name"] for s in m["stores"]}
    for n in thinking.needs(m, a):
        g, s = n.goal, n.store(n.at)
        size = n.watt
        if s["kind"] == "tank":
            size = max(g["value"] - g["found"], 0.05 * g["value"]) / max(m["hours"], 1e-6)
        out.append((n.at, 1 if g["is"] == "at_least" else -1, size, f"{names[n.at]} {'needs more' if g['is'] == 'at_least' else 'grows too warm' if s['kind'] == 'body' else 'has too much'}"))
    by = {s["id"]: s for s in a["stores"]}
    for s in m["stores"]:
        y = by[s["id"]]
        drawn = [f for f in a["flows"] if f["from"] == s["id"]]
        if s["kind"] in ("bus", "tank") and drawn and y["least"] <= 0.02 * max(y["first"], s["values"].get("wh", s["values"].get("room", 1.0)) * 0.05):
            size = sum(f.get("most", 0.0) for f in drawn if f.get("watt")) if s["kind"] == "bus" else sum(f.get("kg", 0.0) for f in drawn) / max(m["hours"], 1e-6) * 5
            if all(s["id"] != o[0] for o in out):
                out.append((s["id"], 1, max(size, 1e-6), f"{s['name']} runs empty"))
        if s["kind"] == "body" and any(p["kind"] in ("engine", "thermo") and p["ports"].get("hot") == s["id"] for p in m["processes"]) and y["last"] < 0.8 * y["first"]:
            size = max(sum(f.get("most", 0.0) for f in drawn if f.get("watt")), 1.0)
            if all(s["id"] != o[0] for o in out):
                out.append((s["id"], 1, size, f"{s['name']} cools down"))
        if s["kind"] == "body" and y["most"] > 0.97 * s["values"]["bears"] and all(s["id"] != o[0] for o in out):
            size = max(sum(f.get("most", 0.0) for f in a["flows"] if f["to"] == s["id"] and f.get("watt")), 1.0)
            out.append((s["id"], -1, size, f"{s['name']} grows too hot"))
    unique: dict[tuple[str, int], tuple[str, int, float, str]] = {}
    for w in out:
        unique.setdefault((w[0], w[1]), w)
    return list(unique.values())[:4]


def needed(m: dict[str, Any], asked: list[tuple[str, int, float, str]]) -> list[tuple[str, int, float, str]]:
    """The same wants with the size that is really needed: a tank that ran empty at once shows nothing of what would have flowed out of it. So it is asked with everything granted."""
    kinds = {s["id"]: s["kind"] for s in m["stores"]}
    if not any(kinds[w[0]] in ("bus", "tank") for w in asked):
        return asked
    b = machine.answer(_granted(m, {w[0] for w in asked if w[1] > 0}), _enough(m, PATIENCE), POINTS)
    out = []
    for at, sign, size, why in asked:
        if sign > 0 and b["stores"]:
            drawn = [f for f in b["flows"] if f["from"] == at]
            flows = sum(f["watt"] for f in drawn if f.get("watt")) if kinds[at] == "bus" else sum(f.get("kg", 0.0) for f in drawn) / max(m["hours"], 1e-6) if kinds[at] == "tank" else 0.0
            size = max(size, flows)
        out.append((at, sign, size, why))
    return out


# -- how a want is met ---------------------------------------------------------------------------------------------------------------------------
def scale(kind: str, watt: float, m: dict[str, Any], ports: dict[str, str]) -> list[tuple[str, float, float]]:
    """The sizes of a new block that are open, each with the span in which it is sought: from the watts that are missing."""
    env = m["around"]
    kelvin = {s["id"]: s["values"].get("t0", 300.0) for s in m["stores"]}
    sun = max(env["sun"], 1.0) * max(env["lit"], 1.0) / 100 if env["day_h"] else max(env["sun"], 1.0)
    w = max(watt, 0.5)
    if kind == "radiate":
        glow = 5e-8 * max(kelvin.get(ports.get("body", ""), 300.0), 150.0) ** 4
        return [("m2", 0.3 * w / glow, 12 * w / glow)]
    return {"conduct": [("wk", w / 1500, w / 5)], "pump": [("watt", w / 30, w * 20)], "boil": [("flow", w / 3e6 * 3600 / 3, w / 3e6 * 3600 * 6)], "nuclear": [("watt", 0.5 * w, 12 * w)], "cells": [("m2", w / sun, 25 * w / sun)], "mirror": [("m2", w / sun, 12 * w / sun)],
            "engine": [("wk", w / 700, w / 40)], "thermo": [("wk", w / 200, w / 10)], "heater": [("watt", 0.5 * w, 6 * w)], "beam": [("watt", 2 * w, 30 * w), ("sends", 0.1, 2.0), ("gets", 0.3, 10.0)], "motor": [("newton", 1.0, 1e5), ("watt", w, 20 * w)], "brake": [("newton", 1.0, 1e5)],
            "nozzle": [("flow", 1e-5, 50.0)], "ion": [("watt", w, 50 * w), ("speed", 1e4, 8e4)], "sail": [("m2", 10.0, 1e5)], "press": [("flow", w / 3, w * 6)], "turn": [("rate", w / 3, w * 6)], "rotor": [("across", 0.3, 20.0)]}.get(kind, [])


def _name(kind: str, n: int) -> str:
    return f"{PROCESSES[kind].name}" if n < 1 else f"{PROCESSES[kind].name} {n + 1}"


def moves(m: dict[str, Any], want: tuple[str, int, float, str], mark: str) -> list[tuple[dict[str, Any], list[Axis], str]]:
    """Every way in which one more block could give what is wanted. Its other sides go to stores that are there, or to one new store."""
    at, sign, size, _ = want
    of = next(s for s in m["stores"] if s["id"] == at)
    out: list[tuple[dict[str, Any], list[Axis], str]] = []
    there = {(p["kind"], tuple(sorted(p["ports"].items())), p.get("texts", {}).get("equation")) for p in m["processes"]}
    held = {s["substance"]: s["id"] for s in m["stores"] if s["kind"] == "tank"}

    def add(kind: str, ports: dict[str, str], new: list[dict[str, Any]], equation: str = "", rate: float = 0.0) -> None:
        if (kind, tuple(sorted(ports.items())), equation or None) in there:
            return
        id = f"{mark}p"
        spans = scale(kind, rate or size, {**m, "stores": [*m["stores"], *new]}, ports)
        p = does(id, kind, _name(kind, sum(q["kind"] == kind for q in m["processes"])), equation, ports, **{v: (lo * hi) ** 0.5 for v, lo, hi in spans})
        spec = {v.id: v for v in PROCESSES[kind].values}
        for v in PROCESSES[kind].values:  # what an art can do is taken as it has been shown, a little below the best
            if v.shown is not None and v.id not in p["values"] and v.unit in ("%", ""):
                p["values"][v.id] = 0.85 * v.shown
        if kind == "nuclear":
            hot = next(s for s in [*m["stores"], *new] if s["id"] == ports["body"])["values"]
            p["values"] |= {"half": 0.0, "holds": 0.94 * hot["bears"]} if hot["bears"] > 700 else {"half": 87.7, "holds": 0.0}
        if kind == "radiate":
            p["values"] |= {"emits": 0.88, "takes": 0.15, "seen": 10.0}
        if kind == "heater":
            b = next(s for s in [*m["stores"], *new] if s["id"] == ports["body"])["values"]
            p["values"]["until"] = 0.5 * (b["t0"] + b["bears"])
        if kind == "pump":
            p["values"]["until"] = next(s for s in [*m["stores"], *new] if s["id"] == ports["cold"])["values"]["t0"] * 0.995
        joined = deepcopy(m)
        joined["stores"] += deepcopy(new)
        joined["processes"].append(p)
        if kind in ("ion", "nozzle", "motor") and "mover" in ports and "tank" in ports:
            mover = next(s for s in joined["stores"] if s["id"] == ports["mover"])
            if ports["tank"] not in mover.get("carries", []):
                mover["carries"] = [*mover.get("carries", []), ports["tank"]]
        try:
            whole = machine.clean(joined)
        except Exception:  # a size that no block allows
            return
        if machine.lacks(whole):
            return
        axes = [axis(f"{id}.{v}", max(lo, spec[v].low, 1e-9), max(min(hi, spec[v].high, 20 * spec[v].shown if spec[v].shown else np.inf), lo * 1.01, 2e-9)) for v, lo, hi in spans]
        if kind == "cells" and m["around"]["day_h"]:  # what the Sun gives by day must last through the night
            held_ = next(s for s in m["stores"] if s["id"] == ports["bus"])["values"]["wh"]
            axes.append(axis(f"{ports['bus']}.wh", 0.5 * held_, max(200 * held_, 400 * size)))
        for s in new:
            if s["kind"] == "body":
                axes.append(axis(f"{s['id']}.kg", 2.0, 3000.0))
            if s["kind"] == "tank" and s["values"]["kg"] > 0:
                axes.append(axis(f"{s['id']}.kg", 0.02 * s["values"]["kg"], 0.9 * s["values"]["room"]))
            if s["kind"] == "bus":
                axes.append(axis(f"{s['id']}.wh", 50.0, 1e6))
        out.append((whole, axes, kind if not equation else equation))

    # more of what the store itself is: more battery, more mass to stay warm
    if of["kind"] == "bus" and sign > 0 and m["processes"]:
        joined = deepcopy(m)
        out.append((joined, [axis(f"{at}.wh", max(0.5 * of["values"]["wh"], 1.0), max(200 * of["values"]["wh"], 10.0))], "larger battery"))
    if of["kind"] == "body":
        for p in m["processes"]:  # less loss through what is there: better insulation has its price in nothing here, so only what the task leaves open is touched
            if p["id"].startswith(("a", "b", "c", "d", "e")) and p["kind"] == "radiate" and p["ports"]["body"] == at:
                out.append((deepcopy(m), [axis(f"{p['id']}.m2", max(p["values"]["m2"] / 20, 1e-6), p["values"]["m2"] * 20)], "other surface"))
    for (kind, port), way in effects().items():
        if way != sign or of["kind"] not in next(x.kinds for x in PROCESSES[kind].ports if x.id == port):
            continue
        spec = PROCESSES[kind]
        if kind in ("cells", "mirror") and (m["around"]["sun"] < 1 or of.get("dark")) or kind in ("rotor", "convect") and m["around"]["air_pa"] <= 0:
            continue
        choices: list[list[tuple[str | None, dict[str, Any] | None]]] = []
        for x in spec.ports:
            if x.id == port:
                choices.append([(at, None)])
                continue
            if x.optional and kind != "ion":
                choices.append([(None, None)])
                continue
            here: list[tuple[str | None, dict[str, Any] | None]] = [(s["id"], None) for s in m["stores"] if s["kind"] in x.kinds and s["id"] != at]
            # not into the ground: loose soil on the Moon carries less than a tenth of a watt for each degree and metre of width
            if kind == "press" and x.id == "from":
                here = [("air", None)] if m["place"] == "mars" and of.get("substance") == "CO2" else []
            elif x.kinds[0] in NEW and not (kind == "pump" and x.id == "bus" and any(s["kind"] == "bus" for s in m["stores"])):
                values = dict(HOT if x.kinds[0] == "body" and x.id in ("hot", "from") and kind in ("engine", "thermo", "conduct") else NEW[x.kinds[0]])
                if x.kinds[0] == "tank":
                    values |= {"kg": 100.0, "room": 100.0, "t": 293.0 if kind != "nozzle" else 20.0}
                here.append((f"{mark}{x.id[:3]}", store(f"{mark}{x.id[:3]}", x.kinds[0], {"hot": "Hot body", "cold": "Radiator body", "from": "Source of heat", "to": "Body beside it"}.get(x.id, STORES[x.kinds[0]].name), "H2" if kind == "nozzle" else "Xe" if x.kinds[0] == "tank" else "", **values)))
            choices.append(here)
        for pick in product(*choices):
            new = [s for _, s in pick if s]
            if len(new) > 2:
                continue
            ports = {x.id: str(i) for x, (i, _) in zip(spec.ports, pick, strict=True) if i}
            if len(set(ports.values())) == len(ports):
                add(kind, ports, new)
    # matter: every reaction that gives the substance, or that gives electricity
    for r in REACTIONS:
        t = matter.turning(r)
        gives = of["kind"] == "tank" and sign > 0 and of.get("substance") in t.gives
        power = of["kind"] == "bus" and sign > 0 and t.joule < 0
        if not gives and not power:
            continue
        if any(i not in held and i in ("FeTiO3", "SiO2") for i in t.takes):
            continue  # ore is not brought along
        first = next(iter(t.gives))
        rate = size / t.gives[of["substance"]] if gives else size * 3600 / max(-t.joule * 0.6, 1.0)
        new = []
        for i in t.takes:
            if i not in held:
                kg = 1.3 * rate * t.takes[i] * m["hours"]
                new.append(store(f"{mark}{i[:3].lower()}", "tank", matter.SUBSTANCES[i].name, i, kg=kg, room=2.5 * kg, t=90.0 if i in ("O2", "CH4") else 20.0 if i == "H2" else 293.0))
        for i in t.gives:
            if i not in held and i in ("H2O", "H2"):
                new.append(store(f"{mark}{i[:3].lower()}", "tank", matter.SUBSTANCES[i].name, i, kg=0.0, room=max(1.3 * rate * t.gives[i] * m["hours"], 1.0), t=293.0))
        if len(new) > 3:
            continue
        buses = [s["id"] for s in m["stores"] if s["kind"] == "bus"]
        for e in ([at] if power else buses if t.joule > 0 else [None]):
            add("turn", {"energy": e} if e else {}, new, r, rate)
        del first
    return out


# -- the search -----------------------------------------------------------------------------------------------------------------------------------
def _try(task: tuple[dict[str, Any], list[Axis], dict[str, float], frozenset[str]]) -> tuple[float, float, dict[str, float]]:
    """A few sizes spread evenly over the new block; what was sized before stays."""
    m, axes, before, firm = task
    fresh = [a for a in axes if a.id not in before]
    base = sized(m, before)
    best = (99.0, 1e9, dict(before))
    points = qmc.Sobol(len(fresh), scramble=True, rng=SERIES).random(LOOKS if len(fresh) < 3 else 2 * LOOKS) if fresh else [[]]
    for u in points:
        x = {a.id: a.at(float(q)) for a, q in zip(fresh, u, strict=True)}
        s, kg = hope(sized(base, x), firm, HASTE)
        if price(s, kg) < price(best[0], best[1]):
            best = (s, kg, {**before, **x})
    return best


def _polish(task: tuple[dict[str, Any], list[Axis], dict[str, float], float, int, frozenset[str] | None, float]) -> tuple[float, float, dict[str, float]]:
    """The sizes sought in earnest: first everything reached, then the least weight. The last of the task is the moment at which the owner's patience ends."""
    m, axes, start, more, turns, firm, until = task
    see = (lambda q: hope(q, firm)) if firm is not None else (lambda q: look(q, more)[:2])
    if not axes:
        return (*see(m), {})

    def ask(x: dict[str, float], _: float) -> tuple[float, float]:
        if time.monotonic() > until:
            return 99.0, 20.0
        s, kg = see(sized(m, x))
        return (0.0 if s < 1e-3 else s), log(max(kg, 1e-3))
    x, s, _ = seek(axes, lambda _: -np.inf, ask, [start], turns, near=0.4, patience=4, crowd=6)
    return s[0], float(np.exp(s[1])), x


def _sign(w: Way) -> str:
    """The same machine in another order of thought is the same machine."""
    kinds = {s["id"]: s["kind"] + s.get("substance", "") for s in w.m["stores"]}
    return "|".join(sorted(f"{p['kind']}:{','.join(f'{k}={kinds.get(v, v)}' for k, v in sorted(p['ports'].items()))}:{p.get('texts', {}).get('equation', '')}" for p in w.m["processes"])) + "|" + "+".join(sorted(k for k in w.added if " " in k))


def _done(task: tuple[dict[str, Any], list[Axis], dict[str, float], float]) -> tuple[dict[str, float], int, list[str]]:
    """Sized with growing reserve until machines built in thought hold; then what is not needed is taken away."""
    m, axes, start, until = task
    best: tuple[dict[str, float], int] | None = None
    for more in (0.3, 1.5, 3.0):
        s, _, x = _polish((m, axes, best[0] if best else start, more, 7, None, until))
        if s > 90:  # no time was left even for one look
            break
        held = thinking.holds(sized(m, x)) if s < 0.3 else 0
        if best is None or held > best[1]:
            best = (x, held)
        if held == thinking.TRIES or time.monotonic() > until:
            break
    return (best[0], best[1], []) if best else (start, thinking.holds(sized(m, start)), [])


def without(m: dict[str, Any], own: set[str]) -> dict[str, Any]:
    """The machine without any block of its own that it can spare."""
    s0, kg0, _ = look(m)
    for p in [q["id"] for q in m["processes"] if q["id"] not in own]:
        less = {**m, "processes": [q for q in m["processes"] if q["id"] != p]}
        used = {i for q in less["processes"] for i in q["ports"].values()} | own
        eats = {i for q in less["processes"] if q["kind"] == "turn" for i in (*matter.turning(q["texts"]["equation"]).takes, *matter.turning(q["texts"]["equation"]).gives)}
        less = {**less, "stores": [s for s in less["stores"] if s["id"] in used or s.get("substance") in eats]}
        if machine.lacks(machine.clean(less)):
            continue
        s, kg, _ = look(less)
        if s <= max(s0, 1e-3) and kg <= kg0 * 1.001:
            m, s0, kg0 = less, s, kg
    return m


def invent(m: dict[str, Any], tell: Callable[[float, str], None] = lambda *_: None, hands: int = HANDS, keep: int = 5, seconds: float = LONGEST, order: Callable[[str, str, int], float] | None = None) -> dict[str, Any]:
    """`order`: what experience says of a block for a want; it only decides what is looked at when time is short."""
    begun, count = time.monotonic(), 0
    m = machine.clean(m)
    if not m["goals"]:
        return {"found": [], "count": 0, "looked": 0, "text": "Say first what it is for."}
    s, kg, a = look(m)
    if a["lacks"] and m["processes"] or a["never"]:
        return {"found": [], "count": 1, "looked": 0, "text": a["summary"]}
    effects()
    own = {x["id"] for x in (*m["stores"], *m["processes"])}
    kinds_of = {s["id"]: s["kind"] for s in m["stores"]}
    unmet = {g["store"] for g in a["goals"] if not g["met"]}
    firm = frozenset({i for i in unmet if kinds_of[i] != "bus"} or unmet)  # electricity is the means and not the end, unless nothing else is asked
    beam = [Way(m, [], {}, s, kg)]
    done: list[Way] = []
    seen: set[str] = set()
    looked = 0
    letters = "abcdefg"
    for deep in range(DEEP):
        fresh: list[tuple[Way, str]] = []
        for w in beam:
            whole = w.whole()
            _, _, a = look(whole)
            count += 1
            if not a["stores"]:
                continue
            asked = needed(whole, wants(whole, a)) or [(g["store"], 1 if g["is"] == "at_least" else -1, max(sum(f.get("most", 0.0) for f in a["flows"] if f["from"] == g["store"] and f.get("watt")), 1.0), "To make it lighter") for g in whole["goals"] if next(s for s in whole["stores"] if s["id"] == g["store"])["kind"] in ("bus", "body")][:2]
            for want in asked:
                for joined, axes, what in moves(whole, want, letters[deep] + str(beam.index(w))):
                    n = Way(joined, [*w.axes, *axes], dict(w.x), before=(w.lack, w.kg), added=[*w.added, what], trail=[*w.trail, f"{want[3]}: {what if ' ' in what else PROCESSES[what].name.lower()}"])
                    k = _sign(n)
                    if k not in seen:
                        seen.add(k)
                        fresh.append((n, f"{want[0]}"))
        if not fresh:
            break
        if order:
            kinds = {s["id"]: s["kind"] for s in m["stores"]}
            fresh.sort(key=lambda e: -order(e[0].added[-1], kinds.get(e[1], "body"), 1))
        left = seconds * (0.62 if deep < DEEP - 1 else 0.7) - (time.monotonic() - begun)
        if left < 2:
            break
        looked += len(fresh)
        tell(0.03 + 0.12 * deep, f"Step {deep + 1}: {len(fresh)} ways")
        tried = together([(w.m, w.axes, w.x, firm) for w, _ in fresh], lambda t, _: _try(t) if time.monotonic() - begun < seconds * 0.7 else (99.0, 1e9, dict(t[2])), lambda f, d=deep, n=len(fresh): tell(0.03 + 0.12 * (d + f), f"Step {d + 1}: {n} ways"), hands)
        count += len(fresh) * LOOKS
        for (w, _), (s, kg, x) in zip(fresh, tried, strict=True):
            w.lack, w.kg, w.x = s, kg, x
        # a block must pay: either less is lacking with it, or the machine becomes lighter
        good = sorted((w for w, _ in fresh if w.lack < 40 and isfinite(w.kg) and (w.lack < w.before[0] - 0.02 or w.lack <= w.before[0] and w.kg < 0.97 * w.before[1])), key=lambda w: price(w.lack, w.kg))
        # the best few are sized a little, so that a good idea is not lost to a bad size
        few, kinds_seen = [], {}
        for w in good:
            k = w.added[0] + str(w.lack < 0.02)  # each first idea keeps its place until it has shown where it leads
            if kinds_seen.get(k, 0) < 2:
                kinds_seen[k] = kinds_seen.get(k, 0) + 1
                few.append(w)
            if len(few) >= WIDE + 7:
                break
        fitted = together([(w.m, w.axes, w.x, 0.0, 1, firm, begun + seconds * 0.75) for w in few], lambda t, _: _polish(t) if time.monotonic() < t[6] else (99.0, 1e9, t[2]), lambda _: None, hands)
        count += len(few) * 40
        for w, (s, kg, x) in zip(few, fitted, strict=True):
            if s < 90:
                w.lack, w.kg, w.x = s, kg, x
        few.sort(key=lambda w: price(w.lack, w.kg))
        done += [w for w in few if w.lack < 0.02]
        if _WATCH:
            _WATCH[0](deep, [(round(price(w.lack, w.kg), 2), round(w.lack, 2), round(w.kg), w.added) for w in few[:14]], round(time.monotonic() - begun))
        beam = [*[w for w in few if w.lack >= 0.02][:WIDE], *sorted((w for w in few if w.lack < 0.02), key=lambda w: w.kg)[:3]]
        if not beam:
            break
    pool = sorted(done, key=lambda w: w.kg) or sorted(beam, key=lambda w: w.lack)
    # what can be spared is taken away first; then of different kinds, not the same one at another size
    top, had = [], set()
    for w in pool[:60]:
        if top and time.monotonic() - begun > seconds * 0.8:
            break
        lean = without(w.whole(), own)
        k = "|".join(sorted({q["texts"].get("equation") or q["kind"] for q in lean["processes"] if q["id"] not in own})) or "larger battery"
        if k in had:
            continue
        had.add(k)
        ids = {x["id"] for x in (*lean["stores"], *lean["processes"])}
        top.append(Way(lean, [q for q in w.axes if q.id.split(".")[0] in ids], {i: v for i, v in w.x.items() if i.split(".")[0] in ids}, w.lack, w.kg, w.added, w.trail))
        if len(top) == FINE + 1:
            break
    tell(0.7, "The best ones thoroughly")
    ends = together([(w.m, w.axes, w.x, begun + seconds * 0.95) for w in top], lambda t, _: _done(t), lambda f: tell(0.7 + 0.28 * f, "The best ones thoroughly"), hands)
    count += len(top) * 150
    found = []
    for w, (x, held, _) in zip(top, ends, strict=True):
        whole = without(sized(w.m, x), own)
        a = machine.answer(whole)
        if not a.get("weight"):
            continue
        old = own
        found.append({"plan": whole, "holds": a["outcome"] == "within_limits", "held": thinking.holds(whole) if len(whole["processes"]) != len(w.m["processes"]) else held, "tries": thinking.TRIES, "class": a["class"], "summary": a["summary"], "kg": a["weight"]["brought"], "why": w.trail,
                      "added": [{"id": q["id"], "name": q["name"], "kind": q["kind"], **({"equation": q["texts"]["equation"]} if q["kind"] == "turn" else {})} for q in (*whole["stores"], *whole["processes"]) if q["id"] not in old],
                      "sizes": [{"of": q["name"], "name": v.name, "unit": v.unit, "value": q["values"][v.id]} for q, v in thinking.values_of(whole) if q["id"] not in old and v.id in thinking.SIZES.get(q["kind"], ()) or f"{q['id']}.{v.id}" in x],
                      "goals": [{k: g[k] for k in ("text", "found", "unit", "met", "margin")} for g in a["goals"]], "assumed": sorted({p["name"] for p in a["weight"]["parts"] if p["assumed"]})})
    found.sort(key=lambda f: (not f["holds"], f["held"] < thinking.TRIES - 2, f["kg"] * (1 + 0.04 * len(f["added"]))))  # of two that weigh nearly the same, the simpler one
    good = sum(f["holds"] for f in found)
    tell(1.0, "Done")
    return {"found": found[:keep], "count": count, "looked": looked, "seconds": round(time.monotonic() - begun),
            "text": f"{looked} ways were thought through, about {count} calculations. " + (f"{good} of the best {len(found)} do what is asked; the lightest weighs about {min(f['kg'] for f in found if f['holds']):.3g} kg." if good else "None of them does all that is asked; the nearest are shown with what they lack.")}
