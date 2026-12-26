"""Satellites of the Earth and their ground part: what each needs, what it has, and what it serves (D-112)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from cortexa.api.services import Services
from cortexa.core import geo
from cortexa.fleet import days
from cortexa.ground import coverage, needs
from cortexa.ground.service import find, orbit_of, relays_of, stations
from cortexa.industry.register import register
from cortexa.registry import events, sites
from cortexa.registry.db import Tx

router = APIRouter()


def S(r: Request) -> Services:
    return r.app.state.services


def antennas(s: Services, tx: Tx) -> list[dict[str, Any]]:
    """The antennas that the owner has built on the Earth, each a ground station of its own."""
    out = []
    places = {x["id"]: x for x in sites.held(tx)}
    for i in sites.standing(tx):
        p = places.get(i["site_id"])
        if i.get("hangar_key") == "antenna-dish" and p and p["body"] == "earth":
            lat, lon = geo.offset(6378137.0, p["latitude"], p["longitude"], i["east"], i["north"])
            out.append({"id": f"own:{i['id']}", "name": f"{i['name']}, {p['name']}", "lat": lat, "lon": lon})
    return out


def around(s: Services) -> list[dict[str, Any]]:
    """Everything of the owner's that circles the Earth."""
    return [c for c in s.fleet.listing(None) if c["body"] == "earth" and c.get("orbit")]


def whole(s: Services, tx: Tx, craft: list[dict[str, Any]]) -> dict[str, Any]:
    own, plans = antennas(s, tx), s.service.plans(tx)
    licences = s.service.licences(tx, craft, plans)
    first = [s.service.judge(tx, c, own, {}, licences, plans) for c in craft if plans.get(c["id"], {}).get("purpose") == "relay"]
    relays = relays_of(first, craft)
    rows = [s.service.judge(tx, c, own, relays, licences, plans) for c in craft]
    r = register()
    source = lambda id: {"title": r.sources[id]["title"], "url": r.sources[id]["url"]} if id in r.sources else None  # noqa: E731
    return {"day": days.now(tx), "satellites": rows, "licences": licences, "purposes": {k: {x: v.get(x) for x in ("name", "users", "live", "told", "steps", "source")} for k, v in needs.PURPOSES.items()},
            "networks": [{"id": n["id"], "name": n["name"], "note": n["note"], "source": source(n["source"]), "stations": n["stations"]} for n in r.networks] + ([{"id": "own", "name": "Your own antennas", "note": "Built by you on the Earth.", "source": None, "stations": own}] if own else []),
            "relays": [{"id": k, "name": next(c["name"] for c in craft if c["id"] == k), "lon": round(v, 1)} for k, v in relays.items()], "closed": [{"name": x["name"], "note": x["note"], "source": source(x["source"])} for x in r.relays if not x["open"]],
            "licence": {"told": needs.LICENCE_TOLD, "days": sum(x["days"] for x in needs.LICENCE), "source": needs.LICENCE_SOURCE}}


@router.get("/orbit")
def orbit(r: Request) -> dict[str, Any]:
    s = S(r)
    craft = around(s)
    with s.db.begin() as tx:
        return whole(s, tx, craft)


class Arranged(BaseModel):
    purpose: str | None = Field(None, max_length=20)
    control: list[str] | None = Field(None, max_length=60)
    data: list[str] | None = Field(None, max_length=60)
    relays: list[str] | None = Field(None, max_length=12)
    users: float | None = Field(None, ge=0, le=1e10)
    gb_day: float | None = Field(None, ge=0, le=1e6)
    rate_mbit_s: float | None = Field(None, gt=0, le=1e6)
    licence: str | None = Field(None, max_length=60)
    waits: bool | None = None
    battery_h: float | None = Field(None, gt=0, le=1000)


@router.put("/orbit/{id}")
def arrange(r: Request, id: str, b: Arranged) -> dict[str, bool]:
    s = S(r)
    find(around(s), id)
    with s.db.begin() as tx:
        s.service.arrange(tx, id, b.model_dump(exclude_none=True))
    s.bus.publish("changed", what="yard")
    return {"ok": True}


@router.post("/orbit/{id}/begin")
def begin(r: Request, id: str) -> dict[str, Any]:
    """The first contact, and all the days until it can work."""
    s = S(r)
    craft = around(s)
    c = find(craft, id)
    with s.db.begin() as tx:
        own, plans = antennas(s, tx), s.service.plans(tx)
        relays = relays_of([s.service.judge(tx, x, own, {}, s.service.licences(tx, craft, plans), plans) for x in craft if plans.get(x["id"], {}).get("purpose") == "relay"], craft)
        w = s.service.begin(tx, c, own, relays)
        events.record(tx, "service.begun", project_id=c["project_id"], subject_type="experiment", subject_id=c["flight"], name=c["name"], day=w["last"])
    s.bus.publish("changed", what="yard")
    return w


class Asked(BaseModel):
    project_id: str
    name: str = Field("", max_length=80)
    purpose: str = Field(max_length=20)
    satellites: int = Field(1, ge=1, le=100000)
    size_m: float = Field(1.0, gt=0, le=200)
    height_km: float = Field(500, ge=150, le=60000)
    steers: bool = True


@router.post("/orbit/licences")
def ask(r: Request, b: Asked) -> dict[str, str]:
    s = S(r)
    with s.db.begin() as tx:
        tx.need("project", b.project_id)
        id = s.service.apply(tx, b.project_id, name=b.name, purpose=b.purpose, satellites=b.satellites, size_m=b.size_m, height_km=b.height_km, steers=b.steers)
        events.record(tx, "licence.asked", project_id=b.project_id, subject_type="licence", subject_id=id, name=b.name or needs.PURPOSES[b.purpose]["name"], satellites=b.satellites)
    s.bus.publish("changed", what="yard")
    return {"id": id}


class Heard(BaseModel):
    height_km: float = Field(ge=150, le=60000)
    high_km: float | None = Field(None, ge=150, le=400000)
    inclination: float = Field(ge=0, le=180)
    stations: list[str] = Field(max_length=60)


@router.post("/orbit/contact")
def heard(r: Request, b: Heard) -> dict[str, Any]:
    """Contact of an orbit that is only planned."""
    s = S(r)
    with s.db.begin() as tx:
        known = stations(antennas(s, tx))
    return coverage.contact(coverage.Orbit(b.height_km * 1000, (b.high_km or b.height_km) * 1000, b.inclination), [known[i] for i in b.stations if i in known])


__all__ = ["orbit_of", "router"]
