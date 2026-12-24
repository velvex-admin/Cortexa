"""Shapes of the real industry: a rocket, or one part of a ship, a lander or a station. The figures of a shape travel in a header."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Request, Response

from cortexa.core.errors import NotFound
from cortexa.experiments import records
from cortexa.geometry import industry_shape
from cortexa.industry.register import register
from cortexa.registry import assets

router = APIRouter()


def _entry(id: str) -> dict[str, Any]:
    r = register()
    if id not in r.entries:
        raise NotFound("That is not in the register.")
    return r.get(id)


def _glb(r: Request, recipe: dict[str, Any]) -> Response:
    info, files = r.app.state.services.designs.build({**recipe, "facts": {"mass_kg": 1.0}}, preview=True)
    keep = {k: v for k, v in info["properties"].items() if k in ("box_low_m", "box_high_m", "size_m")} | {k: v for k, v in recipe["facts"].items() if k in ("stack", "part")}
    return Response(files["display.glb"], media_type="model/gltf-binary", headers={"x-properties": json.dumps(keep, ensure_ascii=True), "cache-control": "private, max-age=3600"})


@router.get("/shapes/rocket/{id}")
def rocket(r: Request, id: str, fairing: bool = True, over: float = 0.0, wide: float = 0.0) -> Response:
    return _glb(r, industry_shape.rocket(_entry(id), fairing=fairing, over=over, wide=wide))


@router.get("/flights/{id}/shapes")
def flight(r: Request, id: str) -> dict[str, Any]:
    """Where the picture of a flight finds its shapes."""
    s = r.app.state.services
    with s.db.begin() as tx:
        e = records.get(tx, id)
    if e["kind"] != "flight" or "plan.json" not in e["files"]:
        raise NotFound("That is no flight of this version of Cortexa.")
    return industry_shape.outfit(json.loads(s.store.read(e["files"]["plan.json"])), _entry)


@router.get("/shapes/craft/{id}/{part}")
def craft(r: Request, id: str, part: int) -> Response:
    return _glb(r, industry_shape.craft(_entry(id), part))


@router.get("/shapes/design/{version_id}")
def design(r: Request, version_id: str) -> Response:
    """A saved version of the owner's, with the places where it comes apart."""
    s = r.app.state.services
    with s.db.begin() as tx:
        v = tx.need("asset_version", version_id)
        stored = assets.file_of(tx, version_id, "display")
    if v["recipe"]:
        return _glb(r, industry_shape.own(v["recipe"]))
    if not stored:
        raise NotFound("That version has no shape.")
    keep = {k: x for k, x in v["properties"].items() if k in ("box_low_m", "box_high_m", "size_m")}
    return Response(s.store.read(stored), media_type="model/gltf-binary", headers={"x-properties": json.dumps(keep, ensure_ascii=True)})


@router.get("/shapes/part")
def part(r: Request, look: str = "probe", diameter: float = 2.0, height: float = 0.0, thrust: float = 0.0, crowned: bool = False) -> Response:
    """A part the owner has entered by figures: a plain body of that width."""
    usual = {"capsule": 0.66, "cone": 0.62, "lander": 0.55, "ascent": 0.55, "probe": 1.2, "trunk": 1.0}
    return _glb(r, industry_shape.part(look, diameter, height or usual.get(look, 1.1) * diameter, thrust=thrust, crowned=crowned))
