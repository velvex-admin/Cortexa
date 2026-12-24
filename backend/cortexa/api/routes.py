"""Every route the interface uses. Thin: each one hands over to a module below."""

from __future__ import annotations

import asyncio
import json
import math
import struct
from collections.abc import AsyncIterator
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Literal

import numpy as np
from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel, Field, StringConstraints
from anyio import CapacityLimiter, to_thread
from starlette.concurrency import run_in_threadpool

from cortexa import __version__
from cortexa.api.services import Services
from cortexa.astro import frozen
from cortexa.astro.bodies import BODIES
from cortexa.core import geo
from cortexa.core.errors import CortexaError, NoData, NotFound, Unavailable
from cortexa.data import catalogue, tiling
from cortexa.environment.provider import body_check
from cortexa.experiments import records
from cortexa.geometry import recipe as recipes
from cortexa.industry import register as industry
from cortexa.missions import plans
from cortexa.registry import assets, backup, events, projects, sites
from cortexa.simulation.stress import MATERIALS

router = APIRouter()
MAP_WORKERS = CapacityLimiter(36)  # maps wait among themselves; a slow provider never holds up the rest
LONG = "private, max-age=2592000, immutable"


def S(r: Request) -> Services:
    return r.app.state.services


# -- system --------------------------------------------------------------------------------

@router.get("/state")
def state(r: Request) -> dict[str, Any]:
    """What the interface needs first."""
    s = S(r)
    notice, s.notice = s.notice, None
    with s.db.begin() as tx:
        return {
            "version": __version__, "notice": notice, "setup": s.setup.state(), "online": s.remote.enabled,
            "projects": projects.listing(tx), "active_project": projects.get_setting(tx, "active_project"),
            "preferences": projects.get_setting(tx, "preferences", {}), "last_backup": projects.get_setting(tx, "last_backup"),
            "verification": projects.get_setting(tx, "verification", {}), "stress_pack": s.stress.installed,
        }


@router.post("/setup")
def setup_start(r: Request) -> dict[str, Any]:
    S(r).setup.start()
    return S(r).setup.state()


@router.get("/setup")
def setup_state(r: Request) -> dict[str, Any]:
    return S(r).setup.state()


# what a request may hold: nothing in this program needs more
Short = Annotated[str, StringConstraints(max_length=120)]
Words = Annotated[str, StringConstraints(max_length=4000)]
Latitude = Annotated[float, Query(ge=-90, le=90)]
Longitude = Annotated[float, Query(ge=-360, le=360)]
Moment = Annotated[float, Query(ge=-3.2e9, le=3.2e9)]  # seconds from J2000: a century to either side
Beside = Annotated[float, Field(ge=-20000, le=20000)]  # metres from the middle of a site
Turned = Annotated[float, Field(ge=-3600, le=3600)]
LARGEST_FILE = 250 * 1024**2


class Preferences(BaseModel):
    preferences: dict[str, Any]


@router.put("/preferences")
def preferences(r: Request, b: Preferences) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        now = {**projects.get_setting(tx, "preferences", {}), **b.preferences}
        projects.set_setting(tx, "preferences", now)
    return now


@router.get("/events")
async def stream(r: Request) -> StreamingResponse:
    bus = S(r).bus
    q = bus.listen()

    async def news() -> AsyncIterator[str]:
        try:
            yield ": open\n\n"
            while True:
                try:
                    yield f"data: {json.dumps(await asyncio.wait_for(q.get(), 20))}\n\n"
                except TimeoutError:
                    yield ": still here\n\n"
        finally:
            bus.leave(q)

    return StreamingResponse(news(), media_type="text/event-stream", headers={"cache-control": "no-store"})


@router.get("/storage")
def storage(r: Request) -> dict[str, Any]:
    return S(r).storage()


class CacheCap(BaseModel):
    gigabytes: float = Field(ge=0.25, le=50)


@router.put("/storage/cache")
def cache_cap(r: Request, b: CacheCap) -> dict[str, Any]:
    s, cap = S(r), int(b.gigabytes * 1024**3)
    s.cache.set_cap(cap)
    s.paths.save_config(cache_cap=cap)
    return s.storage()


@router.delete("/storage/cache")
def cache_clear(r: Request) -> dict[str, Any]:
    S(r).cache.clear()
    return S(r).storage()


@router.get("/storage/old")
def leftovers(r: Request) -> list[dict[str, Any]]:
    """What nothing uses any more. It is only listed here; the owner decides."""
    return [{"name": n, "count": len(f), "bytes": sum(_size(x) for x in f)} for n, f in S(r).leftovers().items() if f]


@router.delete("/storage/old")
def leftovers_clear(r: Request) -> dict[str, Any]:
    return {"bytes": S(r).clear_leftovers()}


@router.post("/storage/examine")
def examine(r: Request) -> dict[str, Any]:
    """Read every data file again and compare it with its fingerprint."""
    return S(r).examine_data()


def _size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size


class Online(BaseModel):
    online: bool


@router.put("/online")
def online(r: Request, b: Online) -> dict[str, Any]:
    s = S(r)
    s.remote.enabled = b.online
    s.paths.save_config(online=b.online)
    return {"online": b.online}


class DeviceReport(BaseModel):
    report: dict[str, Any]


