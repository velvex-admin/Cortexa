"""Starship, flight by flight, and objectives for any flight (D-114)."""

from __future__ import annotations

import copy
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from cortexa.api.services import Services
from cortexa.campaign import depot, flown, objectives, reference
from cortexa.core.errors import CortexaError, NotFound
from cortexa.fleet import days
from cortexa.missions import tasks
from cortexa.registry import events

router = APIRouter()
FLORIDA = ("ksc", "ccsfs")
WAY = ({"name": "Made ready and driven to the port", "days": 1.0, "basis": "estimate"}, {"name": "On the barge, towed", "days": 4.5, "basis": "published"}, {"name": "Unloaded and driven to the hall", "days": 0.5, "basis": "published"})


def S(r: Request) -> Services:
    return r.app.state.services


@router.get("/objectives")
def kinds() -> list[dict[str, str]]:
    return [{"id": k, "name": n, "unit": u, "about": a} for k, (n, u, a) in objectives.KINDS.items()]


def _shown(s: Services, project: str | None) -> dict[str, bool]:
    """Which of the next steps the owner's flights have shown."""
    out = dict.fromkeys(("florida", "again", "long", "transfer", "depot", "landing"), False)
    with s.db.begin() as tx:
        flights, _ = s.fleet._counted(tx, project)
        for e in flights:
            if e["verdict"] != "holds" or (e["lock"].get("vehicle") or {}).get("register") != "starship-v3" and not any(str(p.get("model") or "").startswith("starship") or p["name"] in ("Depot", "Target ship", "Starship lander") for c in e["metrics"].get("left", []) for p in c["parts"]):
                continue
            if (e["lock"].get("site") or {}).get("place") in FLORIDA:
                out["florida"] = True
            for b in (e["lock"].get("things") or {}).get("boosters") or []:
                out["again"] |= any(i != "new" and (s.yard.one(tx, i)["flights"] or 0) >= 2 for i in b["ids"])
            for o in e["metrics"].get("objectives") or []:
                out["long"] |= o["kind"] == "hours" and o["result"] == "met" and float(o["text"].split(" ")[0].replace(",", "")) >= 72
            filled = [p for c in e["metrics"].get("left", []) for p in c["parts"] if p["name"] in ("Target ship", "Depot") and float(p["propellant_kg"]) > 0]
            took = any(x["do"] == "fill" for x in (e["setup"]["plan"].get("steps") or []))
            out["transfer"] |= took and bool(filled)
            out["depot"] |= took and any(p["name"] == "Depot" and float(p["propellant_kg"]) >= 1.2e6 for p in filled)
            out["landing"] |= any(p["name"] == "Starship lander" for c in e["metrics"].get("left", []) if c["world"] == "moon" for p in c["parts"]) and any(x["do"] == "up" for x in e["setup"]["plan"].get("steps") or [])
    return out


@router.get("/starship")
def starship(r: Request, project_id: str | None = None) -> dict[str, Any]:
    s = S(r)
    story = reference.story()
    with s.db.begin() as tx:
        loss, day = depot.stated(tx), days.now(tx)
    shown = _shown(s, project_id)
    tanks = [{"id": c["id"], "name": c["name"], "day": c["day"], "part": p["name"], "held_kg": p["propellant_kg"], "tank_kg": p.get("tank_kg") or p["propellant_kg"], "loss_kg_day": round(float(p.get("boils") or 0) * float(p.get("tank_kg") or 0))}
             for c in s.fleet.listing(project_id) if c["body"] == "earth" and c.get("orbit") for p in c["parts"] if p.get("boils")]
    rows = {(o["flight"], o["text"]): o["ours"] for o in reference.scored()}
    flights = [f | {"objectives": [{k: o[k] for k in ("kind", "text", "outcome", "published")} | {"ours": rows[(f["n"], o["text"])]} for o in f["objectives"]]} for f in story["flights"]]
    return {"day": day, "ours": flown.times(), "names": flown.NAMES, "flights": flights, "next": [n | {"shown": shown[n["flown"]]} for n in story["next"]], "loss": loss, "leak_kw": round(depot.leak(loss), 1), "tanks": tanks, "tanker_kg": round(reference.tanker_kg()), "tank_kg": depot.TANK, "words": objectives.WORDS}


class Loss(BaseModel):
    percent: float = Field(ge=0, le=5)


@router.post("/starship/loss")
def loss(r: Request, b: Loss) -> dict[str, float]:
    """The share that boils away each day, as the owner states it. It holds for ships that are launched from now on."""
    from cortexa.registry import projects
    with S(r).db.begin() as tx:
        projects.set_setting(tx, "boil_off", b.percent)
        events.record(tx, "boil.stated", percent=b.percent)
    return {"percent": b.percent}


@router.get("/starship/depot")
def plan(need_t: float = 1200, each_t: float = 100, every: float = 6, loss: float = 0.1) -> dict[str, Any]:
    if not (0 < need_t <= 5000 and 0 < each_t <= 1000 and 0 < every <= 400 and 0 <= loss <= 5):
        raise CortexaError("These figures are outside what can be calculated.")
    return depot.fill(need_t * 1000, each_t * 1000, every, loss, max(depot.TANK, need_t * 1000))


@router.get("/starship/flight/{n}")
def again(n: int) -> dict[str, Any]:
    """A real flight, to be flown here."""
    f = next((x for x in reference.story()["flights"] if x["n"] == n and x.get("fly")), None)
    if f is None:
        raise NotFound("Of that flight no plan can be made: the masses of its version are not in the register.")
    return flown.plan(f)


@router.get("/starship/tanker/{craft}")
def tanker(r: Request, craft: str) -> dict[str, Any]:
    """The plan of the next single tanker to a ship that waits in orbit."""
    s = S(r)
    with s.db.begin() as tx:
        c = s.fleet.craft(tx, craft)
    into = next((p["name"] for p in c["craft"]["parts"] if p.get("boils")), None)
    if into is None:
        raise CortexaError("This craft does not take cold propellant on.")
    p = copy.deepcopy(tasks.tanker(into, f"Tanker for {c['name']}").plan)
    assert p is not None
    p["waiting"] = [{"craft": craft, "name": into}]
    for x in p["steps"]:
        if x["do"] == "fill":
            x["times"] = 1
    return p | {"assumed": list(tasks.SHIP_SAID)}


@router.post("/yard/{id}/ship")
def ship(r: Request, id: str) -> dict[str, Any]:
    """A stage of Starship by barge from Texas to Florida, or back."""
    s = S(r)
    with s.db.begin() as tx:
        t = s.yard.one(tx, id)
        if t["type"] != "starship-v3" or t["kind"] not in ("booster", "ship"):
            raise CortexaError("Only stages of Starship travel by barge.")
        if not t["ready"]:
            raise CortexaError(f"{t['name']} is not ready.")
        to = "ksc" if t["place"] == "starbase" else "starbase"
        s.yard.begin(tx, kind="barge", title=f"{t['name']} travels to {'Florida' if to == 'ksc' else 'Texas'}", things=[id], steps=[dict(x) for x in WAY])
        s.yard.happen(tx, id, "moved", f"By barge to {'Kennedy Space Center' if to == 'ksc' else 'Starbase'}", place=to)
        events.record(tx, "thing.shipped", name=t["name"], to=to)
        out = {"day": days.now(tx) + sum(float(x["days"]) for x in WAY)}
    s.bus.publish("changed", what="yard")
    return out
