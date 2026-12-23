"""Two starting projects, so that the first evening begins with something standing (build plan, section 6).

They use the same doors as the owner's own work. Everything about them can be changed, moved or archived.
"""

from __future__ import annotations

import asyncio
import copy
import threading
import time
from typing import TYPE_CHECKING, Any

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id
from cortexa.geometry import recipe
from cortexa.missions import plans
from cortexa.registry import projects, sites

if TYPE_CHECKING:
    from cortexa.api.services import Services

# key, east, north, heading, sizes
CAPE: list[tuple[str, float, float, float, dict[str, float]]] = [
    ("launch-pad", 0, 0, 90, {}), ("launch-tower", -21, 0, 0, {}), ("two-stage-rocket", 0, 0, 0, {}),
    ("tank-farm", -120, 60, 0, {}), ("hangar-building", 0, -240, 0, {}), ("control-centre", 190, -200, 0, {}),
]
ICE = [("launch-pad", 0, 0, 90, {}), ("launch-tower", -21, 0, 0, {}), ("two-stage-rocket", 0, 0, 0, {}),
       ("habitat", 130, -90, 20, {}), ("habitat", 130, -72, 20, {}), ("solar-field", 120, 60, 0, {})]
MOON = [("landing-pad", 0, 0, 0, {}), ("cargo-lander", 0, 0, 0, {}), ("habitat", 85, 40, 60, {}), ("dome", 125, 85, 0, {"diameter": 20}),
        ("solar-field", -95, 70, 0, {"rows": 4}), ("antenna-dish", 60, 130, 0, {"diameter": 12}), ("rover", 30, 34, 40, {})]


def plant(s: Services) -> None:
    """Make the starting projects once, the first time the positions and maps are there."""
    with s.db.begin() as tx:
        if projects.get_setting(tx, "seeded") or projects.listing(tx):
            return
        projects.set_setting(tx, "seeded", True)
        a = projects.create(tx, "Two launch bases", "The same rocket from Florida and from the Antarctic ice.", seeded=True)
        b = projects.create(tx, "Moon foothold", "A first base near the south pole of the Moon.", seeded=True)
        projects.set_setting(tx, "active_project", a["id"])
    cape = _site(s, a["id"], "Cape Canaveral", "earth", 28.6083, -80.6041)
    ice = _site(s, a["id"], "Antarctic ice", "earth", -75.1, 123.35)
    south = _site(s, b["id"], "South Pole Ridge", "moon", -89.45, -137.3)
    for site, items in ((cape, CAPE), (ice, ICE), (south, MOON)):
        for key, east, north, heading, sizes in items:
            v = s.designs.hangar_version(key, sizes)
            with s.db.begin() as tx:
                name = tx.need("asset", v["asset_id"])["name"]
                sites.install(tx, site_id=site["id"], version_id=v["id"], name=name, east=east, north=north, heading=heading, slope=None,
                              body_name=s.astro.body(site["body"]).name, seeded=True)
            s.bus.publish("changed", what="structures", site_id=site["id"])
    _lookout(s, b["id"], south)
    rocket, tug, home = (s.designs.hangar_version(k) for k in ("two-stage-rocket", "space-tug", "habitat"))
    et = s.astro.et("2026-12-25T15:00:00")
    for site in (cape, ice):
        s.flights.launch(site_id=site["id"], version_id=rocket["id"], et=et)
    s.flights.journey(project_id=b["id"], origin="earth", target="moon", earliest_et=et, version_id=tug["id"])
    _mission(s, b["id"], cape, south, rocket, tug, home)
    s.bus.publish("changed", what="everything")


def _site(s: Services, project: str, name: str, body: str, lat: float, lon: float) -> dict[str, Any]:
    try:
        g = s.environment.ground(body, lat, lon)
    except CortexaError:
        g = None
    w = s.astro.body(body)
    with s.db.begin() as tx:
        return sites.claim(tx, project_id=project, name=name, body=body, body_name=w.name, latitude=lat, longitude=lon,
                           elevation=g["height"] if g else 0.0, frame=f"{w.frame} {'geodetic' if body == 'earth' else 'planetocentric'}", seeded=True)


