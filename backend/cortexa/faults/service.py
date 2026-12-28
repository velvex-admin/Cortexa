"""From the rocket as it was built to the inquiry after its failure (D-108, D-113)."""

from __future__ import annotations

import math
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.faults import inquiry, readings, rule
from cortexa.faults import afar
from cortexa.faults.afar import ALL as CAUSES
from cortexa.faults.afar import TESTS as GUARDS
from cortexa.faults.afar import fits as applies
from cortexa.faults.catalogue import CHANNELS
from cortexa.fleet import days
from cortexa.fleet.launch import Busy
from cortexa.fleet.yard import Yard
from cortexa.industry.register import register
from cortexa.registry import projects
from cortexa.registry.db import Tx

# Days of the acts of an inquiry. Real ones took 45 days (Ariane 501) and 56 (Vega VV15) to their report; the single acts are estimates.
ACTS = {"first": 5.0, "branch": 2.0, "stand": 14.0, "parts": 10.0, "change": 20.0, "show": 14.0}
RETURNED = (16, 33, 53, 56, 119, 172)  # days from a failure to the next flight: Falcon 9 2024, New Glenn 2026 (clearance), Soyuz 2018, Falcon 1 2008, Alpha 2025 (clearance), H3 2026
RESERVE = {"id": "reserve", "name": "Nothing broke: the plan had no reserve", "part": "Plan"}


