"""Rockets, landers, ships and suits with open parts (D-92, D-93)."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services
from cortexa.gaps import crafts, ledger
from cortexa.industry.register import register
from cortexa.proving import ledger as proving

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


@router.get("/craft")
def craft(r: Request, project_id: str) -> list[dict[str, Any]]:
    """The newest version of every lander and ship that the owner has completed, as parts of a flight."""
    with S(r).db.begin() as tx:
        out = []
        for c in tx.rows("completion", project_id=project_id):
            v = ledger.newest(tx, project_id, c["entry"])
            e = register().get(c["entry"])
            if v and e["kind"] in ("lander", "ship"):
                rows = crafts.flown(crafts.read(e["id"]), v["choices"]["values"], v["number"])
                out.append({"id": e["id"], "name": e["name"], "kind": e["kind"], "number": v["number"], "version_id": v["id"], "parts": [p | {"completion": v["id"], "missing": [], "notes": []} for p in rows]})
        return out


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


@router.post("/versions/{id}/invention")
def invention(r: Request, id: str) -> dict[str, Any]:
    """A completed suit becomes an invention of the proving ground, where it can be changed, tested and reviewed. Every figure says whose it is."""
    s = S(r)
    made = s.completing.as_invention(id)
    name = made["name"][:70]
    with s.db.begin() as tx:
        row = proving.create(tx, made["project_id"], "suit", f"{name}, v{made['number']}", f"Begins from {made['name']} by you, version {made['number']}. What is not published was entered by you.")
        row = proving.change(tx, row["id"], values=made["values"], source=f"{made['name']} by you, version {made['number']}")
        origins = dict(row["draft"]["origins"])
        for f, basis in made["published"].items():
            origins[f] = {"basis": basis, "source": register().get(made["entry"])["name"], "entry": made["entry"]}
        for f in made["entered"]:
            origins[f] = {"basis": "entered", "source": f"Entered by you, version {made['number']}"}
        tx.update("invention", row["id"], draft={**row["draft"], "origins": origins})
        return {"id": row["id"]}
