"""The whole search: every combination of parts shortly, the best ones thoroughly, then with ranges, then what an improvement brings (D-91)."""

from __future__ import annotations

from collections.abc import Callable
from copy import copy
from dataclasses import replace
from itertools import product
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.evidence import ranges
from cortexa.industry.register import register
from cortexa.proving import verdict
from cortexa.proving.judges import judge
from cortexa.proving.trials import BY_ID, Case, Trials
from cortexa.search import parts as P
from cortexa.search.hands import together
from cortexa.search.problem import Look, Question, axes
from cortexa.search.seek import SERIES

STEPS = ("laboratory", "conditions", "place", "sequence")  # the tests of the ladder that every proposal must pass
TODAY = "The planned day at the place"
MOST = 40  # combinations of parts in one search
FINER = 3  # so many of them are searched thoroughly
SHORT, LONG = 10, 60  # turns of the search
FEW = 4  # designs for each size in a short search
FIFTH = 0.2
# What a better technology would change, and in which direction. Sizes that the owner can choose freely are not among them.
BETTER: dict[str, dict[str, int]] = {
    "suit": {"electronics": -1, "leak": -1, "co2_power": -1},
    "rover": {"efficiency": 1, "idle": -1, "cells": 1, "dust": -1, "work_w": -1, "leak_wk": -1},
    "habitat": {"breaks_mpa": 1, "seam": 1, "areal": -1, "leaks": -1, "lost": -1, "water_back": 1, "oxygen_back": 1, "through": -1, "equipment_w": -1, "food_day": -1},
    "power": {"cells": 1, "dust": -1, "fades": -1, "depth": 1, "battery_fades": -1, "carnot": 1, "hot_c": 1, "fins": 1, "atomic_loss": -1},
    "plant": {"pump_eff": 1, "used": 1, "volt": -1, "steady_w": -1, "yields": 1, "caught": 1, "regained": 1, "soil_kwh": -1},
    "relay": {"dish_eff": 1, "aged": -1, "base_w": -1, "near_w": -1, "far_w": -1},
}


class Held(Trials):
    """The same day at the same place is calculated once, not again for each combination of parts."""

    def __init__(self, env: Any) -> None:
        super().__init__(env, {})
        self._days: dict[tuple[Any, ...], Any] = {}

    def _once(self, key: tuple[Any, ...], make: Callable[[], Any]) -> Any:
        if key not in self._days:
            self._days[key] = make()
        return self._days[key]

    def mars(self, v: dict[str, Any], ls: float, *, storm: bool = False, start: float | None = None, wind: str = "usual") -> Any:
        return self._once(("mars", v["lat"], v["lon"], v.get("begins"), ls, storm, start, wind), lambda: super(Held, self).mars(v, ls, storm=storm, start=start, wind=wind))

    def moon(self, v: dict[str, Any], sun: float | None = None) -> Any:
        return self._once(("moon", v["lat"], v["lon"], sun), lambda: super(Held, self).moon(v, sun))


def cases(t: Trials, j: Any, v: dict[str, Any], leave: tuple[str, ...]) -> tuple[list[Case], list[str]]:
    """Every case of every test that Cortexa can make without the owner's choice of a facility, and the names of those for which ranges are
    calculated. Two cases with the same conditions count once."""
    daily = [Case(TODAY, t.today(j, v), v), *t.worst(j, v)]
    out: list[Case] = []
    for step, group in (("", daily), *((s, t.cases(j, s, v)) for s in STEPS)):
        for c in group:
            twin = next((x for x in out if x.name == c.name), None)
            if twin is not None and (twin.dusty, twin.harder, twin.leave) == (c.dusty, c.harder, (*c.leave, *leave)) and np.array_equal(twin.course.ground, c.course.ground) and np.array_equal(twin.course.beam, c.course.beam):
                continue
            name = c.name if twin is None else f"{c.name} ({BY_ID[step].name.lower()})"
            out.append(replace(c, name=name, leave=(*c.leave, *leave)))
    return out, [c.name for c in daily]


# -- what can be asked --------------------------------------------------------------------------------------------------------------
def levels(kind: Any, id: str) -> dict[str, int | None]:
    """The readiness of each choice of a field, by the register."""
    known = register()
    return {o.id: known.get(o.part).get("trl") if o.part else None for o in kind.get(id).options}


