"""Expeditions to Mars (D-128)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.expedition.service import Expeditions

router = APIRouter(prefix="/expeditions")
Name = Annotated[str, StringConstraints(max_length=200)]


def X(r: Request) -> Expeditions:
    return r.app.state.services.expeditions


class New(BaseModel):
    project_id: str
    name: Name = ""
    begin: Name = "long"


class Change(BaseModel):
    name: Name | None = None
    values: dict[str, float | str | None] | None = Field(None, max_length=80)
    state: Literal["active", "archived"] | None = None


class Send(BaseModel):
    guess: Literal["holds", "fails"]
    remark: Annotated[str, StringConstraints(max_length=2000)] = ""


@router.get("/about")
def about(r: Request) -> dict[str, Any]:
    return X(r).about()


@router.get("")
def listing(r: Request, project_id: str) -> list[dict[str, Any]]:
    return X(r).listing(project_id)


@router.post("")
def create(r: Request, b: New) -> dict[str, Any]:
    return X(r).full(X(r).create(b.project_id, b.name, b.begin))


@router.get("/{id}")
def full(r: Request, id: str) -> dict[str, Any]:
    return X(r).full(id)


@router.put("/{id}")
def change(r: Request, id: str, b: Change) -> dict[str, Any]:
    X(r).change(id, name=b.name, values=b.values, state=b.state)
    return X(r).full(id)


@router.post("/{id}/plan")
def calculate(r: Request, id: str) -> dict[str, str]:
    return {"job": X(r).calculate(id)}


@router.post("/{id}/send")
def send(r: Request, id: str, b: Send) -> dict[str, str]:
    return {"job": X(r).send(id, b.guess, b.remark)}
