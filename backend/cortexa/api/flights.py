"""Flights: what they are put together from, the plan, and the craft they leave behind (D-83)."""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from cortexa.api.programmes import may_fly
from cortexa.api.services import Services
from cortexa.astro import frozen
from cortexa.core.errors import CortexaError
from cortexa.experiments import records
from cortexa.flight import ways
from cortexa.geometry.industry_shape import dressed
from cortexa.missions import ledger
from cortexa.registry import projects
from cortexa.simulation import export as flight_export
from cortexa.simulation import stations
from cortexa.simulation.profiles import draft
from cortexa.simulation.shelf import shelf

router = APIRouter()


def S(r: Request) -> Services:
    return r.app.state.services


@router.get("/flights/shelf")
def on_the_shelf() -> dict[str, Any]:
    return shelf()


class Draft(BaseModel):
    profile: str = Field(max_length=30)
    craft: list[dict[str, Any]] = Field([], max_length=20)
    last_stage: str = Field("", max_length=80)
    site: dict[str, Any] | None = None
    station: str | None = None  # a real station
    target: str | None = None  # a craft of the owner's
    waiting: str | None = None  # a lander of the owner's, at the Moon


@router.post("/flights/draft")
def make_draft(r: Request, b: Draft) -> dict[str, Any]:
    """The usual steps of a flight of this kind, as a proposal."""
    s, target, there = S(r), None, []
    if b.station:
        c = stations.craft(b.station)
        target = {"name": c["parts"][0]["name"], **c["orbit"]}
    with s.db.begin() as tx:
        if b.target:
            c = s.fleet.craft(tx, b.target)
            target = {"name": c["name"], **c["orbit"]}
        if b.waiting:
            c = s.fleet.craft(tx, b.waiting)
            there = [{"name": c["name"], "parts": [p["name"] for p in c["craft"]["parts"]]}]
    return draft(b.profile, b.craft, last_stage=b.last_stage, site=b.site, target=target, waiting=there)


class Size(BaseModel):
    """The payload as it stands under the fairing, folded for the launch. Heights above the adapter."""
    high_m: float | None = Field(None, gt=0, le=200)
    wide_m: float | None = Field(None, gt=0, le=50)
    deep_m: float | None = Field(None, gt=0, le=50)
    top_m: float | None = Field(None, gt=0, le=50)
    count: int | None = Field(None, ge=1, le=400)
    cg_m: float | None = Field(None, gt=0, le=100)
    lateral_hz: float | None = Field(None, gt=0, le=500)
    axial_hz: float | None = Field(None, gt=0, le=500)


class Things(BaseModel):
    boosters: dict[str, list[str]] = Field({}, max_length=6)
    capsule: str | None = Field(None, max_length=60)
    guards: list[str] = Field([], max_length=20)  # tests before the launch
    accepted: list[str] = Field([], max_length=60)  # what could go wrong and was accepted
    instruments: str | None = Field(None, pattern="^(small|full)$")
    days: dict[str, float] | None = None  # for a rocket of the owner's own: days of work between two flights


class Objective(BaseModel):
    kind: str = Field(max_length=20)
    value: float | None = Field(None, ge=0, le=1e6)


class Ill(BaseModel):
    cause: str = Field(max_length=20)
    at: float = Field(0.5, ge=0, le=1)
    size: float = Field(1.0, ge=0.5, le=1.5)
    step: int | None = Field(None, ge=0, le=60)


class Plan(BaseModel):
    name: str = Field("", max_length=80)
    rocket: dict[str, Any] | None = None
    pad: dict[str, Any] | None = None
    fairing: bool | None = None
    payload_kg: float | None = Field(None, ge=0, le=1e7)
    craft: list[dict[str, Any]] = Field([], max_length=20)
    size: Size | None = None
    orbit: dict[str, Any] = {}
    waiting: list[dict[str, Any]] = Field([], max_length=6)
    resume: str | None = Field(None, max_length=60)
    steps: list[dict[str, Any]] = Field([], max_length=24)
    crew: int | None = Field(None, ge=0, le=20)
    objectives: list[Objective] | None = Field(None, max_length=10)  # what the flight is to show
    ill: Ill | None = None  # what the owner lets go wrong in the craft itself (D-118)
    wind: str | None = Field(None, pattern="^(none|usual|middling|strong|strongest)$")  # over a launch site of the Earth, in December
    things: Things | None = None  # which booster and which capsule
    trial: bool = False  # a calculation beforehand: nothing is used up and nothing stays
    assumed: list[Annotated[str, Field(max_length=600)]] | None = Field(None, max_length=20)  # figures that nobody has published, in words


