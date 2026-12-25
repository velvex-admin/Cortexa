"""The real programmes, carried on by the owner step by step (D-87)."""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from cortexa.api.services import Services
from cortexa.core.errors import CortexaError
from cortexa.experiments import records
from cortexa.flight import gates
from cortexa.missions import ledger, own, proof
from cortexa.proving import ledger as proving
from cortexa.registry.db import Tx

router = APIRouter(prefix="/programmes")
Note = Annotated[str, Field(max_length=400)]


def S(r: Request) -> Services:
    return r.app.state.services


@router.get("")
def overview(r: Request, project_id: str) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return ledger.overview(tx, project_id)


@router.get("/{programme}")
def programme(r: Request, programme: str, project_id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return ledger.programme(tx, project_id, programme)


@router.get("/{programme}/{step}")
def step(r: Request, programme: str, step: str, project_id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return ledger.step(tx, project_id, programme, step)


class Leg(BaseModel):
    project_id: str
    leg: str = Field(max_length=40)
    completed: bool = False  # with rockets and craft as the owner has completed them


@router.post("/{programme}/{step}/prepare")
def prepare(r: Request, programme: str, step: str, b: Leg) -> dict[str, Any]:
    """A flight plan for one leg, ready to be calculated or changed."""
    fleet = S(r).fleet.listing(b.project_id)
    with S(r).db.begin() as tx:
        return ledger.prepare(tx, b.project_id, ledger.find(programme, step), b.leg, fleet, b.completed)


class Review(BaseModel):
    project_id: str
    flights: dict[str, str] = Field({}, max_length=12)  # leg: flight, where it shall not be the newest
    accept: bool = False


@router.post("/{programme}/{step}/assess")
def assess(r: Request, programme: str, step: str, b: Review) -> dict[str, Any]:
    """The assessment after the flight. With `accept` its result is kept, if nothing is open."""
    s = S(r)
    found = ledger.find(programme, step)
    with s.db.begin() as tx:
        result = ledger.assess(tx, b.project_id, found, b.flights, lambda id: flown(s, tx, id), gates.points, lambda id: s.fleet.counts(tx, id))
        if b.accept:
            ledger.accept(tx, b.project_id, found, result)
    if b.accept:
        s.bus.publish("changed", what="programmes")
    return result


class Word(BaseModel):
    project_id: str
    note: Note = ""


@router.post("/{programme}/{step}/take")
def take(r: Request, programme: str, step: str, b: Word) -> dict[str, bool]:
    """Work that Cortexa does not calculate, taken as done by the owner."""
    with S(r).db.begin() as tx:
        ledger.take(tx, b.project_id, ledger.find(programme, step), b.note)
    S(r).bus.publish("changed", what="programmes")
    return {"ok": True}


@router.post("/{programme}/{step}/withdraw")
def withdraw(r: Request, programme: str, step: str, b: Word) -> dict[str, bool]:
    with S(r).db.begin() as tx:
        ledger.withdraw(tx, b.project_id, ledger.find(programme, step), b.note)
    S(r).bus.publish("changed", what="programmes")
    return {"ok": True}


# -- the owner's own programmes -----------------------------------------------------------------------------------------------------------

mine = APIRouter(prefix="/own")


@mine.get("/choices")
def choices() -> dict[str, Any]:
    """What a programme of the owner's can aim at, and how success can be measured."""
    return {"goals": [{"id": k, "name": n, "world": w} for k, (n, w) in own.GOALS.items()], "measures": [{"id": k, "name": n, "unit": u, "way": w} for k, (n, u, w) in own.MEASURES.items()], "kinds": own.HARDWARE}


@mine.get("")
def own_list(r: Request, project_id: str) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return own.listing(tx, project_id)


class New(BaseModel):
    project_id: str
    name: str = Field(max_length=200)
    aim: str = Field("", max_length=4000)


@mine.post("")
def own_new(r: Request, b: New) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return own.full(tx, own.create(tx, b.project_id, b.name, b.aim)["id"], inventions(tx, b.project_id))


@mine.get("/{id}")
def own_one(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return own.full(tx, id, inventions(tx, tx.need("programme", id)["project_id"]))


class Change(BaseModel):
    name: str | None = Field(None, max_length=200)
    aim: str | None = Field(None, max_length=4000)
    choices: dict[str, Any] | None = None
    state: Literal["active", "archived"] | None = None


@mine.put("/{id}")
def own_change(r: Request, id: str, b: Change) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        row = own.change(tx, id, name=b.name, aim=b.aim, choices=b.choices, state=b.state)
        return own.full(tx, id, inventions(tx, row["project_id"]))


@mine.post("/{id}/{step}/prepare")
def own_prepare(r: Request, id: str, step: str) -> dict[str, Any]:
    """The flight without crew and the mission begin from the plan that was calculated for the critical design review."""
    with S(r).db.begin() as tx:
        row = tx.need("programme", id)
        own.may_fly(tx, id, step)
        before = own.done(tx, row).get("rehearsal")
        plan = records.get(tx, before["flights"][0])["setup"]["plan"] if before else None
    crew = 0 if step == "uncrewed" else row["choices"]["crew"]
    return {"plan": {**plan, "crew": crew, "name": f"{row['name']}: {own.NAMES[step].lower()}"[:80]} if plan else None, "mission_id": own.mission_id(id, step), "crew": crew}


class Decision(BaseModel):
    flight: str | None = None
    accept: bool = False


@mine.post("/{id}/{step}/assess")
def own_assess(r: Request, id: str, step: str, b: Decision) -> dict[str, Any]:
    """Holds a review, or judges a flight. With `accept` the answer is kept, if nothing is open."""
    s, aside = S(r), None
    with s.db.begin() as tx:
        row = tx.need("programme", id)
        own.must_be_next(tx, row, step)
        have = inventions(tx, row["project_id"])

        def points_of(what: str, flight: str) -> list[dict[str, Any]]:
            e, f, stood = flown(s, tx, flight)
            if what == "gates":
                return gates.points(e, f)
            out = own.proves(row, what, e, proof.facts(e, f, stood), float(f["took_s"]))
            spare = e["metrics"]["headline"].get("margin")
            if what == "rehearsal" and spare is not None and spare < THIN:
                out.append({"state": "action", "text": f"The rocket reaches its orbit with only {spare:,.0f} m/s to spare. Real programmes keep more.", "seen": ""})
            return out

        ids: list[str] = []
        if step in own.FLIGHTS:
            chosen = b.flight or next((x["id"] for x in own.flights(tx, row, step) if x["verdict"] == "holds" and (step == "rehearsal" or s.fleet.counts(tx, x["id"]))), None)
            if chosen is None:
                return {"answer": "not ready", "points": [{"state": "open", "text": "No flight has been calculated for this step, or none held."}]}
            ids = [chosen]
            points = points_of(step, chosen)
            result = {"answer": "not ready" if any(p["state"] == "open" for p in points) else "ready with actions" if any(p["state"] == "action" for p in points) else "ready", "points": points}
        else:
            result = own.review(tx, row, step, have, points_of)
        if b.accept and result["answer"] != "not ready":
            own.decide(tx, row, step, "flown" if ids else "reviewed", ids, result)
            aside = ids[0] if step == "rehearsal" else None
            if step == "pfar":
                mission = own.done(tx, row)["mission"]["flights"][0]
                for i in have:
                    if i["id"] in row["choices"]["inventions"] and i["version_id"] and i["body"] in (None, own.GOALS[row["choices"]["goal"]][1]):
                        v, invention, _ = proving.version(tx, i["version_id"])
                        proving.keep_use(tx, v, invention, row["name"], mission)
    if aside:  # a rehearsal leaves nothing behind
        s.fleet.aside(aside, True)
    if b.accept:
        s.bus.publish("changed", what="programmes")
    return result


@mine.post("/{id}/{step}/withdraw")
def own_withdraw(r: Request, id: str, step: str) -> dict[str, bool]:
    with S(r).db.begin() as tx:
        own.withdraw(tx, tx.need("programme", id), step)
    S(r).bus.publish("changed", what="programmes")
    return {"ok": True}


THIN = 100.0  # m/s to spare in orbit below which a remark is made


def inventions(tx: Tx, project_id: str) -> list[dict[str, Any]]:
    """The owner's inventions with the readiness of their newest version."""
    out = []
    for i in proving.listing(tx, project_id):
        if i["state"] != "active":
            continue
        v = i["versions"][0] if i["versions"] else None
        body = tx.need("invention_version", v["id"])["choices"]["values"].get("body") if v else None
        out.append({"id": i["id"], "name": i["name"], "kind": i["kind_name"], "level": v["level"] if v else 0, "version_id": v["id"] if v else None, "number": v["number"] if v else None, "body": body})
    return out


def may_fly(tx: Tx, project_id: str, mission: str) -> None:
    """A flight that is to count for a step is refused while the turn of the step has not come."""
    if mission.startswith("own/"):
        parts = mission.partition("#")[0].split("/")
        if len(parts) != 3 or tx.need("programme", parts[1])["project_id"] != project_id:
            raise CortexaError("There is no such step.")
        own.may_fly(tx, parts[1], parts[2])
    else:
        ledger.may_fly(tx, project_id, mission)


def rockets(tx: Tx, flight: str, depth: int = 0) -> list[str]:
    """The rockets that brought a craft up, through all the flights before."""
    e = tx.get("experiment", flight)
    if e is None or depth > 12:
        return []
    r = (e["lock"].get("vehicle") or {}).get("register")
    return [*([r] if r else []), *(x for u in e["setup"].get("uses", []) for x in rockets(tx, u.partition(".")[0], depth + 1))]


def flown(s: Services, tx: Tx, id: str) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """A flight with its calculated course, and the craft of earlier flights that took part in it, by the names the plan gave them."""
    e = records.get(tx, id)
    plan = e["setup"].get("plan") or {}
    f = json.loads(s.store.read(e["files"]["flight.json"])) if "flight.json" in e["files"] else {"events": [], "stretches": [], "marks": {}, "took_s": 0.0}
    stood = []
    for craft, name in [(plan.get("resume"), None), *((w.get("craft"), w.get("name")) for w in plan.get("waiting") or [])]:
        if craft:
            c = s.fleet.craft(tx, str(craft))
            stood.append({"name": name or c["name"], "parts": c["craft"]["parts"], "rockets": rockets(tx, str(craft).partition(".")[0])})
    return e, f, stood
