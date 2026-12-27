"""Days, single things and work (D-107)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from cortexa.api.services import Services
from cortexa.fleet import days
from cortexa.fleet.yard import KINDS, STATES
from cortexa.industry.register import register

router = APIRouter()


def S(r: Request) -> Services:
    return r.app.state.services


def named(t: dict[str, Any]) -> dict[str, Any]:
    """With the names that belong to its type and place, and its source."""
    r = register()
    type_ = r.entries.get(t["type"])
    place = r.entries.get(t.get("place") or "")
    s = r.sources.get(t.get("source") or "")
    return t | {"type_name": t.get("type_name") or (type_["name"] if type_ else t["type"]), "place_name": place["name"] if place else None, "source": {"title": s["title"], "url": s["url"]} if s else None}


@router.get("/yard")
def yard(r: Request) -> dict[str, Any]:
    y = S(r).yard
    with S(r).db.begin() as tx:
        day = days.now(tx)
        things = [named(t) for t in y.every(tx).values()]
        works = [{k: w[k] for k in ("id", "kind", "title", "first", "last", "things", "flight_id")} | {"steps": w["payload"].get("steps", [])} for w in y.works(tx) if w["last"] > day - 60]
        return {"day": day, "things": things, "work": works, "ahead": y.ahead(tx)[:12], "kinds": {k: v[0] for k, v in KINDS.items()}, "states": STATES}


@router.get("/yard/{id}")
def thing(r: Request, id: str) -> dict[str, Any]:
    y = S(r).yard
    with S(r).db.begin() as tx:
        return named(y.one(tx, id)) | {"history": y.history(tx, id)}


class Go(BaseModel):
    to: float | None = Field(None, ge=0, le=36525)


@router.post("/yard/day")
def go(r: Request, b: Go) -> dict[str, Any]:
    """On to that day, or to the next event."""
    with S(r).db.begin() as tx:
        out = S(r).yard.go(tx, b.to)
    if struck := S(r).skies.settle():  # what the days have done in orbit
        out["orbit"] = struck
        S(r).bus.publish("changed", what="fleet")
    S(r).bus.publish("changed", what="yard")
    return out
