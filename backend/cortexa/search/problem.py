"""One question to the search: what may change, what must hold, and what is better (D-91)."""

from __future__ import annotations

from collections.abc import Callable
from copy import copy
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.evidence import ranges
from cortexa.proving.ladder import THIN
from cortexa.proving.trials import Case, Trials
from cortexa.search import parts as P
from cortexa.search.hands import together
from cortexa.search.seek import SERIES, Axis, axis, seek

SMALL = 0.1  # of the largest value allowed: such a part is tried without
HARDLY = 0.003  # so much worse a design may be for having one part fewer
ROUNDS = 8  # how often unfavourable combinations are added until the ranges hold


@dataclass
class Look:
    """What the calculations say about one design."""
    kg: float
    fails: float  # sum of what is missing to the reserves; 0 if everything holds
    spare: float  # the thinnest margin
    days: dict[str, Any] = field(default_factory=dict)


@dataclass
class Question:
    j: Any
    base: dict[str, Any]  # the present design, with the choices of this search
    axes: list[Axis]
    cases: list[Case]  # every case that must hold; the values in them are those of `base`, some of them changed by the case
    daily: list[str]  # names of the cases for which ranges are calculated: the planned day and the worst ones
    goal: str  # mass, spare, or the field that shall be least
    reserve: float = THIN
    most: float | None = None  # the greatest mass allowed
    figures: dict[str, float] = field(default_factory=dict)
    better: dict[str, float] = field(default_factory=dict)  # other values of figures and fields, to see what they would bring
    first: dict[str, Any] | None = None  # the present design with its own choices; the masses on the form belong to it

    def __post_init__(self) -> None:
        self.parts = P.of(self.j.KIND.id, self.base, self.figures)
        self.whole = P.WHOLE.get(self.j.KIND.id, ())
        self.over = {c.name: {k: x for k, x in c.values.items() if self.base.get(k) != x} for c in self.cases}
        touched = {k for o in self.over.values() for k in o} & {a.id for a in self.axes}
        if touched:
            raise CortexaError("This value is set by the tests themselves and cannot be searched: " + ", ".join(sorted(touched)) + ".")
        self.first = self.first or self.base
        self.now: dict[str, float] = {}  # kg of the present parts, for each mass on the form
        kept = P.of(self.j.KIND.id, self.first, self.figures)
        heavy = P.weigh(kept, self.first)
        for m in self.whole:
            self.now[m] = sum(heavy[p.id] for p in kept if p.into == m)
        thin = getattr(self.j, "THINNEST", {})
        self.thin = {k: min(x, self.reserve * x / THIN) for k, x in thin.items()}
        self.active = list(self.cases)
        self.moves: dict[str, dict[str, tuple[float, float]]] = {}  # unfavourable combinations: what each value is multiplied by, and what is added
        self.count = 0

    # -- one design ---------------------------------------------------------------------------------------------------------------
    def values(self, x: dict[str, float]) -> dict[str, Any]:
        """The whole form for a design. Where the form names a total mass, it follows the parts."""
        v = self.base | {k: b for k, b in self.better.items() if k in self.base} | x
        kg = P.weigh(self.parts, v, self.better)
        for m in self.whole:
            v[m] = float(f"{self.first[m] - self.now[m] + sum(kg[p.id] for p in self.parts if p.into == m):.4g}")
        return v

    def kg(self, v: dict[str, Any]) -> float:
        return float(sum(v[m] for m in self.whole)) if self.whole else sum(P.weigh(self.parts, v, self.better).values())

    def needs(self, case: str, check: str) -> float:
        """The reserve asked for. In an unfavourable combination the design must only just hold."""
        return 0.0 if case in self.moves else self.thin.get(check, self.reserve)

    def under(self, case: str, v: dict[str, Any]) -> dict[str, Any]:
        """The values of a design in one case."""
        out = v | self.over[case]
        for k, (times, plus) in self.moves.get(case, {}).items():
            f = self.j.KIND.get(k)
            out[k] = min(max(out[k] * times + plus, f.low if f.low is not None else -np.inf), f.high if f.high is not None else np.inf)
        return out

    def look(self, x: dict[str, float], cases: list[Case] | None = None, limit: float = np.inf) -> Look:
        v = self.values(x)
        kg = self.kg(v)
        out = Look(kg, 0.0, 9.0)
        if self.whole and min(v[m] for m in self.whole) <= 0:
            return Look(kg, 99.0, -1.0)
        if self.most is not None and kg > self.most:
            out.fails += kg / self.most - 1
        for c in self.active if cases is None else cases:
            if out.fails > limit:
                break
            d = self.j.day(self.under(c.name, v), c.course, dusty=c.dusty, harder=c.harder, leave=c.leave, **({"light": c.light} if c.light is not None else {}))
            self.count += 1
            out.days[c.name] = d
            if not d.checks:
                out.fails += 9.0
            for k in d.checks:
                if k.margin is None:
                    out.fails += 0.0 if k.passes else 1.0
                else:
                    m = max(float(k.margin), -5.0)
                    out.spare = min(out.spare, m)
                    out.fails += max(self.needs(c.name, k.id) - m, 0.0) + (0.0 if k.passes else 0.05)
        return out

    def score(self, x: dict[str, float], limit: float = np.inf) -> tuple[float, float]:
        s = self.look(x, limit=limit)
        return s.fails, -s.spare if self.goal == "spare" else s.kg if self.goal == "mass" else self.values(x)[self.goal]

    def cheap(self, x: dict[str, float]) -> float:
        if self.goal == "spare":
            return -np.inf
        v = self.values(x)
        return self.kg(v) if self.goal == "mass" else v[self.goal]

    # -- the search ---------------------------------------------------------------------------------------------------------------
    def best(self, turns: int, tell: Callable[[float, str], None], start: list[dict[str, float]] | None = None, near: float = 1.0, crowd: int = 7, series: int = SERIES) -> tuple[dict[str, float], Look]:
        """The best design for all cases. Cases that never decide are left out on the way and tried again at the end."""
        here = {a.id: float(self.base[a.id]) for a in self.axes}
        start = start or [here]
        if len(self.active) == len(self.cases) and len(self.cases) > 3:
            self.active = self._deciding(start[0])
        for _ in range(4):
            x = seek(self.axes, self.cheap, self.score, start, turns, lambda f: tell(f, ""), near, series=series, crowd=crowd)[0]
            whole = self.look(x, self.cases)
            new = [c for c in self.cases if c not in self.active and self._short(whole, c) > 0]
            if not new:
                return x, whole
            self.active += new
            start, near = [x], min(near, 0.3)
        return x, whole

    def _short(self, s: Look, c: Case) -> float:
        return sum(1.0 if k.margin is None and not k.passes else max(self.needs(c.name, k.id) - k.margin, 0.0) if k.margin is not None else 0.0 for k in s.days[c.name].checks)

    def _deciding(self, x: dict[str, float]) -> list[Case]:
        """The cases that are the hardest for some check, at the present design and at a few others."""
        found: set[str] = set()
        worst: list[tuple[float, str]] = []
        for f in (None, 0.25, 0.75):
            s = self.look(x if f is None else {a.id: a.at(f) for a in self.axes}, self.cases)
            hardest: dict[str, tuple[float, str]] = {}
            for name, d in s.days.items():
                for k in d.checks:
                    m = (k.margin if k.margin is not None else (9.0 if k.passes else -9.0)) - self.needs(name, k.id)
                    if k.id not in hardest or m < hardest[k.id][0] - 1e-9:
                        hardest[k.id] = (m, name)
            found |= {n for _, n in hardest.values()}
            worst += hardest.values()
        often = {n: sum(m < 0 for m, x in worst if x == n) for n in found}
        return sorted((c for c in self.cases if c.name in found), key=lambda c: -often[c.name])

    def plainer(self, x: dict[str, float], s: Look, tell: Callable[[float, str], None], origins: dict[str, Any] | None = None) -> tuple[Question, dict[str, float], Look]:
        """The same design without the parts that are almost nothing, if it then holds as well and is hardly worse: fewer parts are better
        parts. With `origins` it must also hold in 95 of 100 combinations."""
        tiny = [a.id for a in self.axes if a.low == 0 and 0 < x[a.id] <= SMALL * a.high]
        for ids in ([tiny] if len(tiny) > 1 else []) + [[i] for i in tiny]:
            if any(x[i] == 0 for i in ids):
                continue
            q = copy(self)
            q.axes, q.base = [b for b in self.axes if b.id not in ids], self.base | dict.fromkeys(ids, 0.0)
            q.cases, q.active, q.over, q.moves, q.count = list(self.cases), list(self.active), dict(self.over), dict(self.moves), 0
            y, t = q.best(20, tell, [{k: v for k, v in x.items() if k not in ids}], 0.2)
            good = t.fails <= 0 and self._nearly(q, y, x)
            if good and origins is not None:
                y, t, good = q.robust(20, origins, tell, y)
                good = good and t.fails <= 0 and self._nearly(q, y, x)
            self.count += q.count
            if good:
                q.count = self.count
                return q.plainer(y | dict.fromkeys(ids, 0.0), t, tell, origins)
        return self, x, s

    def _nearly(self, q: Question, y: dict[str, float], x: dict[str, float]) -> bool:
        was = self.score(x)[1]
        return q.score(y)[1] <= was + HARDLY * abs(was)

    # -- with ranges --------------------------------------------------------------------------------------------------------------
    def spans(self, v: dict[str, Any], x: dict[str, float], origins: dict[str, Any]) -> list[ranges.Input]:
        """The ranges as the evidence book has them. What the search has chosen counts as entered."""
        return ranges.inputs(self.j, v, origins | {k: {"basis": "entered"} for k in (*x, *self.whole)})

    def today(self, v: dict[str, Any]) -> list[Case]:
        return [replace(c, values=v | self.over[c.name]) for c in self.cases if c.name in self.daily]

    def spread(self, x: dict[str, float], origins: dict[str, Any]) -> dict[str, Any]:
        """The ranges of a design, calculated as the evidence book does."""
        v = self.values(x)
        return ranges.calculate(self.j, self.today(v), self.spans(v, x, origins), Trials.shifted, alone=False)

    def robust(self, turns: int, origins: dict[str, Any], tell: Callable[[float, str], None], start: dict[str, float]) -> tuple[dict[str, float], Look, bool]:
        """The best design that holds in 95 of 100 combinations of what is uncertain. Combinations in which it fails become cases of their
        own, and the search begins again: optimisation with scenarios (Calafiore and Campi 2006). At the end all combinations are counted."""
        x, s = start, self.look(start, self.cases)
        for i in range(ROUNDS):
            tell(i / ROUNDS, "Reserves for what is uncertain")
            new = self._unfavourable(x, origins)
            if not new:
                return x, s, True
            for c, moves in new:
                self.cases.append(c)
                self.over[c.name], self.moves[c.name] = c.values, moves
            self.active += [c for c, _ in new]
            y, s = self.best(turns, lambda f, _, i=i: tell((i + f) / ROUNDS, "Reserves for what is uncertain"), [x], 0.35)
            if s.fails > 0:
                y, s = self.best(2 * turns, lambda f, _, i=i: tell((i + f) / ROUNDS, "Reserves for what is uncertain"), [y])
            if s.fails > 0:
                return y, s, False
            x = y
        return x, s, not self._unfavourable(x, origins)

    def _unfavourable(self, x: dict[str, float], origins: dict[str, Any]) -> list[tuple[Case, dict[str, tuple[float, float]]]]:
        """For each case that fails in more than 5 of 100 combinations: those that must hold as well, the hardest one for each check. The
        very worst twentieth may go on failing."""
        v = self.values(x)
        spans = self.spans(v, x, origins)
        points = ranges.combinations(spans)
        may = int((1 - ranges.ENOUGH) * len(points))
        given = [{s.id: float(y) for s, y in zip(spans, p, strict=True)} for p in points]
        today = self.today(v)

        def fails(work: tuple[Case, range], tell: Callable[[float], None]) -> list[tuple[int, dict[str, float]]]:
            c, some = work
            out = []
            for r in some:
                t = ranges.changed(c, given[r], Trials.shifted)
                d = self.j.day(t.values, t.course, dusty=c.dusty, harder=c.harder, leave=c.leave)
                wrong = {k.id: -float(k.margin) if k.margin is not None and k.margin < 0 else 0.5 for k in d.checks if not k.passes}
                if wrong:
                    out.append((r, wrong))
            return out

        pieces = [(c, range(i, min(i + 32, len(points)))) for c in today for i in range(0, len(points), 32)]
        found = dict(zip([(c.name, some.start) for c, some in pieces], together(pieces, fails, lambda _: None), strict=True))
        self.count += len(points) * len(today)
        out = []
        for c in today:
            bad = [(r, given[r], wrong) for (name, _), some in found.items() if name == c.name for r, wrong in some]
            if len(bad) <= may:
                continue
            most = {k: max(w.get(k, 0.0) for _, _, w in bad) for k in {k for _, _, w in bad for k in w}}
            bad.sort(key=lambda b: -sum(w / most[k] for k, w in b[2].items()))
            left = bad[may:]
            for r in sorted({max(left, key=lambda b, k=k: b[2].get(k, 0.0))[0] for k in most if any(k in b[2] for b in left)}):
                name = f"{c.name}, unfavourable combination {r + 1}"
                if name in self.over:
                    continue
                own = given[r]
                moves = {s.id: (1.0, own[s.id] - s.value) if s.unit in ranges.STEP else (own[s.id] / s.value, 0.0) for s in spans if not s.id.startswith("outside.")}
                out.append((replace(ranges.changed(c, {k: y for k, y in own.items() if k.startswith("outside.")}, Trials.shifted), name=name, values=dict(self.over[c.name])), moves))
        return out


def axes(kind: Any, base: dict[str, Any], change: dict[str, tuple[float, float]]) -> list[Axis]:
    """The sizes that may change, each within its limits and those of the form. Only those that this design has."""
    out = []
    shown = {f.id for f in kind.shown(base)}
    for id, (low, high) in change.items():
        f = kind.get(id)
        if id not in shown:
            continue
        low, high = max(low, f.low if f.low is not None else low), min(high, f.high if f.high is not None else high)
        if high < low:
            raise CortexaError(f"{f.name}: the largest value lies below the smallest.")
        if high > low:
            out.append(axis(id, float(low), float(high), id in P.WHOLE_NUMBERS))
    return out
