"""Operating day by day: plans, runs, and the search for the cause of a fault (D-89)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services
from cortexa.operating import diagnosis, ledger, plan, verdicts
from cortexa.proving.judges import JUDGES

router = APIRouter(prefix="/operating")
Name = Annotated[str, StringConstraints(max_length=200)]
Text = Annotated[str, StringConstraints(max_length=4000)]


def S(r: Request) -> Services:
    return r.app.state.services


class New(BaseModel):
    project_id: str
    name: Name = ""
    begin: Name = "mars-base"


class Part(BaseModel):
    id: Name = ""
    kind: Name
    source: Name = "usual"
    name: Name = ""
    count: float = 1
    values: dict[str, float | str | None] = Field({}, max_length=200)
    how: dict[str, float | str | None] = Field({}, max_length=20)


class Plan(BaseModel):
    values: dict[str, float | str | None] = Field(max_length=60)
    parts: list[Part] = Field([], max_length=40)
    supplies: list[dict[str, float | None]] = Field([], max_length=60)
    faults: list[dict[str, float | str | None]] = Field([], max_length=12)
    drill: int = 0


class Change(BaseModel):
    name: Name | None = None
    aim: Text | None = None
    plan: Plan | None = None
    state: Literal["active", "archived"] | None = None


@router.get("")
def about(r: Request) -> dict[str, Any]:
    """The form of a plan, how each kind of part is used, the plans to begin from, and the published cases."""
    return {"plan": plan.PLAN.as_dict(), "ways": {k: w.as_dict() for k, w in plan.WAYS.items()}, "kinds": {k: j.KIND.as_dict() for k, j in JUDGES.items()}, "most": plan.MOST_PARTS,
            "begin": [{"id": k, "name": o["name"], "about": o["about"]} for k, o in plan.OUTLINES.items()], "stores": [{"id": k, "name": n} for k, n in plan.STORES],
            "limits": [*verdicts.LIMITS, *diagnosis.LIMITS], "assumptions": verdicts.ASSUMPTIONS, "trust": S(r).operations.cases()}


class Drive(BaseModel):
    project_id: str
    rover: Name
    begin: dict[str, Any]
    end: dict[str, Any]
    speed: float | None = Field(None, gt=0, le=60)
    climb: float | None = Field(None, gt=0, le=45)
    cargo: float | None = Field(None, ge=0, le=20000)
    ground: Literal["firm", "loose"] | None = None


@router.get("/drives")
def rovers(r: Request, project_id: str) -> dict[str, Any]:
    """The rovers that can drive over real ground."""
    return S(r).traverses.about(project_id)


@router.post("/drives")
def drive_there(r: Request, b: Drive) -> dict[str, str]:
    return {"id": S(r).traverses.run(b.project_id, b.model_dump(exclude={"project_id"}))}


@router.get("/operations")
def operations(r: Request, project_id: str) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return ledger.listing(tx, project_id)


@router.get("/sources")
def sources(r: Request, project_id: str) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return ledger.sources(tx, project_id)


@router.post("/operations")
def begin(r: Request, b: New) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return ledger.full(tx, ledger.create(tx, b.project_id, b.name, b.begin)["id"])


@router.get("/operations/{id}")
def operation(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return ledger.full(tx, id)


@router.put("/operations/{id}")
def change(r: Request, id: str, b: Change) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        ledger.change(tx, id, name=b.name, aim=b.aim, draft=b.plan.model_dump() if b.plan else None, state=b.state)
        return ledger.full(tx, id)


@router.post("/operations/{id}/runs")
def run(r: Request, id: str) -> dict[str, str]:
    return {"job": S(r).operations.run(id)}


@router.get("/runs/{id}")
def result(r: Request, id: str) -> dict[str, Any]:
    return S(r).operations.result(id)


@router.post("/runs/{id}/cause")
def cause(r: Request, id: str) -> dict[str, str]:
    return {"job": S(r).operations.find(id)}