def stages_of(rocket: dict[str, Any], back: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """The stages as the catalogue asks for them."""
    from cortexa.flight.plan import rocket as vehicle  # only here: it reads large tables
    v = vehicle({k: x for k, x in rocket.items() if k != "made"}, 0.0, fairing=False)
    return [{"name": s.name, "role": s.role, "solid": s.solid, "engines": s.engines, "propellant_kg": round(s.propellant)} for s in v.stages]


def type_of(rocket: dict[str, Any]) -> tuple[str, str]:
    e = rocket.get("entry")
    return (e["id"], e["name"]) if e else (f"design:{rocket.get('asset') or rocket.get('version')}", rocket["name"])


def craft_of(full: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    """The parts of the craft of a plan, and the world where it begins."""
    if full.get("resume"):
        return list(full["resume"]["parts"]), str(full["resume"]["world"])
    parts = list(full.get("craft") or [])
    if ship := (full.get("rocket") or {}).get("ship"):  # the last stage is itself a craft that goes on, as with Starship: what fails on its way home is its own
        entry = (full.get("rocket") or {}).get("entry") or {}
        last = ((entry.get("stages") or [{}])[-1].get("figures") or {})
        parts.append({"name": f"The ship of {entry['name']}" if entry.get("name") else str(ship.get("name") or "Ship"), "model": f"{entry.get('id') or 'own'}{SHIP}", "shell": "belly",
                      "dry_kg": float(ship.get("dry_kg") or (last.get("dry_mass_kg") or {}).get("value") or 1e5), "propellant_kg": float((last.get("propellant_kg") or {}).get("value") or 0.0)})
    return parts, str((full.get("pad") or {}).get("world") or "earth")


def row_of(far: dict[str, Any]) -> dict[str, Any]:
    """The craft as the inquiry sees it: with the phases of the step in which it failed."""
    k = int(far["wrong"]["step"])
    return far["stage"] | {"does": far["phases"][k] if k < len(far["phases"]) else far["stage"]["does"]}


SHIP = "-ship"  # a craft that is the last stage of its rocket


class Inquiries:
    def __init__(self, yard: Yard) -> None:
        self.yard = yard

    # -- before the flight ---------------------------------------------------------------------------------------------------------
    def flown(self, tx: Tx, type_: str) -> int:
        """Real flights of this type since the freeze that count."""
        aside = set(projects.get_setting(tx, "flights_aside", []))
        return sum(1 for e in tx.rows("experiment", kind="flight") if e["id"] not in aside and type_ in ((e["lock"].get("built") or {}).get("type"), (e["lock"].get("afar") or {}).get("type")))

    def changed(self, tx: Tx, type_: str) -> set[str]:
        """Causes for which a change of this type has been shown to work."""
        return {str(q["result"]["cause"]) for q in tx.rows("inquiry", type=type_, state="closed") if q["result"].get("cause")}

    def grounded(self, tx: Tx, type_: str) -> dict[str, Any] | None:
        """Why this type may not fly: an inquiry of the owner's own, or one of its real maker."""
        aside = set(projects.get_setting(tx, "flights_aside", []))
        for q in tx.rows("inquiry", type=type_):
            if q["grounds"] and q["state"] != "closed" and q["flight_id"] not in aside:
                return {"kind": "own", "id": q["id"], "flight": q["flight_id"], "day": None, "text": f"{q['type_name']} stands still since the failure of day {q['day']:g}. " + ("Its cause has to be found first." if q["state"] == "open" else "Its cause is known; what follows from it has to be changed and shown.")}
        real = register().grounded.get(type_)
        if real and (until := self.real_until(real)) > days.now(tx):
            return {"kind": "real", "id": None, "flight": None, "day": until, "text": f"{real['said']} Cortexa takes day {until:.0f}: {real['basis']}"}
        return None

    @staticmethod
    def real_until(real: dict[str, Any]) -> float:
        if real.get("until"):
            return days.since(real["until"])
        middle = sorted(RETURNED)[len(RETURNED) // 2 - 1: len(RETURNED) // 2 + 1]
        return float(max(0, math.ceil(days.since(real["since"]) + sum(middle) / 2)))

    def must_fly(self, tx: Tx, rocket: dict[str, Any]) -> None:
        if g := self.grounded(tx, type_of(rocket)[0]):
            raise Busy(g["text"], g["day"])

    def build(self, tx: Tx, rocket: dict[str, Any], things: dict[str, Any], guards: list[str], back: list[dict[str, Any]] | None) -> dict[str, Any] | None:
        """The rocket that will fly, as it was built. None: this is switched off, or a failure was chosen."""
        if not rule.on():
            return None
        t, name = type_of(rocket)
        stages = stages_of(rocket)
        f = (rocket.get("entry") or {}).get("figures") or {}
        n, good = ((f.get(k) or {}).get("value") for k in ("flights", "successes"))
        record = (float(n), float(good if good is not None else n)) if rocket.get("entry") and n is not None else None
        again = {int(b["stage"]): b["ids"][0] for b in things.get("boosters") or [] if len(b["ids"]) == 1 and b["ids"][0] != "new"}
        got = rule.build(rule.key(tx), t, self.flown(tx, t), stages, record=record, serials=again, guards=[g for g in guards if g in GUARDS], fixed=self.changed(tx, t), returns=bool(back))
        if got["wrong"]:
            got["wrong"]["engines"] = stages[int(got["wrong"]["stage"])]["engines"]
        return got | {"type": t, "type_name": name, "stages_": stages, "made": rule.made(got, stages)}

    def craft(self, tx: Tx, full: dict[str, Any], guards: list[str]) -> dict[str, Any] | None:
        """The craft that will fly, as it was built (D-118). None: this is switched off, or after the climb nothing is left for it to do."""
        parts, world = craft_of(full)
        row = afar.stage(full["steps"], parts, world)
        if not rule.on() or row is None:
            return None
        t, name = afar.type_of(parts)
        if not full.get("resume") and (g := self.grounded(tx, t)):  # what already flies may go on: the owner can still try to save it
            raise Busy(g["text"], g["day"])
        f = (register().entries.get(t[6:].removesuffix(SHIP)) or {}).get("figures") or {}
        n, good = ((f.get(k) or {}).get("value") for k in ("flights", "successes"))
        record = (float(n), float(good if good is not None else n)) if n is not None else None
        got = afar.build(rule.key(tx), t, self.flown(tx, t), full["steps"], parts, world, record=record, guards=[g for g in guards if g in afar.GUARDS], fixed=self.changed(tx, t))
        return got | {"type": t, "type_name": name, "stage": row, "phases": [sorted(x) for x in afar.phases(full["steps"], {str(p.get("shell") or "") for p in parts}, world)]}

    @staticmethod
    def measure_craft(far: dict[str, Any], f: dict[str, Any], full: bool) -> dict[str, Any] | None:
        """The readings of the craft around its failure. None: nothing went wrong in it."""
        if not far.get("wrong") or not (f.get("marks") or {}).get("afar"):
            return None
        return readings.record_afar(far["wrong"], f, row_of(far), full)

    @staticmethod
    def open_craft(tx: Tx, flight: str, project_id: str, far: dict[str, Any], f: dict[str, Any], r: dict[str, Any], *, day: float, accepted: list[str], guards: list[str]) -> str:
        id = new_id()
        tx.insert("inquiry", id=id, project_id=project_id, flight_id=flight, type=far["type"], type_name=far["type_name"], day=day, grounds=int(not f["ok"]), hidden={"wrong": far["wrong"], "stages": {}, "found": far["found"]},
                  setup={"stages": [row_of(far)], "returned": False, "accepted": accepted, "guards": guards, "full": r["full"], "ok": f["ok"], "why": f["why"], "end": r["end"]}, state="open", result={"asked": {}, "spent": 0.0}, updated_at=now_iso(), created_at=now_iso())
        return id

    # -- after it --------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def measure(built: dict[str, Any], f: dict[str, Any], full: bool) -> dict[str, Any] | None:
        """The readings of a flight. None: it never left the ground."""
        if not any(s["kind"] == "climb" for s in f["stretches"]):
            return None
        return readings.record(built["wrong"], built["stages"], f, built["stages_"], full)

    @staticmethod
    def due(built: dict[str, Any], f: dict[str, Any], r: dict[str, Any] | None) -> bool:
        """Did something go wrong in the rocket that the plan did not foresee?"""
        failed, marks = not f["ok"], f.get("marks") or {}
        weak = bool(f.get("planned")) and failed and f.get("kind") == "short" and not f["steps_done"]  # planned to reach its orbit, and did not
        return r is not None and bool(built["wrong"] and (failed or marks.get("lost") or readings.leaves(r)) or weak)

    @staticmethod
    def open(tx: Tx, flight: str, project_id: str, built: dict[str, Any], f: dict[str, Any], r: dict[str, Any], *, day: float, accepted: list[str], guards: list[str]) -> str | None:
        """Opens an inquiry if something went wrong that the plan did not foresee."""
        if not Inquiries.due(built, f, r):
            return None
        wrong, failed = built["wrong"], not f["ok"]
        lost = bool((f.get("marks") or {}).get("lost"))
        id = new_id()
        tx.insert("inquiry", id=id, project_id=project_id, flight_id=flight, type=built["type"], type_name=built["type_name"], day=day, grounds=int(failed), hidden={"wrong": wrong, "stages": built["stages"], "found": built["found"]},
                  setup={"stages": built["stages_"], "returned": lost, "accepted": accepted, "guards": guards, "full": r["full"], "ok": f["ok"], "why": f["why"], "end": r["end"]}, state="open", result={"asked": {}, "spent": 0.0}, updated_at=now_iso(), created_at=now_iso())
        return id

    # -- the search ----------------------------------------------------------------------------------------------------------------
    @staticmethod
    def _need(tx: Tx, id: str) -> dict[str, Any]:
        return tx.need("inquiry", id)

    def _spend(self, tx: Tx, q: dict[str, Any], act: str, title: str) -> float:
        """Every act takes its days: the count moves on."""
        cost = ACTS[act]
        self.yard.begin(tx, kind="inquiry", title=title, things=[], steps=[{"name": title, "days": cost, "basis": "estimate"}], project_id=q["project_id"], flight=q["flight_id"])
        days.go(tx, days.now(tx) + cost)
        return cost

    def _save(self, tx: Tx, q: dict[str, Any], state: str | None = None, **more: Any) -> None:
        tx.update("inquiry", q["id"], result={**q["result"], **more}, state=state or q["state"], updated_at=now_iso())

    def tree(self, q: dict[str, Any]) -> list[dict[str, Any]]:
        out = inquiry.branches(q["setup"]["stages"], q["setup"]["returned"])
        if q["setup"].get("why") and not q["setup"]["ok"]:
            out.append({"id": "reserve/0", "cause": "reserve", "stage": 0, "part": RESERVE["part"], "name": RESERVE["name"], "in": "", "how": "The rocket was a little weaker than its drawing, as every built one is, and the plan had used up the whole of its strength."})
        return out

    def weigh(self, q: dict[str, Any], r: dict[str, Any]) -> dict[str, dict[str, Any]]:
        got = inquiry.weigh(r, q["setup"]["stages"], q["setup"]["returned"])
        if not q["setup"]["ok"]:
            calm = not readings.leaves(r)
            got["reserve/0"] = {"off": 0.0 if calm else 9.0, "word": "most" if calm else "no", "alike": [], "against": [] if calm else [{"name": x["name"], "off": 9.0} for x in readings.leaves(r)[:2]]}
            if calm:
                for k, v in got.items():
                    if k != "reserve/0" and v["word"] in ("most", "probable"):
                        got[k] = v | {"word": "credible"}
        return got

    def ask(self, tx: Tx, id: str, branch: str, r: dict[str, Any]) -> dict[str, Any]:
        """Does this branch agree with the readings?"""
        q = self._need(tx, id)
        if q["state"] != "open":
            raise CortexaError("This inquiry has its answer.")
        if branch not in {b["id"] for b in self.tree(q)}:
            raise CortexaError("That branch does not belong to this rocket.")
        asked = dict(q["result"].get("asked") or {})
        if branch in asked:
            return dict(asked[branch])
        first = 0.0 if asked else self._spend(tx, q, "first", "First report of the inquiry")
        cost = first + self._spend(tx, q, "branch", "A branch of the fault tree is examined")
        a = self.weigh(q, r)[branch]
        asked[branch] = {k: a[k] for k in ("word", "against", "off")}
        self._save(tx, q, asked=asked, spent=q["result"].get("spent", 0.0) + cost)
        return dict(asked[branch])

    def stand(self, tx: Tx, id: str, cause: str, r: dict[str, Any]) -> dict[str, Any]:
        """A part of the same kind is driven to its failure on the ground: that tells apart what the readings cannot."""
        q = self._need(tx, id)
        if q["state"] != "open":
            raise CortexaError("This inquiry has its answer.")
        w = q["hidden"]["wrong"]
        cost = self._spend(tx, q, "stand", "A part of the same kind is tested on the ground")
        same = bool(w and f"{w['cause']}/{w['stage']}" == cause) or cause == "reserve/0" and not w
        tests = dict(q["result"].get("tests") or {})
        tests[cause] = {"same": same, "text": "On the stand the part fails in the same way, and the instruments write what they wrote in flight." if same else "On the stand the part does not behave as it did in flight."}
        self._save(tx, q, tests=tests, spent=q["result"].get("spent", 0.0) + cost)
        return tests[cause]

    def name(self, tx: Tx, id: str, branch: str, r: dict[str, Any]) -> dict[str, Any]:
        """The owner names the cause."""
        q = self._need(tx, id)
        if q["state"] != "open":
            raise CortexaError("This inquiry has its answer.")
        w = q["hidden"]["wrong"]
        true = f"{w['cause']}/{w['stage']}" if w else "reserve/0"
        got = self.weigh(q, r).get(branch)
        if got is None:
            raise CortexaError("That branch does not belong to this rocket.")
        tested = (q["result"].get("tests") or {}).get(branch)
        tries = q["result"].get("tries", 0) + 1
        if branch == true and (got["word"] == "most" or tested and tested["same"]):
            self._save(tx, q, "named", how="found", cause=branch.split("/")[0], branch=branch, tries=tries, day=days.now(tx))
            return {"answer": "confirmed", "text": "Confirmed. The readings leave no other cause."}
        if got["word"] in ("probable", "most", "credible") and (branch == true or true in got["alike"] or got["word"] != "credible") and not tested:
            alike = [b["name"] + (f" ({b['in']})" if b["in"] else "") for b in self.tree(q) if b["id"] in got["alike"]]
            self._save(tx, q, tries=tries)
            return {"answer": "open", "alike": alike, "text": f"It agrees with the readings, but these instruments cannot tell it apart from: {', '.join(alike[:4]) or 'others'}. Test it on the ground, or close with this as the most probable cause."}
        self._save(tx, q, tries=tries)
        against = ", ".join(x["name"] for x in got["against"][:2])
        return {"answer": "no", "text": f"It does not agree with what was written{': ' + against if against else ''}." if got["word"] in ("no", "credible") else "The test on the ground has excluded it."}

    def settle(self, tx: Tx, id: str, branch: str, r: dict[str, Any]) -> dict[str, Any]:
        """Closes without certainty, as real boards sometimes do: the cause named is only the most probable one. If it was another, that stays in the rocket."""
        q = self._need(tx, id)
        if q["state"] != "open" or self.weigh(q, r).get(branch, {}).get("word") not in ("most", "probable"):
            raise CortexaError("Only a cause that agrees with the readings can be taken as the most probable one.")
        self._save(tx, q, "named", how="probable", cause=branch.split("/")[0], branch=branch, day=days.now(tx))
        return {"answer": "probable", "text": "Closed with the most probable cause. If it was another one, it is still in the rocket."}

    def reveal(self, tx: Tx, id: str) -> dict[str, Any]:
        """The owner gives up. The record says so."""
        q = self._need(tx, id)
        if q["state"] != "open":
            raise CortexaError("This inquiry has its answer.")
        w = q["hidden"]["wrong"]
        self._save(tx, q, "revealed", how="revealed", cause=w["cause"] if w else "reserve", branch=f"{w['cause']}/{w['stage']}" if w else "reserve/0", day=days.now(tx))
        return {"answer": "revealed"}

    def change(self, tx: Tx, id: str, what: str) -> dict[str, Any]:
        """What is made otherwise, and the test that shows it. Then the type may fly again."""
        q = self._need(tx, id)
        if q["state"] not in ("named", "revealed"):
            raise CortexaError("First the cause has to be known.")
        if len(what.strip()) < 8:
            raise CortexaError("Say in a few words what is changed.")
        cost = self._spend(tx, q, "change", "The change is made") + self._spend(tx, q, "show", "The change is shown in a test")
        self._save(tx, q, "closed", change=what.strip()[:400], shown_day=days.now(tx), spent=q["result"].get("spent", 0.0) + cost)
        return {"day": days.now(tx)}

    # -- for the pages -------------------------------------------------------------------------------------------------------------
    def brief(self, q: dict[str, Any]) -> dict[str, Any]:
        res = q["result"]
        c = CAUSES.get(str(res.get("cause")))
        known = q["state"] != "open"
        stood = known and c is not None and c.id in q["setup"]["accepted"]
        return {"id": q["id"], "flight": q["flight_id"], "type": q["type"], "type_name": q["type_name"], "day": q["day"], "state": q["state"], "grounds": bool(q["grounds"]) and q["state"] != "closed", "ok": q["setup"]["ok"], "why": q["setup"]["why"],
                "how": res.get("how"), "cause": c.name if c else RESERVE["name"] if known else None, "cause_id": res.get("cause") if known else None, "change": res.get("change"), "spent": res.get("spent", 0.0), "foreseen": stood, "shown_day": res.get("shown_day")}

    def whole(self, tx: Tx, id: str, r: dict[str, Any]) -> dict[str, Any]:
        """One inquiry with everything the owner may know."""
        q = self._need(tx, id)
        known = q["state"] != "open"
        w = q["hidden"]["wrong"]
        branch = q["result"].get("branch")
        c = CAUSES.get(w["cause"]) if known and w else None
        true = f"{w['cause']}/{w['stage']}" if w else "reserve/0"
        out = self.brief(q) | {"stages": [s["name"] for s in q["setup"]["stages"]], "full": q["setup"]["full"], "readings": r, "leaves": readings.leaves(r), "tree": self.tree(q), "asked": q["result"].get("asked") or {}, "tests": q["result"].get("tests") or {}, "tries": q["result"].get("tries", 0),
                               "named": branch, "guards": q["setup"]["guards"], "acts": ACTS}
        if q["state"] == "revealed" or q["result"].get("how") == "found" or q["state"] == "closed" and q["result"].get("how") != "probable":
            out["truth"] = {"branch": true, "name": c.name if c else RESERVE["name"], "stage": q["setup"]["stages"][w["stage"]]["name"] if w else None, "how": c.how if c else "", "advice": list(c.advice) if c else ["More reserve in the plan: less load, or a lower orbit"],
                            "signs": [CHANNELS[n][0] for n, *_ in c.signs] if c else [], "guards": [{"name": GUARDS[g].name, "share": s} for g, s in sorted(c.guards.items(), key=lambda x: -x[1])] if c else [], "built": q["hidden"]["stages"]}
        elif known:
            cc = CAUSES.get(str(q["result"].get("cause")))
            out["advice"] = list(cc.advice) if cc else ["More reserve in the plan"]
        return out


def sheet(stages: list[dict[str, Any]], returns: bool, guards: list[str]) -> list[dict[str, Any]]:
    """What could go wrong, line by line, as MIL-STD-1629A asks for it: part, way of failing, effect, guard."""
    out = []
    for c in CAUSES.values():
        where = [s["name"] for i, s in enumerate(stages) if applies(c, i, stages, returns)]
        if not where:
            continue
        open_ = 1.0
        for g in guards:
            open_ *= 1 - c.guards.get(g, 0.0)
        out.append({"id": c.id, "part": c.part, "name": c.name, "where": where, "at": [i for i in range(len(stages)) if applies(c, i, stages, returns)], "how": c.how, "guards": [{"id": g, "name": GUARDS[g].name, "share": s} for g, s in sorted(c.guards.items(), key=lambda x: -x[1])], "covered": round(1 - open_, 2)})
    return out