def _lookout(s: Services, project: str, site: dict[str, Any]) -> None:
    """A small design of the owner's kind, saved twice so that its history shows a change."""
    a = s.designs.new(project_id=project, name="Ridge lookout", kind="structure")
    part = {"op": "add", "turn": [0, 0, 0], "repeat": None}
    first = {**recipe.blank(), "parameters": {"height": {"label": "Mast height", "value": 9, "unit": "m", "min": 4, "max": 30, "step": 1}}, "features": [
        {**part, "id": "base", "type": "cylinder", "size": {"radius": 3, "height": 0.6}, "at": [0, 0, 0], "look": "grey"},
        {**part, "id": "mast", "type": "cylinder", "size": {"radius": 0.45, "height": "height"}, "at": [0, 0, 0.6], "look": "steel"},
        {**part, "id": "cabin", "type": "sphere", "size": {"radius": 2.2}, "at": [0, 0, "height+0.3"], "look": "white"},
    ]}
    _draft(s, a["id"], first, "First shape")
    second = copy.deepcopy(first)
    second["parameters"]["height"]["value"] = 13
    second["features"] += [
        {**part, "id": "windows", "type": "torus", "size": {"radius": 2.1, "thickness": 0.3}, "at": [0, 0, "height+2.2"], "look": "light"},
        {**part, "id": "legs", "type": "box", "size": {"length": 0.25, "width": 0.25, "height": 3.4}, "at": [1.7, 0, 0.3], "turn": [0, -26, 0],
         "look": "steel", "repeat": {"kind": "ring", "count": 4, "angle": 360}},
    ]
    v = _draft(s, a["id"], second, "Taller, with legs and a ring of windows")
    with s.db.begin() as tx:
        sites.install(tx, site_id=site["id"], version_id=v["id"], name="Ridge lookout", east=-40, north=-60, heading=0, slope=None, body_name="Moon", seeded=True)


def _draft(s: Services, asset: str, r: dict[str, Any], message: str) -> dict[str, Any]:
    from cortexa.registry import assets

    with s.db.begin() as tx:
        last = assets.latest(tx, asset)
        assets.save_draft(tx, asset, r, last["id"] if last else None)
    return s.designs.save_version(asset, message)


def _mission(s: Services, project: str, cape: Any, south: Any, rocket: Any, tug: Any, home: Any) -> None:
    ids = {k: new_id() for k in ("rocket", "cape", "tug", "south", "home")}
    nodes = [
        {"id": ids["cape"], "kind": "site", "name": cape["name"], "site_id": cape["id"], "x": 330, "y": 0},
        {"id": ids["rocket"], "kind": "vehicle", "name": "Two-stage rocket", "version_id": rocket["id"], "x": 0, "y": 0},
        {"id": ids["home"], "kind": "cargo", "name": "Habitat", "version_id": home["id"], "x": 330, "y": 130},
        {"id": ids["tug"], "kind": "vehicle", "name": "Space tug", "version_id": tug["id"], "x": 0, "y": 190},
        {"id": ids["south"], "kind": "site", "name": south["name"], "site_id": south["id"], "x": 330, "y": 250},
    ]
    links = [
        {"id": new_id(), "source_id": ids["rocket"], "target_id": ids["cape"], "kind": "launches_from"},
        {"id": new_id(), "source_id": ids["tug"], "target_id": ids["home"], "kind": "transports", "assumed": False},
        {"id": new_id(), "source_id": ids["tug"], "target_id": ids["south"], "kind": "delivers_to"},
    ]
    with s.db.begin() as tx:
        m = plans.create(tx, project, "First crew home on the Moon", "Bring one habitat to the ridge. It is too heavy for the tug: something has to change.", seeded=True)
        plans.save(tx, m["id"], name=m["name"], goal=m["goal"], nodes=nodes, links=links)


def plant_later(s: Services) -> None:
    """In the background: wait for the first download, then plant."""
    def wait() -> None:
        with s.db.begin() as tx:
            if projects.get_setting(tx, "seeded"):
                return
        while not s.setup.state()["ready"]:
            if s.stopping:
                return
            time.sleep(1)
        try:
            plant(s)
        except (CortexaError, RuntimeError, asyncio.CancelledError) as e:
            (s.paths.logs / "seeds.log").write_text(repr(e))

    threading.Thread(target=wait, daemon=True).start()
