"""Talking with the second mind (D-131)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.talk.service import Talks

router = APIRouter(prefix="/talks")
Text = Annotated[str, StringConstraints(max_length=4000)]


def T(r: Request) -> Talks:
    return r.app.state.services.talks


class New(BaseModel):
    project_id: str
    machine_id: str | None = None


class Said(BaseModel):
    text: Text


class Take(BaseModel):
    turn: int = Field(ge=0, le=5000)
    number: int = Field(ge=0, le=9)


@router.get("/about")
def about(r: Request) -> dict[str, Any]:
    return T(r).about()


@router.post("/packs/{id}")
def fetch(r: Request, id: str) -> dict[str, Any]:
    T(r).fetch(id)
    return T(r).about()


@router.post("/packs/{id}/stop")
def stop(r: Request, id: str) -> dict[str, Any]:
    T(r).halt()
    return T(r).about()


@router.delete("/packs/{id}")
def remove(r: Request, id: str) -> dict[str, Any]:
    T(r).remove(id)
    return T(r).about()


@router.get("")
def listing(r: Request, project_id: str) -> list[dict[str, Any]]:
    return T(r).listing(project_id)


@router.post("")
def begin(r: Request, b: New) -> dict[str, Any]:
    return T(r).full(T(r).begin(b.project_id, b.machine_id))


@router.get("/{id}")
def full(r: Request, id: str) -> dict[str, Any]:
    return T(r).full(id)


@router.post("/{id}")
def say(r: Request, id: str, b: Said) -> dict[str, Any]:
    T(r).say(id, b.text)
    return T(r).full(id)


@router.post("/{id}/away")
def away(r: Request, id: str) -> dict[str, bool]:
    T(r).put_away(id)
    return {"done": True}


@router.post("/{id}/take")
def take(r: Request, id: str, b: Take) -> dict[str, Any]:
    """The owner accepts a proposed sheet: a new machine begins with it, and the talk goes on about it."""
    t = T(r).take(id, b.turn, b.number)
    lab = r.app.state.services.laboratory
    at = lab.create(t["project_id"], t["name"], "empty")
    lab.change(at, plan=t["plan"])
    T(r).about_machine(id, at)
    return {"machine": at}