def combinations(kind: Any, v: dict[str, Any], choices: dict[str, list[str]], least: int) -> list[dict[str, str]]:
    """Every combination of the parts to be tried. Parts below the readiness asked for, or without a known one, are left out; the present ones always stay."""
    sets = []
    for id, options in choices.items():
        level = levels(kind, id)
        sets.append([(id, o.id) for o in kind.get(id).options if o.id == v.get(id) or (o.id in options and (level[o.id] or 0) >= least)])
    out = [dict(c) for c in product(*sets)]
    if len(out) > MOST:
        raise CortexaError(f"These are {len(out)} combinations of parts. At most {MOST} are searched at once; choose fewer.")
    return sorted(out, key=lambda c: sum(v.get(k) != x for k, x in c.items()))


def span(kind: Any, id: str, v: dict[str, Any]) -> tuple[float, float] | None:
    """The range in which a size is searched unless the owner says otherwise; None if there is nothing to go by."""
    if (kind.id, id) in P.ROOM:
        return P.ROOM[kind.id, id]
    f = kind.get(id)
    x = v.get(id) or f.start
    if not x:
        return None
    wide = P.WIDER.get((kind.id, id), 4.0)
    low, high = (max(1.0, float(int(x / wide))), max(6.0, wide * x)) if id in P.WHOLE_NUMBERS else (x / wide, x * wide)
    return max(low, f.low if f.low is not None else low), min(high, f.high if f.high is not None else high)


