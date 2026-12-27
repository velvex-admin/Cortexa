"""How a rocket is built: its small differences from the drawing, and what is wrong in it. A fixed rule, no dice (D-108).

Everything follows from the key of this world, the number of the part and the name of the property. The same part always comes out the same.
The widths are assumptions of Cortexa: no maker has published the scatter of its engines and stages.
"""

from __future__ import annotations

import hashlib
import math
import os
import secrets
from typing import Any

from cortexa.faults.catalogue import CAUSES, GUARDS, applies
from cortexa.registry import projects
from cortexa.registry.db import Tx

WIDTH = {"thrust": 0.004, "isp": 0.0015, "dry": 0.004, "load": 0.0015}  # one standard step, as a share
# How often something is wrong in a new rocket that nobody has tested: the first flights of new rockets of the world fail 45 times in 100, second ones 27, then fewer.
# Seen only in a search result (Seradata), so an assumption.
YOUNG = (0.45, 0.27, 0.12, 0.08, 0.05)
OLD = 0.03
SOURCES = "NASA/TM-2017-219497; Seradata"


def on() -> bool:
    return os.environ.get("CORTEXA_BUILT", "1") != "0"


def key(tx: Tx) -> str:
    """The key of this world, made once."""
    k = projects.get_setting(tx, "world_key")
    if not k:
        k = os.environ.get("CORTEXA_WORLD_KEY") or secrets.token_hex(8)
        projects.set_setting(tx, "world_key", k)
    return str(k)


def share(*names: Any) -> float:
    """A number between 0 and 1 that belongs to these names for ever."""
    h = hashlib.sha256("|".join(str(n) for n in names).encode()).digest()
    return (int.from_bytes(h[:8], "big") + 0.5) / 2**64


def scatter(*names: Any) -> float:
    """The same, spread like the errors of a workshop: mostly near 0, never beyond two steps."""
    u, v = share(*names, "a"), share(*names, "b")
    return max(-2.0, min(2.0, math.sqrt(-2 * math.log(u)) * math.cos(2 * math.pi * v)))


def likely(flown: int, record: tuple[float, float] | None) -> float:
    """How likely it is that something is wrong. `record`: flights and successes of a real rocket."""
    if record:
        n, good = record
        return (max(n - good, 0) + 1) / (n + flown + 2)
    return YOUNG[flown] if flown < len(YOUNG) else OLD


def build(world: str, type_: str, number: int, stages: list[dict[str, Any]], *, record: tuple[float, float] | None = None, serials: dict[int, str] | None = None, guards: list[str] | None = None,
          fixed: set[str] | None = None, returns: bool = False) -> dict[str, Any]:
    """One rocket. `number`: how many of its type flew before. `serials`: numbers of stages that fly again. `fixed`: causes for which a change has been shown to work.
    Gives the differences, what is wrong if anything is, and what the tests have found and put right."""
    given = {}
    for i, _ in enumerate(stages):
        s = (serials or {}).get(i) or f"{type_}/{number}/{i}"
        given[str(i)] = {k: round(1 + WIDTH[k] * scatter(world, s, k), 5) for k in WIDTH}
        given[str(i)]["wall"] = round(0.65 + 0.35 * share(world, s, "wall"), 3)  # how sound the wall is: the share of its ideal strength that tests of real ones reached (D-119)
    p = likely(number, record)
    found: list[dict[str, Any]] = []
    wrong: dict[str, Any] | None = None
    options = [(c, i) for c in CAUSES.values() for i in range(len(stages)) if c.weight and applies(c, i, stages, returns)]
    whole = sum(c.weight for c, _ in options) or 1.0
    ranked = []
    for c, i in options:
        s = (serials or {}).get(i) or f"{type_}/{number}/{i}"
        chance = 1 - (1 - p) ** (c.weight / whole)
        if fixed and c.id in fixed:
            chance *= 0.05
        u = share(world, s, c.id, number if serials and i in serials else "")
        if u < chance:
            ranked.append((u / chance, c, i, s))
    for _, c, i, s in sorted(ranked, key=lambda x: x[0]):
        fault = {"cause": c.id, "stage": i, "at": round(0.25 + 0.65 * share(world, s, c.id, "when"), 3), "size": round(0.7 + 0.6 * share(world, s, c.id, "how much"), 3)}
        by = next((g for g in guards or [] if share(world, s, c.id, "test", g) < c.guards.get(g, 0.0)), None)
        if by:
            found.append(fault | {"by": by})
        elif wrong is None:
            wrong = fault
    return {"stages": given, "wrong": wrong, "found": found}


