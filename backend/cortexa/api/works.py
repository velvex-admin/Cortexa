"""The rocket works: engines, rockets, trials and how far they reach (D-72 to D-74)."""

from __future__ import annotations

import json
from typing import Any, Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from cortexa.core.errors import CortexaError
from cortexa.geometry import rocket_shape
from cortexa.missions import frontier
from cortexa.rocketry import engines, rockets
from cortexa.simulation import trials

router = APIRouter()


class Engine(BaseModel):
    fuel: Literal["kerosene", "methane", "hydrogen", "storable"]
    feed: Literal["none", "simple", "strong"]
    pressure_bar: float
    throat_m: float
    nozzle: float
    name: str = Field("Engine", max_length=60)
    id: str | None = None


class Stage(BaseModel):
    engine: Engine
    count: int
    propellant_kg: float


class Boosters(BaseModel):
    kind: Literal["solid", "liquid"]
    count: int
    propellant_kg: float
    diameter: float
    engine: Engine | None = None
    engines: int = 1


class Spec(BaseModel):
    diameter: float
    nose: float
    nose_length: float = Field(ge=0.5, le=60)
    payload_kg: float
    metal: Literal["aluminium", "aluminium-lithium", "steel", "carbon"] = "aluminium"
    margin: float = 1.4
    coat: str = Field("white", max_length=20)
    stages: list[Stage]
    boosters: Boosters | None = None

    def plain(self) -> dict[str, Any]:
        d = self.model_dump()
        if d["boosters"] and d["boosters"]["kind"] == "liquid" and not d["boosters"]["engine"]:
            raise CortexaError("Choose an engine for the boosters.")
        return d


@router.get("/works")
def works(r: Request) -> dict[str, Any]:
    s = r.app.state.services
    return {
        "start": rockets.start(), "engines": s.trials.shelf(),
        "fuels": {k: {"name": v.name, "density": v.density} for k, v in engines.FUELS.items()},
        "feeds": {k: {"name": v.name, "highest": v.highest} for k, v in engines.FEEDS.items()},
        "metals": {k: v["name"] for k, v in rockets.METALS.items()}, "coats": list(rockets.COATS),
    }


class Whole(BaseModel):
    spec: Spec


@router.post("/works/figures")
def figures(r: Request, b: Whole) -> dict[str, Any]:
    s, spec = r.app.state.services, b.spec.plain()
    f = rockets.work_out(spec)
    with s.db.begin() as tx:
        known = trials.chances(tx, spec, f)
    return {**f, "chances": known, "reach": s.reach.of(f["phases"], f["thrust_to_weight"])}


@router.post("/works/engine")
def engine(r: Request, b: Engine) -> dict[str, Any]:
    s, f = r.app.state.services, engines.figures(b.model_dump())
    with s.db.begin() as tx:
        seen = trials.history(tx)
    h = seen.get(f["key"], {"good": 0, "bad": 0})
    return {**f, "good": h["good"], "bad": h["bad"], "risk": trials.engine_risk(seen, f)}


class Keep(BaseModel):
    engine: Engine
    id: str | None = None


@router.post("/works/engines")
def engine_keep(r: Request, b: Keep) -> dict[str, Any]:
    return r.app.state.services.trials.keep(b.engine.name, b.engine.model_dump(), b.id)


@router.delete("/works/engines/{id}")
def engine_drop(r: Request, id: str) -> dict[str, bool]:
    r.app.state.services.trials.drop(id)
    return {"ok": True}


def _recipe(spec: dict[str, Any]) -> dict[str, Any]:
    f = rockets.work_out(spec)
    return rocket_shape.recipe(spec, f, trials.body_key(f, spec))


@router.post("/works/shape")
def shape(r: Request, b: Whole) -> Response:
    info, files = r.app.state.services.designs.build(_recipe(b.spec.plain()), preview=True)
    return Response(files["display.glb"], media_type="model/gltf-binary", headers={"x-properties": json.dumps(info["properties"], ensure_ascii=True)})


@router.post("/works/stand")
def stand(r: Request, b: Engine) -> Response:
    e = engines.figures(b.model_dump())
    info, files = r.app.state.services.designs.build(rocket_shape.stand(e), preview=True)
    return Response(files["display.glb"], media_type="model/gltf-binary", headers={"x-properties": json.dumps(info["properties"], ensure_ascii=True)})


class Save(BaseModel):
    project_id: str
    spec: Spec
    name: str = Field("My rocket", max_length=80)
    asset_id: str | None = None
    message: str = Field("", max_length=300)


@router.post("/works/save")
def save(r: Request, b: Save) -> dict[str, Any]:
    s, spec = r.app.state.services, b.spec.plain()
    if problems := rockets.work_out(spec)["problems"]:
        raise CortexaError(problems[0])
    v = s.designs.put(project_id=b.project_id, asset_id=b.asset_id, name=b.name, kind="vehicle", recipe=_recipe(spec), message=b.message)
    s.bus.publish("changed", what="designs")
    return v


class Burn(BaseModel):
    project_id: str
    engine: Engine
    seconds: float = 180


@router.post("/works/burn")
def burn(r: Request, b: Burn) -> dict[str, Any]:
    return r.app.state.services.trials.burn(project_id=b.project_id, name=b.engine.name, spec=b.engine.model_dump(), seconds=b.seconds)


class Squeeze(BaseModel):
    project_id: str
    spec: Spec
    name: str = Field("My rocket", max_length=80)


@router.post("/works/squeeze")
def squeeze(r: Request, b: Squeeze) -> dict[str, Any]:
    return r.app.state.services.trials.squeeze(project_id=b.project_id, name=b.name, spec=b.spec.plain())


# -- what is up there, and what is still to be done --------------------------------------------------------------------

@router.get("/fleet")
def fleet(r: Request, project_id: str | None = None) -> list[dict[str, Any]]:
    return r.app.state.services.fleet.listing(project_id)


@router.get("/fleet/{id}/model")
def fleet_model(r: Request, id: str) -> Response:
    """The shape of what circles there: the thing that was carried, or a plain satellite where only a mass was."""
    s = r.app.state.services
    with s.db.begin() as tx:
        cargo = None if id == "plain" else (tx.need("experiment", id)["lock"].get("cargo") or {}).get("version_id")
    version = cargo or s.designs.hangar_version("satellite")["id"]
    with s.db.begin() as tx:
        blob = next(f["blob_hash"] for f in tx.rows("version_file", version_id=version, role="display"))
    return Response(s.store.read(blob), media_type="model/gltf-binary", headers={"cache-control": "max-age=3600"})


class Craft(BaseModel):
    name: str | None = None
    retired: bool | None = None


@router.patch("/fleet/{id}")
def fleet_change(r: Request, id: str, b: Craft) -> dict[str, bool]:
    f = r.app.state.services.fleet
    if b.name is not None:
        f.rename(id, b.name)
    if b.retired is not None:
        f.retire(id, back=not b.retired)
    return {"ok": True}


@router.get("/frontier")
def frontier_list(r: Request, project_id: str | None = None) -> list[dict[str, Any]]:
    with r.app.state.services.db.begin() as tx:
        return frontier.listing(tx, project_id)
