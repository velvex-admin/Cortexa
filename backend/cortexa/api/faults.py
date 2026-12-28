"""Inquiries, known faults, and what lies outside every calculation (D-113)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from cortexa.api.services import Services
from cortexa.core.errors import CortexaError
from cortexa.faults import afar, catalogue
from cortexa.faults import readings as reading
from cortexa.faults import reference
from cortexa.faults import service as faults
from cortexa.faults import watch
from cortexa.faults.afar import ALL as CAUSES
from cortexa.faults.afar import TESTS as GUARDS
from cortexa.faults.catalogue import CHANNELS, OUTSIDE
from cortexa.fleet import days, flows
from cortexa.industry.register import register
from cortexa.registry import events, projects

router = APIRouter()


def S(r: Request) -> Services:
    return r.app.state.services


@lru_cache(maxsize=1)
def real() -> dict[str, dict[str, Any]]:
    """Failures of real flights with their causes."""
    return {c["id"]: c for c in json.loads((Path(faults.__file__).parent / "cases.json").read_text())["cases"]}


@router.get("/faults")
def page(r: Request) -> dict[str, Any]:
    s = S(r)
    with s.db.begin() as tx:
        aside = set(projects.get_setting(tx, "flights_aside", []))
        rows = [s.flights.inquiries.brief(q) for q in tx.rows("inquiry", order="created_at", desc=True) if q["flight_id"] not in aside]
        day = days.now(tx)
        still = [{"type": k, "name": register().entries[k]["name"], "until": s.flights.inquiries.real_until(v), "text": v["said"], "basis": v["basis"]} for k, v in register().grounded.items()]
    mine: dict[str, list[str]] = {}
    for q in reversed(rows):
        if q["cause_id"]:
            mine.setdefault(q["cause_id"], []).append(q["id"])
    cases = real()
    known = [{"id": c.id, "name": c.name, "part": c.part, "how": c.how, "advice": list(c.advice), "signs": [{"name": CHANNELS[n][0], "small": CHANNELS[n][4]} for n in dict.fromkeys(x[0] for x in c.signs)],
              "guards": [{"id": g, "name": GUARDS[g].name, "share": x} for g, x in sorted(c.guards.items(), key=lambda y: -y[1])], "real": [cases[i] for i in c.real if i in cases], "mine": mine.get(c.id, [])} for c in CAUSES.values()]
    return {"day": day, "drill": reference.DRILL, "inquiries": [q | {"first": bool(q["cause_id"]) and mine[q["cause_id"]][0] == q["id"]} for q in rows], "known": known, "outside": [{"name": n, "why": w, "real": cases.get(x) if x else None} for n, w, x in OUTSIDE],
            "cases": [c | {"cause_name": CAUSES[c["cause"]].name if c.get("cause") in CAUSES else None} for c in cases.values()], "guards": [{"id": g.id, "name": g.name, "days": g.days, "about": g.about, "basis": g.basis} for g in GUARDS.values()], "still": [x for x in still if x["until"] > day]}


def readings(s: Services, tx: Any, flight: str) -> dict[str, Any]:
    e = tx.need("experiment", flight)
    files = {f["path"]: f["blob_hash"] for f in tx.rows("experiment_file", experiment_id=e["id"])}
    if "readings.json" not in files:
        raise CortexaError("This flight has no readings.")
    return dict(json.loads(s.store.read(files["readings.json"])))


def with_readings(s: Services, id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    with s.db.begin() as tx:
        q = tx.need("inquiry", id)
        return q, readings(s, tx, q["flight_id"])


@router.get("/faults/watched/{flight}")
def watched(r: Request, flight: str) -> dict[str, Any]:
    """What was watched during a flight, against its limits and against what this type has shown before."""
    s = S(r)
    with s.db.begin() as tx:
        e = tx.need("experiment", flight)
        files = {f["path"]: f["blob_hash"] for f in tx.rows("experiment_file", experiment_id=flight)}
        v = e["lock"].get("vehicle") or {}
        same = (v.get("register"), v.get("asset_id"))
        before = [x["metrics"] for x in tx.rows("experiment", kind="flight") if x["created_at"] < e["created_at"] and x["verdict"] == "holds" and ((x["lock"].get("vehicle") or {}).get("register"), (x["lock"].get("vehicle") or {}).get("asset_id")) == same]
        ids = [i for b in (e["lock"].get("things") or {}).get("boosters") or [] for i in b["ids"] if i != "new"]
        flights = max((s.yard.one(tx, i)["flights"] or 0 for i in ids), default=0)
    f = json.loads(s.store.read(files["flight.json"])) if "flight.json" in files else {}
    return {"rows": watch.look(f, before, (flights, flows.LEADER) if flights else None), "not": list(watch.NOT), "before": len(before), "built": e["lock"].get("built")}


@router.get("/faults/readings/{flight}")
def written(r: Request, flight: str) -> dict[str, Any]:
    """What the instruments of a flight wrote, where it left the plan, and the inquiry if there is one."""
    s = S(r)
    with s.db.begin() as tx:
        rows = readings(s, tx, flight)
        q = tx.first("inquiry", flight_id=flight) if hasattr(tx, "first") else next(iter(tx.rows("inquiry", flight_id=flight)), None)
        return {"readings": rows, "leaves": reading.leaves(rows), "inquiry": s.flights.inquiries.brief(q) if q else None}


@router.get("/faults/{id}")
def one(r: Request, id: str) -> dict[str, Any]:
    s = S(r)
    _, rows = with_readings(s, id)
    with s.db.begin() as tx:
        return s.flights.inquiries.whole(tx, id, rows)


class Branch(BaseModel):
    branch: str = Field(max_length=40)


def told(s: Services) -> None:
    s.bus.publish("changed", what="yard")


@router.post("/faults/{id}/ask")
def ask(r: Request, id: str, b: Branch) -> dict[str, Any]:
    s = S(r)
    _, rows = with_readings(s, id)
    with s.db.begin() as tx:
        out = s.flights.inquiries.ask(tx, id, b.branch, rows)
    told(s)
    return out


@router.post("/faults/{id}/stand")
def stand(r: Request, id: str, b: Branch) -> dict[str, Any]:
    s = S(r)
    _, rows = with_readings(s, id)
    with s.db.begin() as tx:
        out = s.flights.inquiries.stand(tx, id, b.branch, rows)
    told(s)
    return out


@router.post("/faults/{id}/name")
def name(r: Request, id: str, b: Branch) -> dict[str, Any]:
    s = S(r)
    q, rows = with_readings(s, id)
    with s.db.begin() as tx:
        out = s.flights.inquiries.name(tx, id, b.branch, rows)
        if out["answer"] == "confirmed":
            events.record(tx, "inquiry.named", project_id=q["project_id"], subject_type="experiment", subject_id=q["flight_id"], name=q["type_name"], cause=b.branch.split("/")[0])
    told(s)
    return out


@router.post("/faults/{id}/settle")
def settle(r: Request, id: str, b: Branch) -> dict[str, Any]:
    s = S(r)
    q, rows = with_readings(s, id)
    with s.db.begin() as tx:
        out = s.flights.inquiries.settle(tx, id, b.branch, rows)
        events.record(tx, "inquiry.settled", project_id=q["project_id"], subject_type="experiment", subject_id=q["flight_id"], name=q["type_name"])
    told(s)
    return out


@router.post("/faults/{id}/reveal")
def reveal(r: Request, id: str) -> dict[str, Any]:
    s = S(r)
    with s.db.begin() as tx:
        q = tx.need("inquiry", id)
        out = s.flights.inquiries.reveal(tx, id)
        events.record(tx, "inquiry.revealed", project_id=q["project_id"], subject_type="experiment", subject_id=q["flight_id"], name=q["type_name"])
    told(s)
    return out


class Change(BaseModel):
    what: str = Field(max_length=400)


@router.post("/faults/{id}/change")
def change(r: Request, id: str, b: Change) -> dict[str, Any]:
    s = S(r)
    with s.db.begin() as tx:
        q = tx.need("inquiry", id)
        out = s.flights.inquiries.change(tx, id, b.what)
        events.record(tx, "inquiry.closed", project_id=q["project_id"], subject_type="experiment", subject_id=q["flight_id"], name=q["type_name"], change=b.what)
    told(s)
    return out


class Rocket(BaseModel):
    rocket: dict[str, Any] | None = None
    craft: list[dict[str, Any]] = Field([], max_length=24)
    steps: list[dict[str, Any]] = Field([], max_length=60)
    resume: str | None = None
    world: str = "earth"
    guards: list[str] = Field([], max_length=20)


@router.post("/faults/sheet")
def sheet(r: Request, b: Rocket) -> dict[str, Any]:
    """What could go wrong with this rocket and its craft, and what the chosen tests would show."""
    s = S(r)
    out: dict[str, Any] = {"type": "", "name": "", "flown": 0, "real_flights": None, "still": None, "lines": [], "guards": []}

    def tests(some: dict[str, Any]) -> list[dict[str, Any]]:
        return [{"id": g.id, "name": g.name, "days": g.days, "about": g.about, "basis": g.basis} for g in some.values()]

    with s.db.begin() as tx:
        if b.rocket:
            spec, lock = s.flights._rocket(tx, {k: v for k, v in b.rocket.items() if k in ("version", "register", "completion", "without")})
            spec = spec | ({"asset": lock["asset_id"]} if lock.get("asset_id") else {})
            t, name = faults.type_of(spec)
            changed = s.flights.inquiries.changed(tx, t)
            f = (spec.get("entry") or {}).get("figures") or {}
            out |= {"type": t, "name": name, "flown": s.flights.inquiries.flown(tx, t), "real_flights": (f.get("flights") or {}).get("value"), "still": s.flights.inquiries.grounded(tx, t), "guards": tests(catalogue.GUARDS),
                    "lines": [x | {"changed": x["id"] in changed, "craft": False} for x in faults.sheet(faults.stages_of(spec), bool(b.rocket.get("back")), b.guards)]}
        parts, world = [s.flights._design(tx, dict(p))[0] if p.get("version") else dict(p) for p in b.craft], b.world
        if b.resume:
            held = s.fleet.craft(tx, b.resume)["craft"]
            parts, world = held["parts"], held["world"]
        if parts and (row := afar.stage(b.steps, parts, world)):
            t, name = afar.type_of(parts)
            changed = s.flights.inquiries.changed(tx, t)
            f = (register().entries.get(t[6:]) or {}).get("figures") or {}
            still = s.flights.inquiries.grounded(tx, t)
            out["craft"] = {"type": t, "name": name, "flown": s.flights.inquiries.flown(tx, t), "real_flights": (f.get("flights") or {}).get("value"), "flying": bool(b.resume)}
            out["still"] = out["still"] or (None if b.resume else still)  # what already flies may go on
            out["lines"] += [x | {"changed": x["id"] in changed, "craft": True} for x in faults.sheet([row], False, b.guards)]
            out["guards"] += [] if b.resume else tests({k: g for k, g in afar.GUARDS.items() if any(k in c.guards for c in afar.CAUSES.values() if c.needs in row["does"])})
    return out