@router.post("/diagnostics")
def device_report(r: Request, b: DeviceReport) -> dict[str, Any]:
    """The graphics report made by this window (gate G1), kept with what the server knows of the machine."""
    s = S(r)
    out = {**b.report, "server": records.machine(), "memory_mb": _memory(), "version": __version__,
           "storage": s.storage()["disk_free"]}
    (s.paths.logs / "device-report.json").write_text(json.dumps(out, indent=2))
    with s.db.begin() as tx:
        projects.set_setting(tx, "device", out)
    return out


@router.get("/diagnostics")
def diagnostics(r: Request) -> dict[str, Any]:
    s = S(r)
    with s.db.begin() as tx:
        ok, chain = events.verify_chain(tx)
        return {"device": projects.get_setting(tx, "device"), "memory_mb": _memory(), "server": records.machine(),
                "record_unbroken": ok, "record": chain, "kernels": s.astro.loaded, "names": s.names.count(),
                "verification": projects.get_setting(tx, "verification", {}), "cache": s.cache.stats(), "version": __version__}


def _memory() -> dict[str, int]:
    out = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":")
            if k in ("MemTotal", "MemAvailable"):
                out[k] = int(v.split()[0]) // 1024
    return out


@router.post("/verify")
def verify_now(r: Request) -> dict[str, Any]:
    return S(r).verify_flight()


@router.get("/sources")
def sources(r: Request) -> list[dict[str, Any]]:
    have = catalogue.installed(S(r).paths.datasets)
    return [{k: v for k, v in e.items() if k != "source"} | {"installed": have.get(e["id"])} for e in catalogue.entries().values()]


# -- copies and the portable drive ---------------------------------------------------------

@router.post("/backup")
def back_up(r: Request) -> dict[str, Any]:
    return S(r).back_up()


@router.post("/backup/drill")
def drill(r: Request) -> dict[str, Any]:
    s = S(r)
    out = backup.drill(s.db, s.paths)
    with s.db.begin() as tx:
        projects.set_setting(tx, "last_drill", out)
    return out


@router.get("/drives")
def drives(r: Request) -> dict[str, Any]:
    return S(r).drives.look()


class DrivePath(BaseModel):
    path: str
    replace: bool = False


@router.post("/drives/save")
def drive_save(r: Request, b: DrivePath) -> dict[str, Any]:
    return S(r).drives.save(b.path, b.replace)


@router.post("/drives/open")
def drive_open(r: Request, b: DrivePath) -> dict[str, Any]:
    return S(r).drives.open(b.path, b.replace)


@router.post("/drives/forget")
def drive_forget(r: Request) -> dict[str, Any]:
    return S(r).drives.forget()


# -- projects --------------------------------------------------------------------------------

class NewProject(BaseModel):
    name: Short
    description: Words = ""


class ProjectChange(BaseModel):
    name: Short | None = None
    description: Words | None = None
    status: Literal["active", "paused", "archived"] | None = None


@router.get("/projects")
def project_list(r: Request) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return projects.listing(tx)


@router.post("/projects")
def project_new(r: Request, b: NewProject) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return projects.create(tx, b.name, b.description)


@router.patch("/projects/{id}")
def project_change(r: Request, id: str, b: ProjectChange) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return projects.change(tx, id, **b.model_dump())


