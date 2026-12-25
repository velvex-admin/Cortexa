"""The automatic search over designs (D-91)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services
from cortexa.proving import ledger

router = APIRouter(prefix="/search")
Short = Annotated[str, StringConstraints(max_length=80)]
Number = Annotated[float, Field(allow_inf_nan=False)]


def S(r: Request) -> Services:
    return r.app.state.services


class Question(BaseModel):
    goal: Short = "mass"
    change: dict[Short, tuple[Number, Number]] = Field(max_length=40)
    choices: dict[Short, Annotated[list[Short], Field(max_length=20)]] = Field({}, max_length=10)
    figures: dict[Short, Number] = Field({}, max_length=40)
    reserve: Number = Field(0.1, ge=0, le=1)
    most: Number | None = Field(None, gt=0)
    level: int = Field(0, ge=0, le=9)


class Take(BaseModel):
    which: Literal["single", "robust"]


@router.get("/versions/{id}")
def form(r: Request, id: str) -> dict[str, Any]:
    return S(r).searches.form(id)


@router.post("/versions/{id}")
def start(r: Request, id: str, b: Question) -> dict[str, str]:
    return {"job": S(r).searches.start(id, goal=b.goal, change=b.change, choices=b.choices, figures=b.figures, reserve=b.reserve, most=b.most, level=b.level)}


@router.post("/results/{id}/take")
def take(r: Request, id: str, b: Take) -> dict[str, Any]:
    s = S(r)
    with s.db.begin() as tx:
        return ledger.full(tx, s.searches.take(tx, id, b.which))