# -- the search ----------------------------------------------------------------------------------------------------------------------
class Search:
    def __init__(self, t: Trials, ask: dict[str, Any], tell: Callable[[float, str], None]) -> None:
        self.t, self.ask, self.tell = t, ask, tell
        self.j = judge(ask["kind"])
        self.kind, self.v = self.j.KIND, ask["values"]
        self.count = 0

    def question(self, choice: dict[str, str]) -> Question:
        """The question for one combination of parts. Sizes that this combination needs and the present design lacks begin as on an empty form."""
        a, base = self.ask, self.v | choice
        base = base | {f.id: f.start for f in self.kind.missing(base) if f.start is not None}
        lacks = [f.name.lower() for f in self.kind.missing(base) if f.id not in a["unknown"]]
        if lacks:
            raise CortexaError("Still empty for this choice: " + ", ".join(lacks) + ".")
        every, daily = cases(self.t, self.j, base, tuple(a["leave"]))
        return Question(self.j, base, axes(self.kind, base, {k: tuple(x) for k, x in a["change"].items()}), every, daily, a["goal"], a["reserve"], a.get("most"), a["figures"], first=self.v)

    def words(self, choice: dict[str, str]) -> str:
        return ", ".join(next(o.name for o in self.kind.get(k).options if o.id == x) for k, x in choice.items()) or "The present parts"

    def lacking(self, q: Question, s: Look) -> list[str]:
        """The checks that keep a design from holding with its reserves."""
        names: dict[str, str] = {}
        for case, d in s.days.items():
            for k in d.checks:
                if (k.margin is None and not k.passes) or (k.margin is not None and k.margin < q.needs(case, k.id) - 1e-9):
                    names[k.id] = k.name
        if q.most is not None and s.kg > q.most:
            names["most"] = "Mass allowed"
        return list(names.values())

    def ends(self, q: Question, x: dict[str, float]) -> list[str]:
        """Sizes that stand at their largest value: a design that fails there may only need more room."""
        return [self.kind.get(a.id).name for a in q.axes if x[a.id] >= a.high * 0.98]

    def value(self, q: Question, x: dict[str, float], s: Look) -> float:
        return s.spare if q.goal == "spare" else s.kg if q.goal == "mass" else float(q.values(x)[q.goal])

    def impossible(self, q: Question) -> list[str]:
        """Checks without a number that fail at every size, and devices that cannot work at the place at all."""
        failed: set[str] | None = None
        for f in (None, 0.1, 0.5, 0.9):
            s = q.look({a.id: q.base[a.id] if f is None else a.at(f) for a in q.axes}, q.cases)
            now = {k.name for n, d in s.days.items() for k in d.checks if (k.margin is None and not k.passes) or (k.idle and n in q.daily)}
            failed = now if failed is None else failed & now
        return sorted(failed or ())

    def present(self, q: Question, choice: dict[str, str]) -> dict[str, Any]:
        """The design as it stands, in the same tests."""
        if any(self.v.get(k) != x for k, x in choice.items()):
            return {}
        s = q.look({a.id: float(q.base[a.id]) for a in q.axes}, q.cases)
        return {"kg": round(s.kg, 3), "goal": round(self.value(q, {}, s), 4), "holds": s.fails <= 0, "why": self.lacking(q, s), "spare": round(s.spare, 4)}

    def describe(self, q: Question, x: dict[str, float], s: Look) -> dict[str, Any]:
        """One proposal: sizes, masses, and the thinnest margin of each check over all cases."""
        v = q.values(x)
        kg = P.weigh(q.parts, v, q.better)
        thin: dict[str, dict[str, Any]] = {}
        for case, d in s.days.items():
            for k in d.checks:
                m = k.margin if k.margin is not None else (9.0 if k.passes else -9.0)
                if k.id not in thin or m - q.needs(case, k.id) < thin[k.id]["over"]:
                    thin[k.id] = {"id": k.id, "name": k.name, "case": case, "margin": k.margin, "needs": round(q.needs(case, k.id), 4), "passes": k.passes, "text": k.text, "over": m - q.needs(case, k.id)}
        checks = sorted(thin.values(), key=lambda c: c["over"])
        edges = []
        for a in q.axes:
            if not a.steps and x[a.id] > a.low and x[a.id] < a.high * 0.999:
                continue
            if x[a.id] in (a.low, a.high) or x[a.id] >= a.high * 0.999:
                edges.append({"id": a.id, "end": "low" if x[a.id] <= a.low else "high", "value": x[a.id]})
        return {"values": v, "kg": round(s.kg, 3), "goal": round(self.value(q, x, s), 4), "holds": s.fails <= 0, "spare": round(s.spare, 4), "parts": [{"id": p.id, "name": p.name, "kg": round(kg[p.id], 3)} for p in q.parts],
                "checks": [{**{k: y for k, y in c.items() if k != "over"}, "decides": c["over"] < 0.03} for c in checks], "edges": edges, "sizes": sorted(x)}

    def _find(self, q: Question, start: list[dict[str, float]], tell: Callable[[float], None], turns: int = 0, near: float = 1.0, series: int = SERIES) -> tuple[dict[str, float], list[str], int]:
        """The sizes, the cases that decided, and how many days were calculated. Runs in a process of its own."""
        before = q.count
        x, _ = q.best(turns or SHORT, lambda f, _: tell(f), start, near, 7 if turns else FEW, series)
        return x, [c.name for c in q.active], q.count - before

    def _took(self, q: Question, found: tuple[dict[str, float], list[str], int]) -> tuple[dict[str, float], Look]:
        x, names, count = found
        q.active = [c for c in q.cases if c.name in names]
        q.active.sort(key=lambda c: names.index(c.name))
        self.count += count
        return x, q.look(x, q.cases)

    def _worth(self, q: Question, x: dict[str, float], s: Look) -> float:
        """The less, the better."""
        return -s.spare if q.goal == "spare" else self.value(q, x, s)

    def _stand(self, row: dict[str, Any], q: Question, x: dict[str, float], s: Look) -> tuple[float, float]:
        """Writes into the table how a combination of parts stands; returns by what combinations are put in order."""
        fits = s.fails <= 0
        row |= {"goal": round(self.value(q, x, s), 4), "kg": round(s.kg, 3), "holds": fits, "why": [] if fits else self.lacking(q, s), "ends": [] if fits else self.ends(q, x)}
        return max(s.fails, 0.0), self._worth(q, x, s) if fits else 0.0

    def run(self) -> dict[str, Any]:
        a = self.ask
        verdict.DRAWS[0] = False
        self.tell(0.0, "The days at the place")
        now: dict[str, Any] = {}
        table: list[dict[str, Any]] = []
        asked: list[tuple[dict[str, Any], Question]] = []
        for c in combinations(self.kind, self.v, a["choices"], a["level"]):
            row: dict[str, Any] = {"choice": c, "name": self.words(c), "goal": None, "kg": None, "holds": False, "why": [], "ends": []}
            table.append(row)
            try:
                q = self.question(c)
            except CortexaError as e:
                row["why"] = [e.message]
                continue
            now = now or self.present(q, c)
            row["why"] = self.impossible(q)
            self.count += q.count
            if not row["why"]:
                asked.append((row, q))
        if not asked:
            return self._end(table, None, None, None, [], now)

        # every combination shortly; the first answer is where the others begin as well
        what = f"{len(asked)} combinations of parts" if len(asked) > 1 else asked[0][0]["name"]
        self.tell(0.05, what)
        here = [{x.id: float(q.base[x.id]) for x in q.axes} for _, q in asked]
        first = self._find(asked[0][1], [here[0]], lambda f: self.tell(0.05 + 0.02 * f, what))
        rest = together(list(range(1, len(asked))), lambda i, t: self._find(asked[i][1], [here[i], here[i] | {k: x for k, x in first[0].items() if k in here[i]}], t), lambda f: self.tell(0.07 + 0.28 * f, what))
        order = []
        for (row, q), f in zip(asked, [first, *rest], strict=True):
            x, s = self._took(q, f)
            order.append((self._stand(row, q, x, s), row, q, x))
        order.sort(key=lambda y: y[0])

        self.tell(0.35, "The best ones thoroughly")
        # three independent searches for each, because one alone may end in a wrong corner, and a last one around their best
        top = order[:FINER]
        three = together([(y, i) for y in top for i in range(3)], lambda a, t: self._find(a[0][2], [a[0][3]], t, LONG, 1.0, SERIES + a[1]), lambda f: self.tell(0.35 + 0.17 * f, "The best ones thoroughly"))
        starts = []
        for n, (_, _, q, _) in enumerate(top):
            tried = [self._took(q, f) for f in three[3 * n:3 * n + 3]]
            q.active = [c for c in q.cases if any(c.name in f[1] for f in three[3 * n:3 * n + 3])]
            starts.append(min(tried, key=lambda y, q=q: (max(y[1].fails, 0.0), self._worth(q, y[0], y[1])))[0])
        fine = together(list(zip(top, starts, strict=True)), lambda a, t: self._find(a[0][2], [a[1]], t, LONG // 2, 0.25), lambda f: self.tell(0.52 + 0.08 * f, "The best ones thoroughly"))
        done = []
        for (_, row, q, _), f in zip(top, fine, strict=True):
            x, s = self._took(q, f)
            if s.fails <= 0:
                before = q.count
                _, x, s = q.plainer(x, s, lambda *_: self.tell(0.6, "Parts that are almost nothing"))
                self.count += q.count - before
            row["thorough"] = True
            done.append((self._stand(row, q, x, s), row, q, x, s))
        _, row, q, x, s = min(done, key=lambda y: y[0])
        row["best"] = True
        single = self.describe(q, x, s) if s.fails <= 0 else None
        near = None if single else self.describe(q, x, s) | {"why": self.lacking(q, s)}
        firm = None
        if single and a["goal"] != "spare":
            before = q.count
            x, s, ok = q.robust(LONG // 2, a["origins"], lambda f, t: self.tell(0.6 + 0.25 * f, t), x)
            if ok:
                q, x, s = q.plainer(x, s, lambda *_: self.tell(0.85, "Parts that are almost nothing"), a["origins"])
            self.count += q.count - before
            r = q.spread(x, a["origins"])
            ok = ok and min(c["holds"] for c in r["cases"]) >= ranges.ENOUGH
            firm = self.describe(q, x, s) | {"robust": ok, "shares": [{"name": c["name"], "holds": c["holds"]} for c in r["cases"]], "ranges": r["summary"]}
        elif single:
            r = q.spread(x, a["origins"])
            single["shares"], single["ranges"] = [{"name": c["name"], "holds": c["holds"]} for c in r["cases"]], r["summary"]
        gains = self.improve(q, x) if single and s.fails <= 0 else []
        return self._end(table, single, firm, near, gains, now)

    def improve(self, q: Question, x: dict[str, float]) -> list[dict[str, Any]]:
        """What a better technology would bring: each figure alone a fifth better, and everything else fitted to it again."""
        ideas: list[tuple[str, str, str, float, float]] = []
        for p in q.parts:
            for f in p.figures:
                if f.value and all(f.id != i[0] for i in ideas):  # two parts may share a figure
                    ideas.append((f.id, f.name, f.unit, f.value, f.value * (1 - FIFTH if f.more else 1 + FIFTH)))
        shown = {f.id: f for f in self.kind.shown(q.base)}
        for id, way in BETTER[self.kind.id].items():
            f, v = shown.get(id), q.base.get(id)
            if f is None or not v or id in x:
                continue
            full = 100.0 if f.unit == "%" else 1.0 if f.unit == "share" else None
            better = v * (1 - FIFTH) if way < 0 else v + min(FIFTH * v, 0.5 * (full - v)) if full else v * (1 + FIFTH)
            ideas.append((id, f.name, f.unit, float(v), float(better)))

        def attempt(idea: tuple[str, str, str, float, float], tell: Callable[[float], None]) -> dict[str, Any] | None:
            id, name, unit, old, new = idea
            p = copy(q)
            p.better, p.active, p.count = {id: new}, list(q.active), 0
            y, s = p.best(SHORT, lambda f, _: tell(f), [x], 0.12, crowd=FEW)
            if s.fails > 0:
                return None
            return {"id": id, "name": name, "unit": unit, "now": old, "better": float(f"{new:.4g}"), "goal": round(self.value(p, y, s), 4), "gain": round(was - p.score(y)[1], 4), "count": p.count}

        was = q.score(x)[1]
        what = "What an improvement brings"
        found = [g for g in together(ideas, attempt, lambda f: self.tell(0.85 + 0.15 * f, what)) if g]
        self.count += sum(g.pop("count") for g in found)
        return sorted(found, key=lambda g: -g["gain"])

    def ends_of(self, d: dict[str, Any]) -> list[str]:
        return [self.kind.get(e["id"]).name for e in d["edges"] if e["end"] == "high"]

    def _end(self, table: list[dict[str, Any]], single: Any, firm: Any, near: Any, gains: list[Any], now: dict[str, Any]) -> dict[str, Any]:
        goal = self.ask["goal"]
        unit = "kg" if goal == "mass" else "" if goal == "spare" else self.kind.get(goal).unit
        name = {"mass": "Mass" if self.kind.id in P.WHOLE else "Mass of the parts", "spare": "Thinnest margin"}.get(goal) or self.kind.get(goal).name
        if single is None:
            outcome, text = "exceeds_limit", "No design was found that holds in every test with the reserve asked for."
            if near:
                text += f" The nearest one lacks: {', '.join(w.lower() for w in near['why'])}."
                at = self.ends_of(near)
                if at:
                    text += f" There {', '.join(n.lower() for n in at)} {'stands' if len(at) == 1 else 'stand'} at the largest value allowed; a wider range may help."
        else:
            show = firm if firm and firm["robust"] else single
            outcome = "within_limits" if show is firm else "exceeds_limit" if firm else "within_limits"
            said = f"{show['goal'] * 100:.0f} %" if goal == "spare" else f"{verdict.amount(show['goal'])} {unit}".strip()
            was = now.get("goal")
            text = f"{name}: {said}" + (f" instead of {verdict.amount(was)} {unit}".rstrip() if was is not None and goal != "spare" else "") + "."
            if now.get("holds") is False:
                text += " The present design does not hold with this reserve."
            text += " The proposal holds in every test, and in at least 95 of 100 combinations of what is uncertain." if show is firm else (
                " The proposal holds in every test with single figures, but no design was found that also holds in 95 of 100 combinations of what is uncertain." if firm else
                f" The proposal holds in {min(c['holds'] for c in single['shares']) * 100:.0f} % of the combinations of what is uncertain.")
        return {"outcome": outcome, "summary": text, "goal": goal, "goal_name": name, "unit": unit, "count": self.count, "now": now, "table": table, "single": single, "robust": firm, "nearest": near, "improve": gains,
                "enough": ranges.ENOUGH}
