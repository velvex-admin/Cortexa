"""Rockets with open parts (D-92)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services

router = APIRouter(prefix="/completing")
Short = Annotated[str, StringConstraints(max_length=80)]
Number = Annotated[float, Field(allow_inf_nan=False)]


def S(r: Request) -> Services:
    return r.app.state.services


class Values(BaseModel):
    project_id: Short
    values: dict[Short, Number] = Field({}, max_length=60)


class Draft(Values):
    origins: dict[Short, Annotated[str, StringConstraints(max_length=200)]] = Field({}, max_length=60)


class Version(BaseModel):
    project_id: Short
    message: str = Field("", max_length=200)


@router.get("")
def overview(r: Request, project_id: str) -> dict[str, Any]:
    return S(r).completing.overview(project_id)


@router.get("/{entry}")
def form(r: Request, entry: str, project_id: str) -> dict[str, Any]:
    return S(r).completing.form(project_id, entry)


@router.put("/{entry}")
def keep(r: Request, entry: str, b: Draft) -> dict[str, Any]:
    """Keeps the draft and says at once what the published facts say to it."""
    s = S(r).completing
    s.keep(b.project_id, entry, b.values, b.origins)
    return s.form(b.project_id, entry)


@router.post("/{entry}/options/{slot}")
def options(r: Request, entry: str, slot: str, b: Values) -> dict[str, Any]:
    return S(r).completing.options(b.project_id, entry, slot, b.values)


@router.post("/{entry}/versions")
def commit(r: Request, entry: str, b: Version) -> dict[str, Any]:
    s = S(r).completing
    s.commit(b.project_id, entry, b.message)
    S(r).bus.publish("changed", what="completing")
    return s.form(b.project_id, entry)


@router.post("/versions/{id}/test")
def test(r: Request, id: str) -> dict[str, str]:
    return {"job": S(r).completing.test(id)}