def effect(wrong: dict[str, Any], stages: list[dict[str, Any]]) -> dict[str, Any]:
    """What the cause does, in the plain words of the flight core. `stages`: role, solid, engines, propellant."""
    c, i, at, size = wrong["cause"], int(wrong["stage"]), float(wrong["at"]), float(wrong["size"])
    n, last = int(stages[i].get("engines") or 1), len(stages) - 1
    k = str(i)
    match c:
        case "leak":
            return {"stages": {k: {"loses": [at, max(0.25, 1 - 0.45 * size)]}}} | ({"no_restart": True} if i == last else {})
        case "feed":
            return {"stages": {k: {"loses": [at, max(0.25, 1 - 0.4 * size)]}}}
        case "pressure":
            return {"stages": {k: {"loses": [at, 0.0]}}} | ({"no_restart": True} if i == last else {})
        case "burst":
            return {"ends": {"stage": i, "share": max(at, 0.6), "kind": "burst"}}
        case "pump":
            return {"stages": {k: {"loses": [at, (n - 1) / n]}}} if n >= 3 else {"ends": {"stage": i, "share": at, "kind": "burst"}}
        case "igniter":
            return {"stages": {k: {"loses": [0.0, 0.0]}}, "no_restart": True}
        case "electric":
            return {"ends": {"stage": i, "share": at, "kind": "silent"}}
        case "software":
            return {"ends": {"at_s": 30 + 30 * at, "kind": "control"}}
        case "sensor":
            return {"ends": {"at_s": 12 + 10 * at, "kind": "control"}}
        case "crossed":
            return {"ends": {"stage": i, "share": 0.05, "kind": "control"}}
        case "slosh":
            return {"ends": {"stage": i, "share": max(at, 0.5), "kind": "control"}}
        case "nozzle":
            return {"stages": {k: {"isp": 1 - 0.07 * size}}}
        case "case":
            return {"ends": {"stage": i, "share": at, "kind": "burst"}}
        case "overload":
            return {"stages": {k: {"heavier_kg": 0.06 * size * float(stages[i].get("propellant_kg") or 0)}}}
        case "mixture":
            return {"stages": {k: {"kept": 0.05 * size}}}
        case "fairing":
            return {"stuck": True}
        case "contact":
            return {"stages": {k: {"loses": [0.0, max(0.3, 1 - 0.3 * size)]}}}
        case "body":
            return {"ends": {"max_q": True, "kind": "buckled"}}
        case "landing":
            return {"no_landing": True}
    return {}


def made(b: dict[str, Any], stages: list[dict[str, Any]]) -> dict[str, Any]:
    """Differences and fault together, as the flight core takes them."""
    out: dict[str, Any] = {"stages": {k: dict(v) for k, v in b["stages"].items()}}
    if b.get("wrong"):
        e = effect(b["wrong"], stages)
        for k, v in (e.pop("stages", None) or {}).items():
            row = out["stages"].setdefault(k, {})
            for name, x in v.items():
                row[name] = row[name] * x if name in ("isp", "thrust") and name in row else x
        out |= e
    return out


__all__ = ["GUARDS", "build", "effect", "key", "likely", "made", "on", "scatter", "share"]
