"""The real programmes as the owner carries them on: which step is open, what it asks for, and what counts as done (D-87).

What was done before 31 December 2026 stands in the register. Everything after that is a decision of the owner, kept for ever: a step
flown, with the flights that show it, or a step taken as done because Cortexa does not calculate it. Nothing is skipped: a step whose
needs are not met is refused, with their names.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from functools import lru_cache
from typing import Any

from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.ids import new_id, now_iso
from cortexa.gaps import crafts as opened
from cortexa.gaps import ledger as completions
from cortexa.industry import craft as crafts
from cortexa.industry.register import register
from cortexa.missions import proof
from cortexa.missions.own import NAMES
from cortexa.missions.tasks import TASKS, Leg, Task
from cortexa.registry import events
from cortexa.registry.db import Tx

Flown = Callable[[str], tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]]  # record, flight, craft that took part


# -- the ladder of the real programmes ------------------------------------------------------------------------------------------------

class Step:
    """One real event. Several programmes may count it as theirs."""

    __slots__ = ("any", "entry", "key", "made_of", "names", "needs", "raw", "task")

    def __init__(self, key: str, entry: dict[str, Any], raw: dict[str, Any]) -> None:
        self.key, self.entry, self.raw = key, entry, raw
        self.names = [key]
        self.needs: list[str] = []
        self.any: list[list[str]] = []
        self.made_of: list[str] = []
        self.task: Task = TASKS.get(key, Task())

    @property
    def done(self) -> bool:
        return self.raw["state"] == "done"


@lru_cache(maxsize=1)
def ladder() -> dict[str, Step]:
    entries = [e for e in register().entries.values() if e["kind"] == "programme"]
    raw = {f"{e['id']}/{s['id']}": (e, s) for e in entries for s in e["steps"]}
    out = {k: Step(k, e, s) for k, (e, s) in raw.items() if not s.get("same")}
    for k, (_, s) in raw.items():
        if s.get("same"):
            out[s["same"]].names.append(k)
    for step in out.values():
        for k in step.names:
            home, s = k.split("/")[0], raw[k][1]
            step.needs += [x for n in s["needs"] if (x := _plain(raw, f"{home}/{n}")) not in step.needs and x != step.key]
            if s.get("needs_any"):
                step.any.append([_plain(raw, f"{home}/{n}") for n in s["needs_any"]])
            step.made_of += [_plain(raw, n) for n in s.get("made_of", [])]
    return out


def _plain(raw: dict[str, Any], key: str) -> str:
    return str(raw[key][1].get("same") or key)


def find(programme: str, step: str) -> Step:
    key = f"{programme}/{step}"
    for s in ladder().values():
        if key in s.names:
            return s
    raise NotFound("There is no such step.")


# -- where the owner stands ------------------------------------------------------------------------------------------------------------

class Standing:
    """Every step of every programme, for one project."""

    def __init__(self, tx: Tx, project_id: str) -> None:
        self.tx, self.project_id = tx, project_id
        self.own = {r["step"]: r for r in tx.rows("programme_step", project_id=project_id) if r["withdrawn_at"] is None and r["step"] in ladder()}  # a programme of the owner's own keeps its steps elsewhere
        self._state: dict[str, str] = {}

    def state(self, key: str) -> str:
        """done: before the end of 2026; flown, taken: by the owner; follows: all its parts are done; open: its turn has come; waits."""
        if key not in self._state:
            s = ladder()[key]
            self._state[key] = ("done" if s.done else self.own[key]["how"] if key in self.own else "follows" if s.made_of and all(self.is_done(k) for k in s.made_of) and not self.missing(s)
                                else "waits" if s.made_of or self.missing(s) else "open")
        return self._state[key]

    def is_done(self, key: str) -> bool:
        return self.state(key) in ("done", "flown", "taken", "follows")

    def missing(self, s: Step) -> list[str]:
        """The steps that must come first and are not done."""
        out = [k for k in s.needs if not self.is_done(k)]
        for group in s.any:
            if not any(self.is_done(k) for k in group):
                out += group[:1] if len(group) == 1 else ["|".join(group)]
        return out

    def words(self, missing: list[str]) -> str:
        return "; ".join(" or ".join(f"“{ladder()[k].raw['name']}”" for k in m.split("|")) for m in missing)

    def trusts(self, key: str, seen: set[str] | None = None) -> list[str]:
        """Steps that were only taken as done and on which this one rests, however far back."""
        seen = set() if seen is None else seen
        out = []
        for k in [*ladder()[key].needs, *ladder()[key].made_of, *(x for g in ladder()[key].any for x in g if self.is_done(x))]:
            if k in seen or ladder()[k].done:
                continue
            seen.add(k)
            out += ([k] if self.state(k) == "taken" else []) + self.trusts(k, seen)
        return out

    def must_be_open(self, s: Step) -> None:
        state = self.state(s.key)
        if state == "done":
            raise CortexaError("This step was done before the end of 2026.")
        if state in ("flown", "taken"):
            raise CortexaError("This step is done already. Withdraw it first if you want to do it anew.")
        if s.made_of:
            raise CortexaError("This step is made of others and is done when they are: " + self.words(s.made_of) + ".")
        if m := self.missing(s):
            raise CortexaError(f"The turn of “{s.raw['name']}” has not come. First: {self.words(m)}.", missing=m)

    def on_it(self, key: str) -> list[str]:
        """Decisions of the owner that rest on this step."""
        return [k for k in self.own if k != key and (key in ladder()[k].needs or any(key in g and not any(self.is_done(x) for x in g if x != key) for g in ladder()[k].any) or any(key in ladder()[n].made_of for n in ladder()[k].needs))] if key in ladder() else []


def overview(tx: Tx, project_id: str) -> list[dict[str, Any]]:
    """Every programme with its progress, and the steps whose turn has come."""
    st, out = Standing(tx, project_id), []
    for e in register().entries.values():
        if e["kind"] != "programme":
            continue
        rows = [_brief(st, find(e["id"], s["id"])) | {"id": s["id"], "name": s["name"], "date": s.get("date")} for s in e["steps"]]
        out.append({"id": e["id"], "name": e["name"], "owner": e.get("owner"), "country": e.get("country"), "status": e.get("status"), "summary": e.get("summary"), "steps": len(rows),
                    "done": sum(r["state"] in ("done", "flown", "taken", "follows") for r in rows), "yours": sum(r["state"] in ("flown", "taken", "follows") for r in rows),
                    "open": [r for r in rows if r["state"] == "open"]})
    return out


def _brief(st: Standing, s: Step) -> dict[str, Any]:
    return {"key": s.key, "state": st.state(s.key), "kind": "flight" if s.task.legs else "made_of" if s.made_of else "ground"}


def programme(tx: Tx, project_id: str, id: str) -> dict[str, Any]:
    e = register().get(id)
    if e["kind"] != "programme":
        raise NotFound("There is no such programme.")
    st, steps = Standing(tx, project_id), []
    here = {find(id, s["id"]).key: s["id"] for s in e["steps"]}
    for raw in e["steps"]:
        s = find(id, raw["id"])
        steps.append(_brief(st, s) | {"id": raw["id"], "name": raw["name"], "date": raw.get("date"), "what": raw["what"], "needs": [here[k] for k in [*s.needs, *s.made_of, *(x for g in s.any for x in g)] if k in here],
                                      "trusts": len(st.trusts(s.key)) if st.is_done(s.key) and not s.done else 0})
    return {"id": id, "name": e["name"], "summary": e.get("summary"), "now": e.get("now"), "steps": steps}


def step(tx: Tx, project_id: str, programme_id: str, step_id: str) -> dict[str, Any]:
    """One step in full: what it is, what it needs, how it is carried out, and what was decided."""
    s, st = find(programme_id, step_id), Standing(tx, project_id)
    raw = next(x for x in register().get(programme_id)["steps"] if x["id"] == step_id)
    sources = register().sources
    row = st.own.get(s.key)

    def link(k: str) -> dict[str, Any]:
        n = ladder()[k]
        return {"programme": n.key.split("/")[0], "id": n.key.split("/")[1], "name": n.raw["name"], "of": n.entry["name"], "state": st.state(k)}

    return _brief(st, s) | {
        "id": step_id, "programme": programme_id, "name": raw["name"], "what": raw["what"], "proves": raw["proves"], "date": raw.get("date"), "source": sources.get(raw.get("source")), "uses": [{"id": u, "name": register().get(u)["name"]} for u in raw.get("uses", [])],
        "also": [{"programme": k.split("/")[0], "id": k.split("/")[1], "of": register().get(k.split("/")[0])["name"]} for k in s.names if k.split("/")[0] != programme_id],
        "needs": [link(k) for k in s.needs], "needs_any": [[link(k) for k in g] for g in s.any], "made_of": [link(k) for k in s.made_of], "why": s.task.why,
        "blocked": st.words(st.missing(s)) if st.state(s.key) == "waits" and not s.made_of else "", "trusts": [link(k) for k in st.trusts(s.key)] if not s.done else [],
        "legs": [{"id": g.id, "name": g.name, "asks": [n.text() for n in g.proves], "assumed": list(g.assumed), "ready": g.plan is not None, "crew": g.crew, "completed": [{"entry": id, "name": register().get(id)["name"], "number": v["number"]} for id, v in completed_for(tx, project_id, g).items()], "flights": flights(tx, project_id, s, g)} for g in s.task.legs],
        "decision": {k: row[k] for k in ("id", "how", "flights", "result", "note", "created_at")} if row else None,
        "past": [{k: r[k] for k in ("id", "how", "created_at", "withdrawn_at", "withdrawn_note")} for r in tx.rows("programme_step", order="created_at", desc=True, project_id=project_id, step=s.key) if r["withdrawn_at"]],
        "rules": rules(s),
    }


def rules(s: Step) -> list[dict[str, Any]]:
    """The published rules that a flight of this kind falls under."""
    want: list[str] = []
    for g in s.task.legs:
        kinds = {(n.kind, n.data.get("world")) for n in g.proves}
        want += ["review-frr", "review-pfar"]
        if g.crew:
            want += ["human-rating-certificate", "launch-abort"]
        if ("uncrewed", None) in kinds:
            want.append("human-rating-flight-test")
        rocket = next((n.data["id"] for n in g.proves if n.kind == "rocket"), "")
        want += {"sls-block-1": ["weather-sls"], "falcon-9": ["weather-falcon9-crew"] if g.crew else []}.get(rocket, [])
        if ("landed", "moon") in kinds or ("orbit", "moon") in kinds:
            want.append("protection-moon")
        if ("landed", "mars") in kinds:
            want.append("protection-mars-lander")
        if ("toward", "mars") in kinds:
            want.append("protection-mars-launcher")
    by = {r["id"]: r for r in register().rules}
    return [{k: by[i].get(k) for k in ("id", "title", "text")} for i in dict.fromkeys(want) if i in by]


def mission_id(s: Step, leg: Leg) -> str:
    return f"{s.key}#{leg.id}"


def may_fly(tx: Tx, project_id: str, mission: str) -> None:
    """A flight that is to count for a step is refused while the turn of the step has not come."""
    key, _, leg = mission.partition("#")
    s = find(*key.split("/", 1)) if "/" in key else None
    if s is None or not any(g.id == leg for g in s.task.legs):
        raise NotFound("There is no such step.")
    Standing(tx, project_id).must_be_open(s)


def flights(tx: Tx, project_id: str, s: Step, leg: Leg) -> list[dict[str, Any]]:
    rows = tx.rows("experiment", order="created_at", desc=True, project_id=project_id, kind="flight", mission_id=mission_id(s, leg))
    return [{"id": r["id"], "title": r["title"], "verdict": r["verdict"], "summary": r["assessment"]["summary"], "at": r["created_at"]} for r in rows[:6]]


# -- preparing a flight -------------------------------------------------------------------------------------------------------------------

def completed_for(tx: Tx, project_id: str, leg: Leg) -> dict[str, dict[str, Any]]:
    """The newest versions of what the owner has completed and what this flight uses."""
    p = leg.plan or {}
    rocket = p.get("rocket") or {}
    named = {c["of"] for c in p.get("craft") or [] if "of" in c and not c.get("apart")} | ({rocket["register"]} if rocket.get("register") and not (rocket.get("without") or rocket.get("ship")) else set())
    return {id: v for id in sorted(named) if (v := completions.newest(tx, project_id, id))}


def prepare(tx: Tx, project_id: str, s: Step, leg_id: str, fleet: list[dict[str, Any]], completed: bool = False) -> dict[str, Any]:
    """The proposal for one flight of a step, written out: figures of the register, assumed ones named, and the craft that earlier flights left.
    `completed`: craft and rocket that the owner has completed take the place of the assumed figures."""
    Standing(tx, project_id).must_be_open(s)
    leg = next((g for g in s.task.legs if g.id == leg_id), None)
    if leg is None:
        raise NotFound("There is no such flight.")
    if leg.plan is None:
        raise CortexaError("Too little is published for a proposal. Plan a flight of your own under Test and hand it in here.")
    tagged = {r["id"] for r in tx.rows("experiment", project_id=project_id, kind="flight") if r["mission_id"]}
    rows = sorted(fleet, key=lambda c: c["flight"] not in tagged)  # craft of the programmes before those of trials

    def craft_with(part: str) -> str:
        c = next((c for c in rows if any(p["name"] == part for p in c["parts"])), None)
        if c is None:
            before = next((g for g in s.task.legs if g.id != leg.id and any(n.kind == "remains" and n.data["part"] == part or n.kind == "filled" and n.data["part"] == part for n in g.proves)), None)
            raise CortexaError(f"This flight needs “{part}” in space, and it is not there. " + (f"First comes the flight “{before.name}”." if before else "The flight that left it was set aside, or another flight has used it."))
        return str(c["id"])

    p = copy.deepcopy(leg.plan)
    mine = completed_for(tx, project_id, leg)
    if completed and (id := (p.get("rocket") or {}).get("register")) in mine:
        p["rocket"] = {**p["rocket"], "completion": mine[id]["id"]}
    p["waiting"] = [{"station": w.split(":", 1)[1]} if w.startswith("station:") else {"craft": craft_with(w), "name": w} for w in p.get("waiting") or []]
    if p.get("resume"):
        p["resume"] = craft_with(p["resume"])
        p.pop("craft", None)
    elif p.get("craft"):
        p["craft"] = [q for c in p["craft"] for q in built(c, mine.get(c.get("of", "")) if completed and not c.get("apart") else None)]
        names = [q["name"] for q in p["craft"]]
        for x in p["steps"]:
            if x.get("parts") == ["*"]:
                x["parts"] = names
    if leg.crew:
        p["crew"] = leg.crew
    said = list(leg.assumed)
    if completed and mine:
        said = [*(f"{register().get(id)['name']} flies as you completed it, version {v['number']}, in place of the figures assumed below." for id, v in mine.items()), *said]
    p["assumed"] = said
    return {"plan": p, "mission_id": mission_id(s, leg), "assumed": said, "completed": [{"entry": id, "name": register().get(id)["name"], "number": v["number"]} for id, v in mine.items()]}


def built(spec: dict[str, Any], mine: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """The parts of a craft: from the register, with the assumed figures of the task put in, or those of the owner's completed version."""
    if "of" not in spec:
        return [dict(spec)]
    if mine:
        rows = opened.flown(opened.read(spec["of"]), mine["choices"]["values"], mine["number"], load=spec["load"])
        return [p | {k: v for k, v in spec["change"].get(i, {}).items() if k == "name"} | ({"completion": mine["id"]} if p.get("completed") else {}) for i, p in enumerate(rows)]
    out = []
    for i, p in enumerate(crafts.parts(register().get(spec["of"]))):
        change = spec["change"].get(i, {})
        p = {k: v for k, v in p.items() if k not in ("missing", "notes")} | change
        if any(k in change for k in ("dry_kg", "propellant_kg", "thrust_n", "isp_s")):
            p["basis"] = "assumed"
        if i == 0:
            p["dry_kg"] += spec["load"]
        out.append(p)
    return out


