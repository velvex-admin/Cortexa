"""The owner's machines: plans that can be changed, and built ones that cannot (D-126)."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.experiments import records
from cortexa.faults import rule
from cortexa.laboratory import known, machine, matter, reference, tasks
from cortexa.laboratory.blocks import AROUND, NAMES, PLACES, PROCESSES, STORES, Value
from cortexa.registry import events
from cortexa.registry.db import Database, Tx

ASSUMPTIONS = ["Each store has one temperature, one charge or one content throughout; it does not matter where in it something is.", "A process works by its law alone, without a time to start or stop.",
               "Every value that is not fixed by nature may be off by 5 %, one that nobody has shown by 25 % at first, and by less after each test. The widths are assumptions."]
LIMITS = ["Strength, vibration, wear, leaks, control and safety are not calculated.", "What a block weighs is an estimate from published hardware, one figure for each kind. Small apparatus with pumps, valves and controls comes out far too light.", "The weight of a block moves nothing: a vehicle becomes heavier only by what you put on it.",
          "Gases follow the simple law; at high pressure and near their freezing point they do not.", "Reactions run as fast as you say; whether a catalyst for that exists is not judged.", "What is given as “shown so far” is general technical knowledge without a page that was read for each, unless a source stands beside it.", "Not approved by anyone and not certified."]


def _value(v: Value) -> dict[str, Any]:
    return {k: getattr(v, k) for k in ("id", "name", "unit", "start", "low", "high", "shown", "most", "why", "about", "lower")}


def begins() -> dict[str, dict[str, Any]]:
    """Machines that existed, forecasts, and the open tasks of NASA."""
    return {**known.BEGIN, **{t.id: {"name": t.name, "group": "Open tasks of NASA", "about": f"{t.gap}. NASA asks: {t.asks} Assumed here: {t.ours} On the sheet stands only what must be served; how it is done is still to be invented.", "source": tasks.GAPS, "make": t.make} for t in tasks.TASKS.values()}}


def _words(x: Any, most: int) -> str:
    return " ".join(str(x or "").split())[:most]


class Laboratory:
    def __init__(self, db: Database) -> None:
        self.db = db

    def cases(self) -> list[dict[str, Any]]:
        return [c.as_dict() for c in reference.cases()]

    def about(self) -> dict[str, Any]:
        return {"stores": [{"id": s.id, "name": s.name, "about": s.about, "values": [_value(v) for v in s.values], "measure": machine.MEASURES[s.id]} for s in STORES.values()],
                "processes": [{"id": p.id, "name": p.name, "group": p.group, "about": p.about, "ports": [{"id": x.id, "name": x.name, "kinds": x.kinds, "optional": x.optional} for x in p.ports], "values": [_value(v) for v in p.values],
                               "texts": [{"id": i, "name": n, "start": s} for i, n, s in p.texts]} for p in PROCESSES.values()],
                "around": [_value(v) for v in AROUND], "places": [{"id": k, "name": p["name"], "values": {a.id: p[a.id] for a in AROUND}} for k, p in PLACES.items()], "outside": NAMES,
                "substances": [{"id": s.id, "name": s.name, "gas": bool(s.warms[0])} for s in matter.SUBSTANCES.values()],
                "begin": [{"id": k, "name": b["name"], "group": b["group"], "about": b["about"], "source": b.get("source", "")} for k, b in begins().items()],
                "trust": self.cases(), "assumptions": ASSUMPTIONS, "limits": LIMITS}

    # -- the plans -------------------------------------------------------------------------------------------------------------------------
    def listing(self, project: str) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            tests = self._tests(tx, project)
            return [{"id": r["id"], "name": r["name"], "state": r["state"], "stores": len(r["draft"]["stores"]), "processes": len(r["draft"]["processes"]), "built": sum(1 for t in tests if t["lock"]["machine_id"] == r["id"])}
                    for r in tx.rows("machine", order="updated_at", desc=True, project_id=project)]

    @staticmethod
    def _tests(tx: Tx, project: str) -> list[dict[str, Any]]:
        return tx.rows("experiment", order="created_at", desc=True, project_id=project, kind="principle")

    def create(self, project: str, name: str, begin: str) -> str:
        shelf = begins()
        if begin not in shelf:
            raise CortexaError("There is no such machine to begin from.")
        with self.db.begin() as tx:
            tx.need("project", project)
            now, name = now_iso(), _words(name, 80) or (shelf[begin]["name"] if begin != "empty" else "Machine without a name")
            row = tx.insert("machine", id=new_id(), project_id=project, name=name, aim="", draft=machine.clean(shelf[begin]["make"]()), state="active", created_at=now, updated_at=now)
            events.record(tx, "machine.begun", project_id=project, subject_type="machine", subject_id=row["id"], name=name)
        return row["id"]

    def full(self, id: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            r = tx.need("machine", id)
            tests = [{"id": t["id"], "created_at": t["created_at"], "verdict": t["verdict"], "summary": t["assessment"]["summary"], "guess": t["setup"]["guess"], "surprises": len(t["metrics"]["surprises"]), "digest": t["lock"]["digest"]}
                     for t in self._tests(tx, r["project_id"]) if t["lock"]["machine_id"] == id]
        return {"id": r["id"], "project_id": r["project_id"], "name": r["name"], "aim": r["aim"], "state": r["state"], "plan": r["draft"], "digest": digest(r["draft"]), "answer": machine.answer(r["draft"]), "open": machine.open_values(r["draft"], len(tests)), "tests": tests}

    def change(self, id: str, *, name: str | None = None, aim: str | None = None, plan: dict[str, Any] | None = None, state: str | None = None) -> None:
        new: dict[str, Any] = {"updated_at": now_iso()}
        if name is not None:
            if not _words(name, 80):
                raise CortexaError("The machine needs a name.")
            new["name"] = _words(name, 80)
        if aim is not None:
            new["aim"] = aim.strip()[:2000]
        if state in ("active", "archived"):
            new["state"] = state
        if plan is not None:
            new["draft"] = machine.clean(plan)
        with self.db.begin() as tx:
            tx.need("machine", id)
            tx.update("machine", id, **new)

    # -- built -----------------------------------------------------------------------------------------------------------------------------------
    def build(self, id: str, guess: str, remark: str) -> str:
        """It comes out of the workshop a little different from the drawing, and runs once."""
        with self.db.begin() as tx:
            r, key = tx.need("machine", id), rule.key(tx)
            count = sum(1 for t in self._tests(tx, r["project_id"]) if t["lock"]["machine_id"] == id)
        plan = r["draft"]
        if not plan["goals"]:
            raise CortexaError("Say first what the machine is for: without a goal a test cannot be judged.")
        b = machine.built(plan, key, f"{id}:{count + 1}", count)
        real, thought = b["real"], b["thought"]
        right = (guess == "holds") == (real["outcome"] == "within_limits")
        surprises = b["surprises"]
        text = real["summary"] + (" " + ("One goal comes out" if len(surprises) == 1 else f"{len(surprises)} goals come out") + " clearly different from what was calculated." if surprises else " Nothing came out clearly different from what was calculated.")
        with self.db.begin() as tx:
            row = records.create(tx, project_id=r["project_id"], kind="principle", title=f"{r['name']}, number {count + 1}", purpose=remark, lock={"machine_id": id, "digest": digest(plan), "number": count + 1}, setup={"plan": plan, "guess": guess},
                                 execution={"solver": "Cortexa laboratory"}, metrics={"headline": {"goals": len(real["goals"]), "met": sum(1 for g in real["goals"] if g["met"]), "surprises": len(surprises)}, "right": right, "surprises": surprises,
                                                                                      "thought": [{k: g[k] for k in ("text", "found", "unit", "met")} for g in thought["goals"]], "real": [{k: g[k] for k in ("text", "found", "unit", "met")} for g in real["goals"]], "class": thought["class"]},
                                 outcome=real["outcome"], summary=text, fidelity="L0", evidence="E0" if thought["ahead"] else "E1", assumptions=ASSUMPTIONS, limits=LIMITS, warnings=[a["text"] for a in thought["ahead"]],
                                 event=("machine.built", {"machine_id": id}))
        return row["id"]

    def test(self, id: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            e = records.get(tx, id)
        if e["kind"] != "principle":
            raise CortexaError("That is no test of a machine.")
        return {k: e[k] for k in ("id", "title", "created_at", "verdict", "purpose", "assessment", "metrics")} | {"machine_id": e["lock"]["machine_id"], "guess": e["setup"]["guess"]}
