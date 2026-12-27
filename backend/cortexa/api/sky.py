"""Fragments, risk and rules in orbit round the Earth (D-116)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from cortexa.api.services import Services
from cortexa.core.errors import CortexaError

router = APIRouter()


def S(r: Request) -> Services:
    return r.app.state.services


@router.get("/sky")
def view(r: Request, project_id: str | None = None) -> dict[str, Any]:
    return S(r).skies.view(project_id)


class Broken(BaseModel):
    kind: str = Field("explosion", pattern="^(explosion|collision)$")
    other_kg: float = Field(1.0, gt=0, le=1e5)


@router.post("/sky/{craft}/what")
def what(r: Request, craft: str, b: Broken) -> dict[str, Any]:
    """What would happen if it broke up. Nothing is changed."""
    return S(r).skies.what(craft, b.kind, b.other_kg)


class Sure(Broken):
    sure: bool = False


@router.post("/sky/{craft}/happen")
def happen(r: Request, craft: str, b: Sure) -> dict[str, str]:
    s = S(r)
    if not b.sure:
        raise CortexaError("What happens in orbit cannot be taken back. Say that you are sure.")
    s.skies.settle()
    with s.db.begin() as tx:
        c = s.fleet.craft(tx, craft)
        e = tx.need("experiment", craft.partition(".")[0])
        id = s.skies.happen(tx, craft, e["project_id"], b.kind, "You let it burst" if b.kind == "explosion" else f"You let something of {b.other_kg:g} kg strike it", b.other_kg)
    s.bus.publish("changed", what="fleet", name=c["name"])
    s.bus.publish("changed", what="yard")
    return {"id": id}


@router.get("/sky/clouds/{id}")
def cloud(r: Request, id: str, after: float = 0.05) -> dict[str, Any]:
    """Where the fragments are so many days after the break-up."""
    if not 0 <= after <= 36525:
        raise CortexaError("Between the first hour and a hundred years.")
    return S(r).skies.places(id, after)