# -- deciding -------------------------------------------------------------------------------------------------------------------------------

def assess(tx: Tx, project_id: str, s: Step, chosen: dict[str, str], flown: Flown, gates: Callable[[dict[str, Any], dict[str, Any]], list[dict[str, Any]]], counts: Callable[[str], bool]) -> dict[str, Any]:
    """The assessment after the flight: does what was flown show what the step asks for? Nothing is stored."""
    st = Standing(tx, project_id)
    st.must_be_open(s)
    if not s.task.legs:
        raise CortexaError("This step is not flown. " + s.task.why)
    since = max((st.own[k]["created_at"] for k in s.needs if k in st.own), default="")
    legs, before, models = [], "", set[str]()
    for g in s.task.legs:
        id = chosen.get(g.id) or next((f["id"] for f in flights(tx, project_id, s, g) if f["verdict"] == "holds" and counts(f["id"])), None)
        points: list[dict[str, Any]] = []
        if id is None:
            legs.append({"id": g.id, "name": g.name, "flight": None, "points": [{"state": "open", "text": "No flight has been calculated for this, or none held."}]})
            continue
        e, f, stood = flown(id)
        if e["project_id"] != project_id or e["kind"] != "flight":
            raise CortexaError("That is not a flight of this project.")
        x = proof.facts(e, f, stood)
        models |= x["models"]
        points.append({"state": "met" if x["ok"] else "open", "text": "The flight was carried out to its end within all limits." if x["ok"] else "The flight failed: " + e["assessment"]["summary"]})
        if not counts(id):
            points.append({"state": "open", "text": "This flight was set aside as a trial, so it proves nothing."})
        if e["created_at"] <= max(since, before):
            points.append({"state": "open", "text": "It was calculated before the step that must come first was done. Calculate it again now."})
        for n in g.proves:
            good, seen = proof.shown(n, x)
            points.append({"state": "met" if good else "open", "text": n.text(), "seen": seen})
        points += gates(e, f)
        before = e["created_at"]
        legs.append({"id": g.id, "name": g.name, "flight": {"id": id, "title": e["title"], "at": e["created_at"]}, "points": points})
    for other in ladder().values():  # hardware that people may only use after steps of its own
        if s.key in other.made_of and (hardware := {u for u in other.raw.get("uses", []) if register().get(u)["kind"] == "lander"}) & models and (m := st.missing(other)):
            legs[-1]["points"].append({"state": "open", "text": f"{register().get(sorted(hardware & models)[0])['name']} may carry people only after: {st.words(m)}."})
    points = [p for g in legs for p in g["points"]]
    answer = "not accepted" if any(p["state"] == "open" for p in points) else "accepted with remarks" if any(p["state"] == "action" for p in points) else "accepted"
    return {"answer": answer, "legs": legs, "trusts": [ladder()[k].raw["name"] for k in st.trusts(s.key)]}