class Flight(BaseModel):
    project_id: str
    plan: Plan
    et: Annotated[float, Field(ge=-3.2e9, le=3.2e9)] | None = None
    mission_id: str | None = None


@router.post("/flights/fly")
def fly(r: Request, b: Flight) -> dict[str, str]:
    if b.mission_id and "#" in b.mission_id:  # a flight for a step of a real programme: refused if its turn has not come
        with S(r).db.begin() as tx:
            may_fly(tx, b.project_id, b.mission_id)
    return {"job_id": S(r).flights.fly(project_id=b.project_id, plan=b.plan.model_dump(exclude_none=True), et=b.et, mission_id=b.mission_id)}


class Asked(BaseModel):
    rocket: dict[str, Any]
    pad: dict[str, Any] | None = None
    craft: list[dict[str, Any]] = Field([], max_length=20)
    crew: int = 0


@router.post("/flights/things")
def things(r: Request, b: Asked) -> dict[str, Any]:
    """The boosters, the pad, the landing ship and the capsules that a flight could use, and when each is free."""
    return S(r).flights.things(b.model_dump(exclude_none=True))


class Fits(BaseModel):
    rocket: dict[str, Any]
    fairing: bool | None = None
    payload_kg: float | None = Field(None, ge=0, le=1e7)
    craft: list[dict[str, Any]] = Field([], max_length=20)
    size: Size | None = None


@router.post("/flights/fit")
def fits(r: Request, b: Fits) -> dict[str, Any] | None:
    """Does the payload fit under the fairing? Asked while the form is filled in."""
    return S(r).flights.fits(b.model_dump(exclude_none=True))


class Aside(BaseModel):
    aside: bool


@router.get("/flights/aside")
def asides(r: Request) -> list[str]:
    """The flights that were set aside as mere trials."""
    with S(r).db.begin() as tx:
        return list(projects.get_setting(tx, "flights_aside", []))


@router.post("/tests/{id}/aside")
def aside(r: Request, id: str, b: Aside) -> dict[str, bool]:
    if b.aside:
        with S(r).db.begin() as tx:
            if step := ledger.relies(tx, id):
                raise CortexaError(f"This flight has proved the step “{step}”. Withdraw that step first.")
    S(r).fleet.aside(id, b.aside)
    S(r).bus.publish("changed", what="fleet")
    return {"ok": True}


# -- what is up there --------------------------------------------------------------------

@router.get("/fleet")
def fleet(r: Request, project_id: str | None = None) -> list[dict[str, Any]]:
    return [{**c, "shapes": dressed(c["parts"])} for c in S(r).fleet.listing(project_id)]


@router.get("/fleet/stations")
def fleet_stations(r: Request) -> list[dict[str, Any]]:
    """The real stations that circle the Earth."""
    out = []
    for id in stations.known():
        c = stations.craft(id)
        out.append({"id": f"real:{id}", "entry": id, "name": c["parts"][0]["name"], "body": c["world"], "orbit": c["orbit"], "path": S(r).fleet.ring(f"real:{id}", c), "shapes": dressed(c["parts"])})
    return out


class Craft(BaseModel):
    name: str | None = Field(None, max_length=60)
    retired: bool | None = None


@router.patch("/fleet/{id}")
def fleet_change(r: Request, id: str, b: Craft) -> dict[str, bool]:
    f = S(r).fleet
    if b.name is not None:
        f.rename(id, b.name)
    if b.retired is not None:
        f.retire(id, back=not b.retired)
    return {"ok": True}


@router.get("/flights/ways/{world}")
def ways_to(r: Request, world: str) -> dict[str, Any]:
    """What a shorter or a longer journey costs."""
    astro = S(r).astro
    return ways.ways(astro, world, astro.et(frozen.ARRANGEMENT))


@router.get("/tests/{id}/export/{kind}")
def test_export(r: Request, id: str, kind: str) -> Response:
    s = S(r)
    with s.db.begin() as tx:
        t = records.get(tx, id)
    if t["kind"] != "flight" or "flight.json" not in t["files"]:
        raise CortexaError("Only a calculated flight can be exported this way.")
    name_, text, media = flight_export.write(s.astro, kind, id, t["title"], json.loads(s.store.read(t["files"]["flight.json"])), t["created_at"])
    return Response(text, media_type=media, headers={"content-disposition": f'attachment; filename="{name_}"'})
