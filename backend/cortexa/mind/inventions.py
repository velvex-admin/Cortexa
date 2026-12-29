"""The second mind before an invention: what decides each check, what is only assumed, and which single change would mend it (D-127)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.evidence import ranges
from cortexa.proving import verdict
from cortexa.proving.judges import judge
from cortexa.proving.ladder import THIN
from cortexa.proving.trials import Trials
from cortexa.search import parts as P
from cortexa.search.hands import together
from cortexa.search.run import cases, levels, span

SHOWN, STEPS = 6, 7  # checks that are explained; halvings on the way to the smallest change


class Eye:
    """Looks at one design on its planned day and in its worst cases."""

    def __init__(self, t: Trials, j: Any, values: dict[str, Any], leave: tuple[str, ...]) -> None:
        self.j, self.v = j, values
        every, daily = cases(t, j, values, leave)
        self.cases = [c for c in every if c.name in daily]
        self.over = {c.name: {k: x for k, x in c.values.items() if values.get(k) != x} for c in self.cases}
        self.thin = getattr(j, "THINNEST", {})
        self.count = 0

    def look(self, v: dict[str, Any]) -> dict[str, dict[str, Any]]:
        """Each check at its thinnest: margin beyond the reserve that is asked for."""
        out: dict[str, dict[str, Any]] = {}
        for c in self.cases:
            self.count += 1
            for k in self.j.day(v | self.over[c.name], c.course, dusty=c.dusty, harder=c.harder, leave=c.leave, **({"light": c.light} if c.light is not None else {})).checks:
                room = max(float(k.margin), -60.0) - min(THIN, self.thin.get(k.id, THIN)) if k.margin is not None else (0.0 if k.passes else -1.0)
                if k.id not in out or room < out[k.id]["room"]:
                    out[k.id] = {"id": k.id, "name": k.name, "room": room, "passes": k.passes, "margin": k.margin, "text": k.text, "case": c.name}
        return out


def _bad(s: dict[str, dict[str, Any]]) -> float:
    return sum(max(-k["room"], 0.0) + (0.05 if k["passes"] is False else 0.0) for k in s.values()) if s else 9.0


def read(t: Trials, ask: dict[str, Any], tell: Callable[[float, str], None] = lambda *_: None) -> dict[str, Any]:
    j, values = judge(ask["kind"]), ask["values"]
    kind = j.KIND
    was, verdict.DRAWS[0] = verdict.DRAWS[0], False
    try:
        tell(0.02, "The days at the place")
        eye = Eye(t, j, values, tuple(ask["leave"]))
        base = eye.look(values)
        fields = [f for f in kind.shown(values) if not f.options and isinstance(values.get(f.id), int | float) and values[f.id] and f.id not in kind.aim and f.id not in ranges.DECIDED.get(kind.id, ()) and f.unit != "text"]
        chosen = set(P.USUAL.get(kind.id, ())) | set(P.FREE.get(kind.id, {}))  # sizes that the owner decides: no test is needed to know them
        shown = sorted(base.values(), key=lambda k: k["room"])[:SHOWN]

        def moved(v: dict[str, Any]) -> dict[str, float] | None:
            try:
                return {k: s["room"] for k, s in eye.look(values | v).items()}
            except (CortexaError, ArithmeticError, ValueError):
                return None

        def clip(f: Any, x: float) -> float:
            return min(max(x, f.low if f.low is not None else x), f.high if f.high is not None else x)

        tell(0.1, "What decides each check")
        more = {f.id: clip(f, values[f.id] * 1.1) if abs(clip(f, values[f.id] * 1.1) - values[f.id]) > 1e-9 else clip(f, values[f.id] * 0.9) for f in fields}
        tried = together(fields, lambda f, _: moved({f.id: more[f.id]}), lambda x: tell(0.1 + 0.25 * x, "What decides each check"))
        gain = {f.id: {k: (r[k] - s["room"]) * (1 if more[f.id] > values[f.id] else -1) for k, s in base.items() if k in r} for f, r in zip(fields, tried, strict=True) if r}
        open_ = [i for i in ranges.inputs(j, values, ask["origins"], without=tuple(ask["unknown"])) if i.id in values]
        ends = together([(i.id, x) for i in open_ for x in (i.low, i.high)], lambda e, _: moved({e[0]: e[1]}), lambda x: tell(0.35 + 0.25 * x, "What is only assumed"))
        name = {f.id: f for f in kind.fields}
        rows = []
        for k in shown:
            first = sorted(((id, g.get(k["id"], 0.0)) for id, g in gain.items() if abs(g.get(k["id"], 0.0)) > 2e-3), key=lambda e: -abs(e[1]))[:4]
            swing = [(i, a.get(k["id"], k["room"]), b.get(k["id"], k["room"])) for n, i in enumerate(open_) if (a := ends[2 * n]) and (b := ends[2 * n + 1])]
            whole = sum((b - a) ** 2 for _, a, b in swing) or 1.0
            carried = sorted((s for s in swing if abs(s[2] - s[1]) > 5e-3), key=lambda s: -abs(s[2] - s[1]))[:4]
            slack = min(THIN, eye.thin.get(k["id"], THIN)) if k["margin"] is not None else 0.0
            rows.append({"text": f"{k['name']}: {k['text']}", "met": k["passes"] is not False, "margin": k["margin"], "case": k["case"],
                         "limits": [{"at": id, "of": "", "name": name[id].name, "unit": name[id].unit, "gain": round(g * 100, 2)} for id, g in first],
                         "rests": [{"at": i.id, "of": "", "name": i.name, "unit": i.unit, "thought": i.value, "low": i.low, "high": i.high, "why": i.why, "turns": (a + slack < 0) != (b + slack < 0), "share": round((b - a) ** 2 / whole, 3)} for i, a, b in carried]})
        weigh: dict[str, float] = {}
        for k, r in zip(shown, rows, strict=True):
            for c in (c for c in r["rests"] if c["at"] not in chosen):
                weigh[c["at"]] = weigh.get(c["at"], 0.0) + c["share"] * (3.0 if c["turns"] else 1.0 if k["room"] < 0 else 0.3)
        best = max(weigh, key=lambda i: weigh[i]) if weigh else None
        test = next((i for i in open_ if i.id == best), None)

        tell(0.6, "Changes that would mend it")
        bad, changes = _bad(base), []
        if bad > 0:
            def mend(f: Any, _: Any) -> dict[str, Any] | None:
                """The smallest change of one value that makes everything hold, or helps most."""
                r = span(kind, f.id, values)
                if r is None:
                    return None
                now, found = float(values[f.id]), None
                for end in r:
                    s = eye.look(values | {f.id: end})
                    if _bad(s) < bad * 0.98:
                        low, high = 0.0, 1.0
                        if _bad(s) <= 0:
                            for _ in range(STEPS):
                                mid = (low + high) / 2
                                low, high = (low, mid) if _bad(eye.look(values | {f.id: now + mid * (end - now)})) <= 0 else (mid, high)
                        x = float(f"{now + high * (end - now):.3g}")
                        left = _bad(eye.look(values | {f.id: x}))
                        if found is None or left < found["left"]:
                            found = {"id": f.id, "name": f.name, "unit": f.unit, "from": now, "to": x, "left": left, "all": left <= 0, "real": None}
                return found

            helps = [f for f in fields if f.id in chosen and any(g > 2e-3 for g in map(abs, gain.get(f.id, {}).values())) and f.id not in (*P.CHOICES.get(kind.id, ()), "leak")]
            changes += [c for c in together(helps, mend, lambda x: tell(0.6 + 0.25 * x, "Changes that would mend it")) if c]
        others = []
        for id in P.CHOICES.get(kind.id, ()):
            f, trl = kind.get(id), levels(kind, id)
            for o in f.options:
                if o.id != values.get(id):
                    others.append((f, o, trl[o.id]))

        def other(e: Any, _: Any) -> dict[str, Any] | None:
            f, o, level = e
            v = values | {f.id: o.id}
            v |= {m.id: m.start for m in kind.missing(v) if m.start is not None}
            if [m for m in kind.missing(v) if m.id not in ask["unknown"]]:
                return None
            try:
                left = _bad(eye.look(v))
            except (CortexaError, ArithmeticError, ValueError):
                return None
            return {"id": f.id, "name": f.name, "unit": "", "from": next(q.name for q in f.options if q.id == values.get(f.id)), "to": o.name, "option": o.id, "left": left, "all": left <= 0, "real": o.part or None, "level": level}
        changes += [c for c in together(others, other, lambda x: tell(0.85 + 0.14 * x, "Other principles for its parts")) if c and (c["left"] < bad * 0.98 or c["all"])]
    finally:
        verdict.DRAWS[0] = was
    changes.sort(key=lambda c: (not c["all"], c["left"]))
    good = sum(c["all"] for c in changes)
    text = "Every check holds with its reserve on the planned day and in the worst cases." if bad <= 0 else (f"{good} single change{'s' if good != 1 else ''} would make everything hold with its reserve." if good else "No single change makes everything hold with its reserve. The search can change several sizes at once.")
    return {"ready": True, "fine": bad <= 0, "text": text, "goals": rows, "test": {"of": "", "name": test.name, "unit": test.unit, "thought": test.value, "low": test.low, "high": test.high} if test else None,
            "changes": [{k: v for k, v in c.items() if k != "left"} for c in changes[:10]], "count": eye.count + 2 * len(open_) * len(eye.cases) + len(fields) * len(eye.cases)}