def accept(tx: Tx, project_id: str, s: Step, result: dict[str, Any]) -> dict[str, Any]:
    if result["answer"] == "not accepted":
        return result
    ids = [g["flight"]["id"] for g in result["legs"]]
    _decide(tx, project_id, s, "flown", ids, result, "")
    return result


def take(tx: Tx, project_id: str, s: Step, note: str) -> None:
    """The owner takes a step as done that Cortexa cannot calculate. It is marked so wherever something rests on it."""
    Standing(tx, project_id).must_be_open(s)
    if s.task.legs:
        raise CortexaError("This step can be flown, so it cannot be taken as done. Calculate its flight.")
    _decide(tx, project_id, s, "taken", [], {"answer": "taken as done", "why": s.task.why}, note)


def _decide(tx: Tx, project_id: str, s: Step, how: str, ids: list[str], result: dict[str, Any], note: str) -> None:
    row = tx.insert("programme_step", id=new_id(), project_id=project_id, step=s.key, how=how, flights=ids, result=result, note=" ".join(note.split())[:400], created_at=now_iso())
    events.record(tx, "step.accepted" if how == "flown" else "step.taken", project_id=project_id, subject_type="programme_step", subject_id=row["id"], step=s.key, name=s.raw["name"], programme=s.entry["name"], answer=result["answer"])


def withdraw(tx: Tx, project_id: str, s: Step, note: str = "") -> None:
    st = Standing(tx, project_id)
    row = st.own.get(s.key)
    if row is None:
        raise CortexaError("There is nothing to withdraw: this step was not done by you.")
    if later := st.on_it(s.key):
        raise CortexaError(f"Later steps rest on this one. Withdraw first: {st.words(later)}.")
    tx.update("programme_step", row["id"], withdrawn_at=now_iso(), withdrawn_note=" ".join(note.split())[:400])
    events.record(tx, "step.withdrawn", project_id=project_id, subject_type="programme_step", subject_id=row["id"], step=s.key, name=s.raw["name"], programme=s.entry["name"])


def relies(tx: Tx, flight: str) -> str | None:
    """The step that a flight has proved; while it stands, the flight cannot be set aside."""
    for r in tx.rows("programme_step"):
        if r["withdrawn_at"] is None and flight in r["flights"]:
            return str(ladder()[r["step"]].raw["name"]) if r["step"] in ladder() else NAMES.get(r["step"].split("/")[-1], r["step"])
    return None