@router.post("/projects/{id}/open")
def project_open(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        p = tx.need("project", id)
        projects.set_setting(tx, "active_project", id)
        return {"project": p, "state": projects.load_state(tx, id)}


class SavedState(BaseModel):
    state: dict[str, Any]


@router.put("/projects/{id}/state")
def project_state(r: Request, id: str, b: SavedState) -> dict[str, bool]:
    with S(r).db.begin() as tx:
        projects.save_state(tx, id, b.state)
    return {"ok": True}


# -- the sky --------------------------------------------------------------------------------------

@router.get("/worlds")
def worlds(r: Request) -> list[dict[str, Any]]:
    s = S(r)
    out = s.astro.catalogue()
    for w in out:
        w["surface"] = s.maps.describe(w["id"])
        w["height_levels"] = s.heights.max_level(w["id"])
        w["height_sources"] = [{k: e.get(k) for k in ("id", "title", "attribution", "resolution_m", "levels", "vertical", "notes")}
                               for e in s.heights.sources(w["id"])]
        c = s.astro.constants(w["id"])
        w["spin_rate"] = c["spin_rate"]
        w["surface_gravity"] = c["gm"] / c["equatorial_radius"] ** 2
    return out


@router.get("/time")
def time(r: Request, utc: str | None = None, et: Moment | None = None) -> dict[str, Any]:
    a = S(r).astro
    try:
        value = a.et(utc) if utc else float(et or 0)
        return {"et": value, "utc": a.utc(value)}
    except CortexaError:
        raise
    except Exception as e:
        raise CortexaError("That is not a date Cortexa can read.") from e


@router.get("/ephemeris")
def ephemeris(r: Request, start: Moment, end: Moment) -> Response:
    if not (0 < end - start <= 60 * 366 * 86400):
        raise CortexaError("That span of time is too long.")
    return Response(S(r).astro.window(start, end), media_type="application/octet-stream")


@router.get("/paths/{body}")
def path(r: Request, body: str, et: Moment) -> Response:
    return Response(S(r).astro.path(body, et), media_type="application/octet-stream")


@router.get("/standing")
def standing(r: Request) -> dict[str, Any]:
    """The date that never changes, how the planets stand, and how long the clocks of the worlds are (D-79)."""
    return frozen.about(S(r).astro)


@router.get("/clock")
def clock(r: Request, body: str, lon: Annotated[float, Query(ge=-360, le=360)], hour: Annotated[float | None, Query(ge=0, le=24)] = None,
          et: Moment | None = None) -> dict[str, float]:
    """How far a world's clock must have run for this local solar hour at this longitude; or which hour it is at a moment."""
    a = S(r).astro
    body_check(a, body)
    if hour is None:
        if et is None:
            raise CortexaError("Give an hour or a moment.")
        return {"hour": frozen.local_hour(a, body, lon, et), "et": et}
    elapsed = frozen.elapsed_for(a, body, lon, hour % 24)
    return {"elapsed": elapsed, "et": frozen.moment(a, body, elapsed)}


# -- maps -------------------------------------------------------------------------------------------

@router.get("/tiles/{body}/height/{z}/{x}/{y}")
def height_tile(r: Request, body: str, z: int, x: int, y: int) -> Response:
    if body not in BODIES:
        raise NotFound("There is no such world.")
    got = S(r).heights.tile(body, z, x, y)
    if got is None:
        return Response(status_code=204, headers={"cache-control": LONG})
    return Response(got[0], media_type="application/octet-stream", headers={"x-source": got[1], "cache-control": LONG})


@router.get("/tiles/{body}/{role}/{z}/{x}/{y}")
def tile(r: Request, body: str, role: Literal["color", "night"], z: int, x: int, y: int) -> Response:
    if body not in BODIES:
        raise NotFound("There is no such world.")
    got = S(r).maps.tile(body, role, z, x, y)
    if got is None or not got[0]:
        return Response(status_code=204, headers={"cache-control": LONG})
    return Response(got[0], media_type="image/jpeg", headers={"x-source": got[1], "cache-control": LONG})


@router.get("/tiles/{body}/many")
async def many_tiles(r: Request, body: str, want: str) -> StreamingResponse:
    """Several tiles in one answer, each sent as soon as it is ready.

    A browser opens only six connections to one address, too few for a landscape. `want` is a list like
    `h.5.3.7,c.5.3.7`. Each frame: index (u16), status (u8: 0 none finer, 1 data, 2 unavailable,
    16 and more: data from a photograph taken from an aircraft, 16 + its place in the list of layers), length (u32), bytes.
    """
    if body not in BODIES:
        raise NotFound("There is no such world.")
    s = S(r)
    items = want.split(",")[:48]
    near = {e["id"]: i for i, e in enumerate(s.maps.layers(body)) if "areas" in e}

    def one(i: int, item: str) -> bytes:
        try:
            role, z, x, y = piece(item)
            got = s.piece(body, (role, z, x, y))
            status, data = (1, got[0]) if got and got[0] else (0, b"")
            if status and role == "c" and got[1] in near:
                status = 16 + near[got[1]]
        except Exception:  # one bad tile must not end the others
            status, data = 2, b""
        return struct.pack("<HBI", i, status, len(data)) + data

    async def frames() -> AsyncIterator[bytes]:
        jobs = [asyncio.create_task(to_thread.run_sync(one, i, item, limiter=MAP_WORKERS)) for i, item in enumerate(items)]
        try:
            for done in asyncio.as_completed(jobs):
                yield await done
        finally:
            for j in jobs:
                j.cancel()

    return StreamingResponse(frames(), media_type="application/octet-stream", headers={"cache-control": "no-store"})


def piece(item: str) -> tuple[str, int, int, int]:
    role, z, x, y = item.split(".")
    if role not in ("c", "n", "h"):
        raise ValueError(role)
    return role, int(z), int(x), int(y)


class Way(BaseModel):
    want: Annotated[list[Annotated[str, Field(max_length=40)]], Field(max_length=1200)]


@router.post("/tiles/{body}/ahead")
def tiles_ahead(r: Request, body: str, w: Way) -> dict[str, int]:
    """Have the maps along a flight ready before it begins."""
    if body not in BODIES:
        raise NotFound("There is no such world.")
    try:
        pieces = [piece(i) for i in w.want]
    except ValueError:
        raise CortexaError("That is not a list of map pieces.") from None
    return {"asked": S(r).ahead.want(body, pieces)}


@router.get("/clouds")
def clouds(r: Request, day: date) -> Response:
    data, about = S(r).maps.clouds(day)
    return Response(data, media_type="image/jpeg", headers={"x-cloud-date": about["date"], "x-cloud-exact": str(about["exact"]).lower(),
                                                            "x-source": about["source"]})


# -- places ----------------------------------------------------------------------------------------------

@router.get("/names")
def names(r: Request, body: str, south: float, west: float, north: float, east: float, rank: float, limit: int = 90) -> list[dict[str, Any]]:
    return S(r).names.within(body, south, west, north, east, rank, min(limit, 300))


@router.get("/names/{id}")
def name(r: Request, id: int) -> dict[str, Any]:
    p = S(r).names.get(id)
    return {**p, "source": {k: catalogue.entry(p["source"])[k] for k in ("title", "attribution", "licence", "landing")}}


@router.get("/sights")
def sights(r: Request, body: str | None = None) -> list[dict[str, Any]]:
    return S(r).names.sights(body)


@router.get("/nearest")
def nearest(r: Request, body: str, lat: Latitude, lon: Longitude) -> dict[str, Any] | None:
    S(r).astro.body(body)
    return S(r).names.nearest(body, lat, lon)


@router.get("/search")
def search(r: Request, q: Annotated[str, Query(max_length=200)]) -> list[dict[str, Any]]:
    """Worlds, the owner's own things, then named places."""
    s, text = S(r), q.strip().lower()
    if not text:
        return []
    out: list[dict[str, Any]] = [
        {"type": "world", "id": b.id, "name": b.name, "kind": "World", "body": b.id} for b in BODIES.values()
        if b.name.lower().startswith(text)]
    with s.db.begin() as tx:
        like = f"%{text.replace('%', '')}%"
        for x in tx.sql("SELECT id, name, body, latitude, longitude, project_id FROM site WHERE state='held' AND lower(name) LIKE :q LIMIT 6", q=like):
            out.append({"type": "site", "id": x["id"], "name": x["name"], "kind": "Your site", "body": x["body"], "lat": x["latitude"],
                        "lon": x["longitude"], "project_id": x["project_id"]})
        for x in tx.sql("SELECT id, name, kind, project_id FROM asset WHERE origin!='hangar' AND lower(name) LIKE :q LIMIT 5", q=like):
            out.append({"type": "design", "id": x["id"], "name": x["name"], "kind": "Your design", "project_id": x["project_id"]})
        for x in tx.sql("SELECT id, name FROM project WHERE lower(name) LIKE :q LIMIT 4", q=like):
            out.append({"type": "project", "id": x["id"], "name": x["name"], "kind": "Project"})
    for e in industry.register().search(q, 8):
        out.append({"type": "industry", "id": e["id"], "name": e["name"], "kind": industry.KINDS[e["kind"]][1], "region": e["who"] or ""})
    for p in s.names.search(q, 12):
        out.append({"type": "place", "id": p["id"], "name": p["name"], "kind": p["kind"], "body": p["body"], "lat": p["lat"], "lon": p["lon"],
                    "size_km": p["size_km"], "region": p["region"]})
    return out[:24]


# -- the industry of 31 December 2026 (D-80) ------------------------------------------------------------------------------
@router.get("/industry")
def industry_all() -> dict[str, Any]:
    reg = industry.register()
    return {"entries": reg.all(), "kinds": {k: v[0] for k, v in industry.KINDS.items()}, "regions": industry.REGIONS, "types": industry.TYPES,
            "status": {k: {"name": a, "means": b} for k, (a, b) in industry.STATUS.items()}, "basis": {k: {"name": a, "means": b} for k, (a, b) in industry.BASIS.items()}}


@router.get("/industry/search")
def industry_search(q: Annotated[str, Query(max_length=200)]) -> list[str]:
    return [e["id"] for e in industry.register().search(q, 700)]


@router.get("/industry/rules")
def industry_rules() -> dict[str, Any]:
    reg = industry.register()
    return {"rules": reg.rules, "sources": {r["source"]: reg.sources[r["source"]] for r in reg.rules if r.get("source") in reg.sources}}


@router.get("/industry/compare")
def industry_compare(ids: Annotated[str, Query(max_length=900)]) -> dict[str, Any]:
    return industry.register().compare(list(dict.fromkeys(i for i in ids.split(",") if i))[:8])


@router.get("/industry/{id}")
def industry_one(id: str) -> dict[str, Any]:
    return industry.register().full(id)


@router.get("/ground")
def ground(r: Request, body: str, lat: Latitude, lon: Longitude, span: Annotated[float, Query(gt=0)] = 90) -> dict[str, Any]:
    """Height and slope under a footprint."""
    S(r).astro.body(body)
    g = S(r).environment.ground(body, lat, lon, min(span, 5000))
    if g is None:
        return {"height": None, "slope": None}
    return {k: g[k] for k in ("height", "slope", "aspect", "rough", "spacing")} | {"source": g["source"]["title"]}


@router.get("/report")
def report(r: Request, body: str, lat: Latitude, lon: Longitude,
           et: Moment | None = None, night: bool = False, fine: bool = False) -> dict[str, Any]:
    s = S(r)
    s.astro.body(body)
    snap = s.environment.report(body, lat, lon, frozen.ground_time(s.astro, body, et, lon, night), fine=fine).as_dict()
    near = s.names.nearest(body, lat, lon)
    return {**snap, "near": near and {k: near[k] for k in ("id", "name", "kind", "distance_deg", "region")}}


# -- sites ------------------------------------------------------------------------------------------------------

class Claim(BaseModel):
    project_id: str
    name: Short
    body: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class Name(BaseModel):
    name: Short


@router.get("/holdings")
def holdings(r: Request) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return sites.holdings(tx)


@router.post("/sites")
def claim(r: Request, b: Claim) -> dict[str, Any]:
    s = S(r)
    body_check(s.astro, b.body)
    try:
        g = s.environment.ground(b.body, b.latitude, b.longitude)
    except Unavailable:
        g = None
    world = s.astro.body(b.body)
    with s.db.begin() as tx:
        site = sites.claim(tx, project_id=b.project_id, name=b.name, body=b.body, body_name=world.name, latitude=b.latitude,
                           longitude=b.longitude, elevation=g["height"] if g else 0.0,
                           frame=f"{world.frame} {'geodetic' if b.body == 'earth' else 'planetocentric'}")
    s.bus.publish("changed", what="sites")
    return site


@router.get("/sites/{id}")
def site(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return {**tx.need("site", id), "structures": sites.standing(tx, id)}


@router.patch("/sites/{id}")
def site_rename(r: Request, id: str, b: Name) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        out = sites.rename(tx, id, b.name)
    S(r).bus.publish("changed", what="sites")
    return out


@router.delete("/sites/{id}")
def site_release(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        out = sites.release(tx, id)
    S(r).bus.publish("changed", what="sites")
    return out


@router.get("/structures")
def structures(r: Request) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return sites.standing(tx)


class Install(BaseModel):
    site_id: str
    hangar_key: str | None = None
    sizes: dict[str, float] = {}
    version_id: str | None = None
    name: Short | None = None
    east: Beside
    north: Beside
    heading: Turned = 0
    lift: float = Field(0, ge=0, le=500)


@router.post("/structures")
def install(r: Request, b: Install) -> dict[str, Any]:
    s = S(r)
    if b.hangar_key:
        version_id = s.designs.hangar_version(b.hangar_key, b.sizes)["id"]
    elif b.version_id:
        version_id = b.version_id
    else:
        raise CortexaError("Choose something to build.")
    with s.db.begin() as tx:
        site_row = tx.need("site", b.site_id)
        v = tx.need("asset_version", version_id)
        a = tx.need("asset", v["asset_id"])
    facts = v["properties"].get("facts", {})
    if facts.get("space_only"):
        raise CortexaError("This is made for space and cannot stand on the ground. Use it for journeys.")
    slope = None
    try:
        lat, lon = geo.offset(s.astro.constants(site_row["body"])["equatorial_radius"], site_row["latitude"], site_row["longitude"], b.east, b.north)
        g = s.environment.ground(site_row["body"], lat, lon, max(facts.get("footprint_m") or [30]))
        slope = g["slope"] if g else None
    except (Unavailable, NoData):
        pass
    with s.db.begin() as tx:
        out = sites.install(tx, site_id=b.site_id, version_id=version_id, name=b.name or a["name"], east=b.east, north=b.north,
                            heading=b.heading, lift=b.lift, slope=slope, body_name=s.astro.body(site_row["body"]).name)
        row = next(x for x in sites.standing(tx, b.site_id) if x["id"] == out["id"])
    s.bus.publish("changed", what="structures", site_id=b.site_id)
    return {**row, "fitness": s.environment.fitness(facts, slope)}


class Move(BaseModel):
    east: Beside
    north: Beside
    heading: Turned
    lift: float = Field(0, ge=0, le=500)


@router.patch("/structures/{id}")
def move(r: Request, id: str, b: Move) -> dict[str, Any]:
    s = S(r)
    with s.db.begin() as tx:
        i = tx.need("installation", id)
        site_row = tx.need("site", i["site_id"])
        facts = tx.need("asset_version", i["version_id"])["properties"].get("facts", {})
    slope = None
    try:
        lat, lon = geo.offset(s.astro.constants(site_row["body"])["equatorial_radius"], site_row["latitude"], site_row["longitude"], b.east, b.north)
        g = s.environment.ground(site_row["body"], lat, lon, max(facts.get("footprint_m") or [30]))
        slope = g["slope"] if g else None
    except (Unavailable, NoData):
        pass
    with s.db.begin() as tx:
        out = sites.move(tx, id, east=b.east, north=b.north, heading=b.heading, slope=slope, lift=b.lift)
    s.bus.publish("changed", what="structures", site_id=i["site_id"])
    return out


@router.delete("/structures/{id}")
def remove(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        out = sites.remove(tx, id)
    S(r).bus.publish("changed", what="structures", site_id=out["site_id"])
    return out


def _renewable(tx: Any) -> list[dict[str, Any]]:
    """Ready-made structures standing in an older edition of their model."""
    here = {s["id"] for s in sites.held(tx)}
    return [i for i in tx.sql(
        """SELECT i.*, a.hangar_key, v.recipe, s.body FROM installation i JOIN asset_version v ON v.id=i.version_id
           JOIN asset a ON a.id=v.asset_id JOIN site s ON s.id=i.site_id
           WHERE i.state='standing' AND s.state='held' AND a.origin='hangar'
             AND coalesce(json_extract(v.stamp, '$.cortexa'), '')!=:now""", now=__version__) if i["site_id"] in here]


@router.get("/renewal")
def renewal(r: Request) -> dict[str, int]:
    with S(r).db.begin() as tx:
        return {"structures": len(_renewable(tx))}


@router.post("/renewal")
def renew(r: Request) -> dict[str, int]:
    """Give every ready-made structure the newest edition of its model, at the same sizes and in the same place."""
    s, done, places = S(r), 0, set()
    with s.db.begin() as tx:
        old = _renewable(tx)
    keys = {h["key"] for h in s.designs.hangar()}
    turned = {i["site_id"] for i in old if (i["hangar_key"], i["east"], i["north"], i["heading"]) == ("launch-tower", -21, 0, 90)}
    for i in old:
        if i["hangar_key"] not in keys:
            continue
        made = i["recipe"] if isinstance(i["recipe"], dict) else json.loads(i["recipe"])
        sizes = {k: p["value"] for k, p in made.get("parameters", {}).items()}
        v = s.designs.hangar_version(i["hangar_key"], sizes)
        heading = i["heading"]
        # in the first edition the tower's arms of the prepared bases pointed away from the rocket
        if i["site_id"] in turned and i["north"] == 0 and (i["hangar_key"], i["east"], heading) in (("launch-tower", -21, 90), ("launch-pad", 0, 0)):
            heading = 90 - heading
        with s.db.begin() as tx:
            if tx.need("installation", i["id"])["state"] != "standing":
                continue
            sites.remove(tx, i["id"], quiet=True)
            sites.install(tx, site_id=i["site_id"], version_id=v["id"], name=i["name"], east=i["east"], north=i["north"], heading=heading,
                          lift=i["lift"], slope=i["slope"], replaces_id=i["id"], body_name=s.astro.body(i["body"]).name)
        done += 1
        places.add(i["site_id"])
    for p in places:
        s.bus.publish("changed", what="structures", site_id=p)
    return {"structures": done}


@router.post("/structures/{id}/update")
def update_structure(r: Request, id: str) -> dict[str, Any]:
    """Swap a standing structure for the newest version of its design. The old one stays in the history."""
    s = S(r)
    with s.db.begin() as tx:
        i = tx.need("installation", id)
        v = tx.need("asset_version", i["version_id"])
        last = assets.newest_like(tx, v["id"])
        if last["id"] == v["id"]:
            raise CortexaError("This is already the newest version.")
        site_row = tx.need("site", i["site_id"])
        sites.remove(tx, id, quiet=True)
        out = sites.install(tx, site_id=i["site_id"], version_id=last["id"], name=i["name"], east=i["east"], north=i["north"],
                            heading=i["heading"], lift=i["lift"], slope=i["slope"], replaces_id=id, body_name=s.astro.body(site_row["body"]).name)
    s.bus.publish("changed", what="structures", site_id=i["site_id"])
    return out


@router.get("/structures/{id}/fitness")
def fitness(r: Request, id: str, et: Moment | None = None, night: bool = False) -> list[dict[str, Any]]:
    s = S(r)
    with s.db.begin() as tx:
        i = tx.need("installation", id)
        site_row = tx.need("site", i["site_id"])
        facts = tx.need("asset_version", i["version_id"])["properties"].get("facts", {})
    snap = s.environment.report(site_row["body"], site_row["latitude"], site_row["longitude"],
                                frozen.ground_time(s.astro, site_row["body"], et, site_row["longitude"], night))
    return s.environment.fitness(facts, i["slope"], snap)


# -- the Hangar and designs ------------------------------------------------------------------------------------------

@router.get("/hangar")
def hangar(r: Request) -> list[dict[str, Any]]:
    s = S(r)
    s.kernel.warm_up()
    out = []
    for i in s.designs.hangar():
        p = i["recipe"]["parameters"]
        out.append({"key": i["key"], "name": i["name"], "kind": i["kind"], "group": i["group"], "parameters": p,
                    "facts": recipes.facts(i["recipe"])})
    return out


class Sizes(BaseModel):
    sizes: dict[str, float] = {}


@router.post("/hangar/{key}/preview")
def hangar_preview(r: Request, key: str, b: Sizes) -> Response:
    item = S(r).designs.hangar_item(key)
    info, files = S(r).designs.build(recipes.with_values(item["recipe"], b.sizes), preview=True)
    return _shape(info, files)


def _shape(info: dict[str, Any], files: dict[str, bytes]) -> Response:
    head = json.dumps(info["properties"], ensure_ascii=True)
    return Response(files["display.glb"], media_type="model/gltf-binary", headers={"x-properties": head})


class NewDesign(BaseModel):
    project_id: str
    name: Short
    kind: Literal["structure", "vehicle", "part"] = "structure"
    start: str | None = None
    sizes: dict[str, float] = {}


@router.get("/designs")
def designs(r: Request, project_id: str | None = None) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        out = []
        for a in tx.rows("asset", order="created_at", desc=True):
            if a["origin"] == "hangar" or (project_id and a["project_id"] != project_id):
                continue
            last = assets.latest(tx, a["id"])
            out.append({**a, "latest": last and {"id": last["id"], "number": last["number"], "properties": last["properties"],
                                                 "asset_class": last["asset_class"], "display": assets.file_of(tx, last["id"], "display")},
                        "draft": tx.get("asset_draft", a["id"]) is not None})
        return out


@router.post("/designs")
def design_new(r: Request, b: NewDesign) -> dict[str, Any]:
    return S(r).designs.new(project_id=b.project_id, name=b.name, kind=b.kind, start=b.start, sizes=b.sizes)


@router.get("/designs/{id}")
def design(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return {**tx.need("asset", id), "versions": assets.versions(tx, id), "draft": tx.get("asset_draft", id),
                "used": assets.where_used(tx, id)}


@router.patch("/designs/{id}")
def design_rename(r: Request, id: str, b: Name) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        if b.name.strip():
            tx.update("asset", id, name=b.name.strip())
        return tx.need("asset", id)


class Draft(BaseModel):
    recipe: dict[str, Any]
    base_version_id: str | None = None


@router.put("/designs/{id}/draft")
def draft_save(r: Request, id: str, b: Draft) -> dict[str, bool]:
    with S(r).db.begin() as tx:
        assets.save_draft(tx, id, b.recipe, b.base_version_id)
    return {"ok": True}


@router.delete("/designs/{id}/draft")
def draft_drop(r: Request, id: str) -> dict[str, bool]:
    with S(r).db.begin() as tx:
        if not assets.versions(tx, id):
            raise CortexaError("This design has never been saved; dropping the draft would lose it.")
        tx.delete("asset_draft", id)
    return {"ok": True}


class Recipe(BaseModel):
    recipe: dict[str, Any]


@router.post("/shape")
def shape(r: Request, b: Recipe) -> Response:
    """Live preview of a recipe while it is being edited."""
    info, files = S(r).designs.build({k: v for k, v in b.recipe.items() if k != "derived_from"}, preview=True)
    return _shape(info, files)


@router.get("/shapes")
def shapes_list() -> dict[str, Any]:
    return {"shapes": {k: {s: {"label": l, "default": d} for s, (l, d) in v.items()} for k, v in recipes.SHAPES.items()},
            "looks": list(recipes.LOOKS)}


class Message(BaseModel):
    message: str = ""


@router.post("/designs/{id}/versions")
def version_save(r: Request, id: str, b: Message) -> dict[str, Any]:
    v = S(r).designs.save_version(id, b.message)
    S(r).bus.publish("changed", what="designs")
    return v


class Label(BaseModel):
    label: str


@router.get("/versions/compare")
def version_compare(r: Request, a: str, b: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return assets.compare(tx, a, b)


@router.get("/versions/{id}")
def version(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        v = tx.need("asset_version", id)
        return {**v, "name": tx.need("asset", v["asset_id"])["name"], "display": assets.file_of(tx, id, "display")}


@router.post("/hangar/{key}/version")
def hangar_version(r: Request, key: str, b: Sizes) -> dict[str, Any]:
    return S(r).designs.hangar_version(key, b.sizes)


@router.post("/versions/{id}/labels")
def version_label(r: Request, id: str, b: Label) -> dict[str, bool]:
    with S(r).db.begin() as tx:
        assets.add_label(tx, id, b.label)
    return {"ok": True}


@router.post("/versions/{id}/restore")
def version_restore(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return assets.restore_to_draft(tx, id)


@router.get("/versions/{id}/export/{kind}")
def version_export(r: Request, id: str, kind: str) -> Response:
    name_, data, media = S(r).designs.export(id, kind)
    return Response(data, media_type=media, headers={"content-disposition": f'attachment; filename="{name_}"'})


class Facts(BaseModel):
    facts: dict[str, Any]
    message: str = "Figures changed"


@router.post("/versions/{id}/facts")
def version_facts(r: Request, id: str, b: Facts) -> dict[str, Any]:
    return S(r).designs.set_facts(id, b.facts, b.message)


@router.post("/imports")
async def bring_in(r: Request, filename: str, project_id: str, unit: str | None = None, source: str = "",
                   mass_kg: float | None = None) -> dict[str, Any]:
    """The file itself is the body of the request."""
    held, size = [], 0
    async for piece in r.stream():
        size += len(piece)
        if size > LARGEST_FILE:
            raise CortexaError("That file is larger than 250 MB.")
        held.append(piece)
    content = b"".join(held)
    out = await run_in_threadpool(S(r).designs.bring_in, project_id=project_id, filename=filename, content=content,
                                  unit=unit, source=source, mass_kg=mass_kg)
    S(r).bus.publish("changed", what="designs")
    return out


@router.get("/skins")
def skins(r: Request) -> dict[str, Any]:
    return S(r).skins.listing()


@router.get("/skins/{name}/{which}/{size}")
def skin(r: Request, name: str, which: str, size: int) -> Response:
    return FileResponse(S(r).skins.picture(name, which, size), media_type="image/jpeg", headers={"cache-control": LONG})


@router.get("/files/{hash}")
def stored(r: Request, hash: str) -> Response:
    s = S(r)
    with s.db.begin() as tx:
        b = tx.need("blob", hash)
    return Response(s.store.read(hash), media_type=b["media_type"], headers={"cache-control": LONG})


# -- flights and tests --------------------------------------------------------------------------------------------------

class Launch(BaseModel):
    site_id: str
    hangar_key: str | None = None
    sizes: dict[str, float] = {}
    version_id: str | None = None
    et: Annotated[float, Field(ge=-3.2e9, le=3.2e9)]
    payload_kg: float | None = Field(None, ge=0, le=1e7)
    altitude_m: float | None = Field(None, gt=0, le=5e6)
    inclination_deg: float | None = Field(None, ge=0, le=180)
    mission_id: str | None = None
    fault: dict[str, float] | None = None  # a failure to test: {"stage": 0, "share": 0.5}
    cargo_version_id: str | None = None
    cargo_hangar_key: str | None = None


def _vehicle(s: Services, key: str | None, sizes: dict[str, float], version_id: str | None) -> str | None:
    return s.designs.hangar_version(key, sizes)["id"] if key else version_id


@router.post("/flights/launch")
def launch(r: Request, b: Launch) -> dict[str, str]:
    s = S(r)
    version = _vehicle(s, b.hangar_key, b.sizes, b.version_id)
    if not version:
        raise CortexaError("Choose a rocket.")
    cargo = _vehicle(s, b.cargo_hangar_key, {}, b.cargo_version_id)
    return {"job_id": s.flights.launch(site_id=b.site_id, version_id=version, et=b.et, payload_kg=b.payload_kg, altitude_m=b.altitude_m,
                                       inclination_deg=b.inclination_deg, mission_id=b.mission_id, fault=b.fault, cargo_version_id=cargo)}


class Journey(BaseModel):
    project_id: str
    origin: str
    target: str
    hangar_key: str | None = None
    sizes: dict[str, float] = {}
    version_id: str | None = None
    payload_kg: float | None = Field(None, ge=0, le=1e7)
    mission_id: str | None = None


@router.post("/flights/journey")
def journey(r: Request, b: Journey) -> dict[str, str]:
    s = S(r)
    return {"job_id": s.flights.journey(project_id=b.project_id, origin=b.origin, target=b.target,
                                        version_id=_vehicle(s, b.hangar_key, b.sizes, b.version_id), payload_kg=b.payload_kg,
                                        mission_id=b.mission_id)}


class Again(BaseModel):
    newest: bool = False
    overrides: dict[str, Any] = {}


@router.post("/tests/{id}/again")
def again(r: Request, id: str, b: Again) -> dict[str, str]:
    return {"job_id": S(r).flights.repeat(id, newest=b.newest, overrides=b.overrides)}


class Tank(BaseModel):
    project_id: str
    radius_m: float
    length_m: float
    wall_m: float
    pressure_pa: float
    material: str
    safety_factor: float = Field(1.5, ge=1, le=10)
    title: str = "Pressurised tank"
    parent_id: str | None = None


@router.get("/stress")
def stress_info(r: Request) -> dict[str, Any]:
    return {"installed": S(r).stress.installed, "materials": MATERIALS}


@router.post("/stress/tank")
def stress_tank(r: Request, b: Tank) -> dict[str, str]:
    return {"job_id": S(r).stress.test_tank(project_id=b.project_id, radius=b.radius_m, length=b.length_m, wall=b.wall_m,
                                            pressure=b.pressure_pa, material=b.material, safety=b.safety_factor, title=b.title,
                                            parent_id=b.parent_id)}


@router.post("/stress/verify")
def stress_verify(r: Request, b: SavedState) -> dict[str, str]:
    return {"job_id": S(r).stress.verify(b.state["project_id"])}


@router.get("/tests")
def tests(r: Request, project_id: str | None = None, kind: str | None = None, site_id: str | None = None) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return records.listing(tx, project_id=project_id, kind=kind, site_id=site_id)


@router.get("/tests/compare")
def tests_compare(r: Request, ids: Annotated[list[str], Query()]) -> dict[str, Any]:
    if not 2 <= len(ids) <= 6:
        raise CortexaError("Choose between two and six attempts to compare.")
    with S(r).db.begin() as tx:
        return records.compare(tx, ids)


@router.get("/tests/{id}")
def test(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return records.get(tx, id)


@router.get("/jobs")
def jobs(r: Request) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return tx.sql("SELECT * FROM job ORDER BY created_at DESC LIMIT 30")


@router.get("/jobs/{id}")
def job(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return tx.need("job", id)


@router.delete("/jobs/{id}")
def job_cancel(r: Request, id: str) -> dict[str, bool]:
    S(r).jobs.cancel(id)
    return {"ok": True}


# -- missions ------------------------------------------------------------------------------------------------------------------

class NewMission(BaseModel):
    project_id: str
    name: Short
    goal: Words = ""


class Plan(BaseModel):
    name: Short
    goal: Words = ""
    nodes: list[dict[str, Any]]
    links: list[dict[str, Any]]


@router.get("/missions")
def missions(r: Request, project_id: str | None = None) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        rows = tx.rows("mission", order="updated_at", desc=True, **({"project_id": project_id} if project_id else {}))
        out = []
        for m in rows:
            links = plans.evaluate(tx, m["id"])["links"]
            out.append({**m, "counts": {k: sum(x["status"] == k for x in links) for k in plans.STATUSES}})
        return out


@router.post("/missions")
def mission_new(r: Request, b: NewMission) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return plans.create(tx, b.project_id, b.name, b.goal)


@router.get("/missions/{id}")
def mission(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return plans.evaluate(tx, id)


@router.put("/missions/{id}")
def mission_save(r: Request, id: str, b: Plan) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        plans.save(tx, id, name=b.name, goal=b.goal, nodes=b.nodes, links=b.links)
        return plans.evaluate(tx, id)


# -- the Chronicle ------------------------------------------------------------------------------------------------------------------

@router.get("/chronicle")
def chronicle(r: Request, project_id: str | None = None) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return events.chronicle(tx, project_id)


class Note(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    project_id: str | None = None


@router.post("/notes")
def note(r: Request, b: Note) -> dict[str, Any]:
    from cortexa.core.ids import new_id, now_iso

    with S(r).db.begin() as tx:
        n = tx.insert("note", id=new_id(), project_id=b.project_id, text=b.text.strip(), created_at=now_iso())
        events.record(tx, "note.written", project_id=b.project_id, subject_type="note", subject_id=n["id"], text=n["text"])
    return n


@router.get("/issues")
def issues(r: Request, project_id: str) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return tx.rows("issue", order="created_at", desc=True, project_id=project_id)


_ = tiling
