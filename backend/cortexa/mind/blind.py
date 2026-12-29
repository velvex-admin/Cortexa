"""Blind trials: machines that were spoiled by a fixed rule, mended once by the second mind and once by the search of D-91 with as many calculations (D-127).

Neither knows what was spoiled. Then ten articles of each answer are built by a rule that neither has seen, and those that do what they are for are counted.
"""

from __future__ import annotations

from typing import Any

from cortexa.core.fixed import share
from cortexa.laboratory import known, machine
from cortexa.mind import thinking
from cortexa.search.hands import HANDS, together

WAYS = ("part", "size", "goal")  # a process is missing; a size is far too small; more is asked for
ARTICLES = 10
SERVE = ("load", "people")  # what the machine is for is not taken away


def spoil(id: str, way: str, seed: str) -> dict[str, Any] | None:
    """A prepared machine that no longer does what it is for; None if the rule does no harm to this one."""
    m = machine.clean(known.BEGIN[id]["make"]())
    for turn in range(12):
        u = share(seed, "spoil", id, way, str(turn))
        n = machine.clean(m)
        if way == "part":
            can = [p for p in m["processes"] if p["kind"] not in SERVE]
            gone = can[int(u * len(can))]["id"]
            n["processes"] = [p for p in n["processes"] if p["id"] != gone]
        elif way == "size":
            can = [(x["id"], v) for x in (*m["stores"], *m["processes"]) for v in thinking.SIZES.get(x["kind"], ()) if x["values"][v]]
            at, v = can[int(u * len(can))]
            y = next(x for x in (*m["stores"], *m["processes"]) if x["id"] == at)["values"][v]
            n = machine.changed(n, [(at, v, y / (3 + 5 * share(seed, "much", id, str(turn))))])
        else:
            i = int(u * len(m["goals"]))
            g, much = n["goals"][i], 1.3 + 1.2 * share(seed, "much", id, str(turn))
            warm = next(s for s in m["stores"] if s["id"] == g["store"])["kind"] == "body"
            up = g["is"] == "at_least"
            g["value"] = g["value"] + (12 if up else -12) if warm else g["value"] * (much if up else 1 / much)
        a = machine.answer(n)
        if not a["lacks"] and not a["never"] and a["outcome"] == "exceeds_limit" and thinking.lacks(n) > 0.05:
            return n
    return None


def one(id: str, way: str, seed: str, key: str) -> dict[str, Any] | None:
    m = spoil(id, way, seed)
    if m is None:
        return None
    p = thinking.propose(m, hands=1)
    best = p["found"][0]["plan"] if p["found"] else m
    old, spent = thinking.before(m, p["count"])
    return {"machine": id, "way": way, "mind": thinking.holds(best, key, ARTICLES), "search": thinking.holds(old, key, ARTICLES), "drawn_mind": machine.answer(best)["outcome"] == "within_limits", "drawn_search": machine.answer(old)["outcome"] == "within_limits",
            "principles": [x["name"] for x in p["found"][0]["principles"]] if p["found"] else [], "spent": [p["count"], spent]}


def trials(seed: str, key: str, hands: int = HANDS, only: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
    tasks = [(id, way) for id in (only or [k for k in known.BEGIN if k != "empty"]) for way in WAYS]
    return [r for r in together(tasks, lambda t, _: one(*t, seed, key), lambda _: None, hands) if r]
