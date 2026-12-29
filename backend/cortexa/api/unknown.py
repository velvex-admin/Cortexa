"""What nobody knows yet, how it is measured, and what an invention meets (D-124)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services
from cortexa.using.service import Using

router = APIRouter(prefix="/unknown")
Name = Annotated[str, StringConstraints(max_length=200, strip_whitespace=True)]
World = Literal["moon", "mars"]


def U(r: Request) -> Using:
    s: Services = r.app.state.services
    return s.using


def tell(r: Request) -> None:
    r.app.state.services.bus.publish("changed", what="yard")


class Survey(BaseModel):
    project_id: str
    world: World
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=360)
    place: Name = "a place without a name"
    tools: list[Name] = Field(min_length=1, max_length=10)


class Build(BaseModel):
    version_id: str


class Stand(BaseModel):
    group: Name


class Where(BaseModel):
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=360)
    place: Name = ""


class Use(Where):
    guess: Literal["holds", "fails"]
    remark: Annotated[str, StringConstraints(max_length=1000)] = ""


@router.get("")
def page(r: Request, project_id: str) -> dict[str, Any]:
    return U(r).page(project_id)


@router.get("/place")
def place(r: Request, project_id: str, world: World, lat: float, lon: float) -> list[dict[str, Any]]:
    return U(r).place(project_id, world, lat, lon)


@router.post("/surveys")
def survey(r: Request, b: Survey) -> dict[str, Any]:
    out = U(r).survey(b.project_id, b.world, b.lat, b.lon, b.place, list(b.tools))
    tell(r)
    return out


@router.post("/built")
def build(r: Request, b: Build) -> dict[str, str]:
    out = U(r).build(b.version_id)
    tell(r)
    return {"id": out}


@router.post("/built/{id}/stand")
def stand(r: Request, id: str, b: Stand) -> dict[str, Any]:
    out = U(r).stand(id, b.group)
    tell(r)
    return out


@router.post("/built/{id}/foresee")
def foresee(r: Request, id: str, b: Where) -> dict[str, Any]:
    return U(r).foresee(id, b.lat, b.lon)


@router.post("/built/{id}/use")
def use(r: Request, id: str, b: Use) -> dict[str, Any]:
    out = U(r).use(id, b.guess, b.remark, b.lat, b.lon, b.place)
    tell(r)
    return out
