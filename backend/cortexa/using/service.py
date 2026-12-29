"""Surveys, built inventions, the test stand, and their use at a real place (D-124)."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.fixed import scatter
from cortexa.experiments import records
from cortexa.faults import rule
from cortexa.fleet import days
from cortexa.fleet.yard import Yard
from cortexa.proving import ladder, ledger
from cortexa.proving.judges import judge, trusted, usable
from cortexa.proving.trials import Case, Trials
from cortexa.registry import events
from cortexa.registry.db import Database, Tx
from cortexa.unknown import field
from cortexa.unknown.questions import BY, GAPS, QUESTIONS, TOOL, TOOLS
from cortexa.unknown.reference import CASES
from cortexa.using import effects, meeting

STAND = 4.0  # days on the test stand for one group of the form; an assumption
SPREAD = "The hidden differences follow a fixed rule of Cortexa; how wide they are is an assumption where nobody has published it."


class Using:
    def __init__(self, db: Database, yard: Yard, proving: Trials) -> None:
        self.db, self.yard, self.proving = db, yard, proving

    # -- what is known ----------------------------------------------------------------------------------------------------------------
    def _surveys(self, tx: Tx, project: str) -> list[dict[str, Any]]:
        return [w for w in self.yard.works(tx) if w["kind"] == "survey" and w["project_id"] == project]

    def _uses(self, tx: Tx, project: str) -> list[dict[str, Any]]:
        return tx.rows("experiment", order="created_at", desc=True, project_id=project, kind="use")

    @staticmethod
    def _read(key: str, w: dict[str, Any], question: str, error: float) -> float:
        """What the instrument shows: the truth and its own error."""
        p = w["payload"]
        q = BY[(p["world"], question)]
        z = field.steps(q, field.truth(key, q.world, q.id, p["lat"], p["lon"])) + error * field.STEP * scatter(key, "reading", w["id"], question) / 2
        return field.value(q, z)

    def readings(self, tx: Tx, project: str, world: str) -> dict[str, list[field.Reading]]:
        """Every measurement in this world that has come in, and what earlier uses have shown."""
        key, day = rule.key(tx), days.now(tx)
        out: dict[str, list[field.Reading]] = {}
        for w in self._surveys(tx, project):
            p = w["payload"]
            if p["world"] != world or w["last"] > day:
                continue
            for t in p["tools"]:
                for question, error in TOOL[t].tells.items():
                    if (world, question) in BY:
                        out.setdefault(question, []).append(field.Reading(p["lat"], p["lon"], self._read(key, w, question, error), error * field.STEP / 2))
        for u in self._uses(tx, project):
            for c in u["metrics"]["causes"]:
                if c["ground"] and u["lock"]["world"] == world:
                    out.setdefault(c["fact"][len(effects.GROUND):], []).append(field.Reading(u["lock"]["lat"], u["lock"]["lon"], c["true"], 0.05))
        return out

    def place(self, project: str, world: str, lat: float, lon: float) -> list[dict[str, Any]]:
        """What is known of this place, question by question."""
        if world not in field.RADIUS:
            raise CortexaError("The ground is unknown on the Moon and on Mars. The Earth has been measured.")
        with self.db.begin() as tx:
            seen = self.readings(tx, project, world)
        dark = self.proving.env.shadow.at(lat, lon) if world == "moon" else None
        out = []
        for q in QUESTIONS:
            if q.world != world:
                continue
            k = field.known(q, lat, lon, seen.get(q.id, []))
            dry = q.id == "water" and world == "moon" and not dark
            out.append({"id": q.id, "gap": q.gap, "name": q.name, "unit": q.unit, "says": q.says, "source": {"title": q.source[0], "url": q.source[1]}, "low": k.low, "mid": k.mid, "high": k.high, "usual": [q.low, q.mid, q.high],
                        "measured": k.measured, "count": len(seen.get(q.id, [])), "dry": dry, "tools": [t.id for t in TOOLS if q.id in t.tells and world in t.worlds]})
        return out

    def page(self, project: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            key, day = rule.key(tx), days.now(tx)
            surveys = []
            for w in reversed(self._surveys(tx, project)):
                p, came = w["payload"], w["last"] <= day
                found = [{"question": q, "name": BY[(p["world"], q)].name, "unit": BY[(p["world"], q)].unit, "value": self._read(key, w, q, e), "tool": TOOL[t].name}
                         for t in p["tools"] for q, e in TOOL[t].tells.items() if (p["world"], q) in BY] if came else []
                surveys.append({"id": w["id"], "world": p["world"], "lat": p["lat"], "lon": p["lon"], "place": p["place"], "first": w["first"], "last": w["last"], "tools": [TOOL[t].name for t in p["tools"]], "found": found})
            built = [self._built(tx, t, day) for t in tx.rows("thing", kind="article", project_id=project)]
            uses = [{"id": u["id"], "title": u["title"], "verdict": u["verdict"], "summary": u["assessment"]["summary"], "article": u["lock"]["article"], "place": u["lock"]["place"], "world": u["lock"]["world"], "day": u["lock"]["day"],
                     "guess": u["setup"]["guess"], "right": u["metrics"]["right"], "surprises": u["metrics"]["surprises"], "remark": u["purpose"]} for u in self._uses(tx, project)]
        return {"day": day, "surveys": surveys, "built": built[::-1], "uses": uses, "stand_days": STAND,
                "real": list(CASES), "list": GAPS, "tools": [{"id": t.id, "name": t.name, "about": t.about, "days": t.days, "real": t.real, "worlds": t.worlds, "tells": [BY[(w, q)].name for q in t.tells for w in t.worlds[:1] if (w, q) in BY]} for t in TOOLS]}

    # -- measuring ----------------------------------------------------------------------------------------------------------------------
    def survey(self, project: str, world: str, lat: float, lon: float, place: str, tools: list[str]) -> dict[str, Any]:
        if world not in field.RADIUS:
            raise CortexaError("Surveys are made on the Moon and on Mars.")
        chosen = [TOOL[t] for t in dict.fromkeys(tools) if t in TOOL and world in TOOL[t].worlds]
        if not chosen:
            raise CortexaError("Choose at least one instrument.")
        with self.db.begin() as tx:
            tx.need("project", project)
            longest = max(chosen, key=lambda t: t.days)
            w = self.yard.begin(tx, kind="survey", title=f"Survey: {place}", things=[], steps=[{"name": ", ".join(t.name for t in chosen), "days": longest.days, "basis": "An assumption of Cortexa"}],
                                project_id=project, world=world, lat=lat, lon=lon, place=place, tools=[t.id for t in chosen])
            events.record(tx, "ground.surveyed", project_id=project, subject_type="work", subject_id=w["id"], place=place, world=world, tools=[t.name for t in chosen])
        return w

    # -- the built thing ----------------------------------------------------------------------------------------------------------------
    def build(self, version_id: str) -> str:
        with self.db.begin() as tx:
            v, row, _ = ledger.version(tx, version_id)
            j = judge(row["kind"])
            usable(j, v["choices"]["values"])
            id = self.yard.make(tx, kind="article", type=f"invention:{row['id']}", name=f"{v['name']}, version {v['number']}", project_id=row["project_id"], mark="N", version_id=version_id, type_name=f"{j.KIND.name}: {v['name']}")
            events.record(tx, "invention.built", project_id=row["project_id"], subject_type="thing", subject_id=id, name=v["name"], number=v["number"])
        return id

    def _thing(self, tx: Tx, id: str) -> dict[str, Any]:
        t = tx.get("thing", id)
        if t is None or t["kind"] != "article":
            raise NotFound("That invention has not been built.")
        return t

    def _measured(self, tx: Tx, t: dict[str, Any], day: float) -> tuple[set[str], dict[str, float]]:
        """Groups of the form that the test stand has measured, and single values that a use has shown."""
        groups = {w["payload"]["group"] for w in self.yard.works(tx, t["id"]) if w["kind"] == "stand" and w["last"] <= day}
        shown = {c["fact"]: c["true"] for u in self._uses(tx, t["project_id"]) if u["lock"]["article"] == t["id"] for c in u["metrics"]["causes"] if not c["ground"]}
        return groups, shown

    def _facts(self, tx: Tx, t: dict[str, Any], day: float) -> tuple[Any, dict[str, Any], tuple[str, ...], list[effects.Fact], str]:
        v, row, _ = ledger.version(tx, t["payload"]["version_id"])
        j = judge(row["kind"])
        values, leave, _ = usable(j, v["choices"]["values"])
        without = tuple(f.id for f in j.KIND.missing(j.KIND.clean(v["choices"]["values"])))
        wide, why = effects.novelty(min((p["trl"] for p in ladder.parts(j.KIND, values) if p["trl"]), default=9))
        key = rule.key(tx)
        first = effects.article(j, values, v["choices"]["origins"], key, t["id"], wide, {}, without)
        groups, shown = self._measured(tx, t, day)
        known = {f.id: f.true for f in first if f.tool in groups} | shown
        return j, values, leave, effects.article(j, values, v["choices"]["origins"], key, t["id"], wide, known, without), why

    def _built(self, tx: Tx, t: dict[str, Any], day: float) -> dict[str, Any]:
        j, values, _, facts, why = self._facts(tx, t, day)
        works = [w for w in self.yard.works(tx, t["id"]) if w["last"] > day]
        groups = []
        for g, name, about in j.KIND.groups:
            of = [f for f in facts if f.tool == g]
            if of:
                groups.append({"id": g, "name": name, "about": about, "facts": [{"id": f.id, "name": f.name, "unit": f.unit, "drawn": values[f.id], "low": f.low, "high": f.high, "measured": f.expected if f.known else None} for f in of]})
        return {"id": t["id"], "name": t["name"], "serial": t["serial"], "kind": j.KIND.id, "kind_name": j.KIND.name, "version_id": t["payload"]["version_id"], "day": t["day"], "world": values["body"], "place": values.get("place"),
                "lat": values["lat"], "lon": values["lon"], "groups": groups, "why": why, "busy": max((w["last"] for w in works), default=None)}

    def stand(self, id: str, group: str) -> dict[str, Any]:
        """The built thing goes on the test stand: one group of its properties is measured."""
        with self.db.begin() as tx:
            t = self._thing(tx, id)
            j = self._facts(tx, t, days.now(tx))[0]
            name = next((n for g, n, _ in j.KIND.groups if g == group), None)
            if name is None:
                raise CortexaError("There is no such group.")
            return self.yard.begin(tx, kind="stand", title=f"{t['name']} on the test stand: {name.lower()}", things=[id], steps=[{"name": name, "days": STAND, "basis": "An assumption of Cortexa"}], project_id=t["project_id"], group=group)

    # -- its use --------------------------------------------------------------------------------------------------------------------------
    def _ready(self, id: str, lat: float | None, lon: float | None) -> tuple[Any, dict[str, Any], list[Case], list[effects.Fact], dict[str, Any], float]:
        with self.db.begin() as tx:
            t, day = self._thing(tx, id), days.now(tx)
            j, values, leave, facts, _ = self._facts(tx, t, day)
            if busy := [w for w in self.yard.works(tx, id) if w["last"] > day]:
                raise CortexaError(f"It is busy: {busy[0]['title'].lower()}.")
            if lat is not None and lon is not None:
                values = values | {"lat": lat, "lon": lon}
            key, seen = rule.key(tx), self.readings(tx, t["project_id"], values["body"]) if not hasattr(j, "space") else {}
        trusted(j.KIND.id)
        if not hasattr(j, "space"):
            place = (values["lat"], values["lon"])
            dark = self.proving.env.shadow.at(*place) if values["body"] == "moon" else None
            facts = facts + effects.ground(j.KIND.id, values, key, place, seen, dark)
        cases = [Case("The planned day at the place", self.proving.today(j, values), values), *self.proving.worst(j, values)]
        return j, values, [Case(c.name, c.course, c.values, c.dusty, c.harder, c.note, (*c.leave, *leave)) for c in cases], facts, t, day

    def foresee(self, id: str, lat: float | None = None, lon: float | None = None) -> dict[str, Any]:
        """What can be expected before the thing is used, and which open question matters most."""
        j, values, cases, facts, _, _ = self._ready(id, lat, lon)
        thought, by = meeting.foresee(j, cases, facts, self.proving.shifted), {f.id: f for f in facts}
        hangs = [h | {"name": by[h["fact"]].name, "unit": by[h["fact"]].unit, "low": by[h["fact"]].low, "high": by[h["fact"]].high, "expected": by[h["fact"]].expected, "known": by[h["fact"]].known, "ground": h["fact"].startswith(effects.GROUND),
                      "tool": self._shows(j, by[h["fact"]])} for h in thought["hangs"][:8]]
        return thought | {"hangs": hangs, "place": values.get("place"), "world": values["body"]}

    @staticmethod
    def _shows(j: Any, f: effects.Fact) -> dict[str, str]:
        if f.id.startswith(effects.GROUND):
            return {"id": f.tool, "name": TOOL[f.tool].name if f.tool else "", "where": "place"}
        return {"id": f.tool, "name": next((n for g, n, _ in j.KIND.groups if g == f.tool), ""), "where": "stand"}

    def use(self, id: str, guess: str, remark: str = "", lat: float | None = None, lon: float | None = None, place: str = "") -> dict[str, Any]:
        """The thing meets the world as it is. `guess`: what the owner expects, "holds" or "fails"."""
        j, values, cases, facts, t, day = self._ready(id, lat, lon)
        thought = meeting.foresee(j, cases, facts, self.proving.shifted)
        real = meeting.face(j, cases, facts, self.proving.shifted, thought)
        by = {f.id: f for f in facts}
        causes = [c | {"shows": self._shows(j, by[c["fact"]])} for c in real["causes"]]
        surprises = [r for c in real["cases"] for r in c["checks"] if r["surprise"]]
        right = guess == ("holds" if real["holds"] else "fails")
        where = place or values.get("place") or "the place"
        bad = next((c for c in real["cases"] if not c["holds"]), None)
        said = (f"It did what it was built for at {where}." if bad is None else f"{bad['name']}: {bad['summary']}") + (
            f" {len({r['id'] for r in surprises})} thing{'s' if len({r['id'] for r in surprises}) != 1 else ''} came out differently from what could be expected." if surprises else " Nothing came out differently from what could be expected.")
        with self.db.begin() as tx:
            return records.create(
                tx, project_id=t["project_id"], kind="use", title=f"{t['name']} ({t['serial']}) at {where}", purpose=remark,
                lock={"article": id, "version_id": t["payload"]["version_id"], "world": values["body"], "lat": values["lat"], "lon": values["lon"], "place": where, "day": day},
                setup={"guess": guess, "sure": thought["sure"], "expected": thought["holds"]}, execution={"method": j.METHOD},
                metrics={"headline": {}, "cases": real["cases"], "causes": causes, "right": right, "surprises": len({r["id"] for r in surprises}), "expected": thought["holds"], "sure": thought["sure"]},
                outcome="within_limits" if real["holds"] else "exceeds_limit", summary=said, fidelity="L1", evidence="E1", assumptions=[*j.ASSUMPTIONS, SPREAD],
                limits=[*j.LIMITS, "The true ground of this place is known to nobody. Cortexa has set one that is possible after all that is published."],
                event=("invention.used", {"place": where, "right": right}))
