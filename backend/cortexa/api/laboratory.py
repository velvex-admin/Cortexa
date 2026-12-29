"""The laboratory of principles: machines from basic blocks (D-126)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.laboratory.service import Laboratory

router = APIRouter(prefix="/laboratory")
Name = Annotated[str, StringConstraints(max_length=200)]
Text = Annotated[str, StringConstraints(max_length=2000)]


def L(r: Request) -> Laboratory:
    return r.app.state.services.laboratory


class New(BaseModel):
    project_id: str
    name: Name = ""
    begin: Name = "empty"


class Store(BaseModel):
    id: Name = ""
    kind: Name
    name: Name = ""
    values: dict[str, float | str | None] = Field({}, max_length=20)
    substance: Name = ""
    carries: list[Name] = Field([], max_length=24)


class Process(BaseModel):
    id: Name = ""
    kind: Name
    name: Name = ""
    ports: dict[str, Name] = Field({}, max_length=8)
    values: dict[str, float | str | None] = Field({}, max_length=20)
    texts: dict[str, Name] = Field({}, max_length=4)
    new: bool = False


class Goal(BaseModel):
    store: Name
    at: Literal["at_least", "at_most"] = Field("at_least", alias="is")
    value: float | None = 0
    always: bool = False


class Plan(BaseModel):
    place: Name = "space"
    around: dict[str, float | None] = Field({}, max_length=20)
    hours: float = 24
    stores: list[Store] = Field([], max_length=24)
    processes: list[Process] = Field([], max_length=40)
    goals: list[Goal] = Field([], max_length=12)


class Change(BaseModel):
    name: Name | None = None
    aim: Text | None = None
    plan: Plan | None = None
    state: Literal["active", "archived"] | None = None


class Build(BaseModel):
    guess: Literal["holds", "fails"]
    remark: Text = ""


@router.get("")
def about(r: Request) -> dict[str, Any]:
    return L(r).about()


@router.get("/machines")
def listing(r: Request, project_id: str) -> list[dict[str, Any]]:
    return L(r).listing(project_id)


@router.post("/machines")
def create(r: Request, b: New) -> dict[str, Any]:
    return L(r).full(L(r).create(b.project_id, b.name, b.begin))


@router.get("/machines/{id}")
def full(r: Request, id: str) -> dict[str, Any]:
    return L(r).full(id)


@router.put("/machines/{id}")
def change(r: Request, id: str, b: Change) -> dict[str, Any]:
    L(r).change(id, name=b.name, aim=b.aim, state=b.state, plan=b.plan.model_dump(by_alias=True) if b.plan else None)
    return L(r).full(id)


@router.post("/machines/{id}/built")
def build(r: Request, id: str, b: Build) -> dict[str, Any]:
    done = L(r).build(id, b.guess, b.remark)
    r.app.state.services.bus.publish("changed", what="experiments")
    return L(r).test(done)


@router.get("/tests/{id}")
def test(r: Request, id: str) -> dict[str, Any]:
    return L(r).test(id)
