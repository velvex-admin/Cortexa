"""Flights as the owner asks for them: from the shelf to the record, and what they leave in orbit (D-83)."""

from __future__ import annotations

import json
import time

import numpy as np
import pytest
from conftest import DATA, needs_data

from cortexa.fleet.launch import Busy
from cortexa.astro import frozen
from cortexa.core.errors import CortexaError
from cortexa.experiments import records
from cortexa.flight import plan as flight_plan
from cortexa.registry import projects
from cortexa.simulation import stations
from cortexa.simulation.profiles import PROFILES, STEPS, draft
from cortexa.simulation.shelf import shelf

pytestmark = needs_data


def parts(*ids: str) -> list[dict]:
    rows = {c["id"]: c for c in shelf()["craft"]}
    return [dict(p) for i in ids for p in rows[i]["parts"]]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """A running server: flights are worked out in processes of their own."""
    from cortexa.api.app import create_app
    from fastapi.testclient import TestClient

    r = tmp_path_factory.mktemp("flights")
    (r / "datasets").mkdir()
    for f in DATA.iterdir():
        (r / "datasets" / f.name).symlink_to(f)
    app = create_app(r, 8777)
    with TestClient(app, base_url="http://localhost:8777"):
        s = app.state.services
        s.remote.enabled = False
        with s.db.begin() as tx:
            project = projects.create(tx, "Flights", "")["id"]
        yield s, project


def flown(s, job: str) -> dict:
    for _ in range(400):
        with s.db.begin() as tx:
            j = tx.need("job", job)
            if j["experiment_id"]:
                return records.get(tx, j["experiment_id"])
            assert j["state"] in ("queued", "starting", "running", "succeeded"), j["message"]
        time.sleep(0.1)
    raise AssertionError("still running")


def to_orbit(s, project: str, payload: float = 0, craft: list | None = None, **more) -> dict:
    pad = next(p for p in shelf()["pads"] if "falcon-9" in p["rockets"])
    plan = {"rocket": {"register": "falcon-9"}, "pad": {"place": pad["place"], "pad": pad["pad"]}, "orbit": {"height_km": 400}, "steps": [{"do": "cast", "parts": ["Second stage"]}], **more}
    try:
        return s.flights.fly(project_id=project, plan=plan | ({"craft": craft} if craft else {"payload_kg": payload}))
    except Busy as e:  # the pad or the booster of the flight before: let the days pass
        with s.db.begin() as tx:
            s.yard.go(tx, e.detail["day"])
        return to_orbit(s, project, payload, craft, **more)


def test_a_flight_whose_first_stage_comes_back(world):
    s, project = world
    e = flown(s, to_orbit(s, project, 8000, rocket={"register": "falcon-9", "back": {"0": "pad"}}))
    assert e["verdict"] == "holds", e["assessment"]["summary"]
    f = json.loads(s.store.read(e["files"]["flight.json"]))
    home = f["marks"]["homes"][0]
    assert home["touch_ms"] < 1 and home["place"]
    assert [x for x in f["events"] if x["kind"] == "home"] and [x for x in f["climb"]["dropped"] if x.get("home")]
    assert e["lock"]["vehicle"]["back"][0]["to"] == "pad"


# -- the shelf and the drafts --------------------------------------------------------------------------------------------------------
def test_the_shelf_holds_what_can_fly_and_says_why_the_rest_cannot():
    s = shelf()
    can = {r["id"] for r in s["rockets"] if not r["problem"]}
    assert {"falcon-9", "falcon-heavy", "sls-block-1", "long-march-5", "ariane-64", "saturn-v", "starship-v3"} <= can
    assert all(r["problem"] or r["stages"] for r in s["rockets"])
    craft = {c["id"]: c for c in s["craft"]}
    assert craft["orion"]["parts"][0]["tower_kg"] > 8000 and craft["lanyue"]["parts"][0]["missing"]  # nobody has published it: the owner may enter a value
    assert all(p["dry_kg"] is None or p["dry_kg"] > 0 for c in s["craft"] for p in c["parts"])
    assert {x["id"] for x in s["stations"]} == {"iss", "tiangong"}


@pytest.mark.parametrize("kind", list(PROFILES))
def test_every_kind_of_flight_has_a_draft_that_the_core_understands(kind):
    ships = {"station": ["crew-dragon"], "moon-around": ["orion"], "moon-return": ["apollo-lm", "apollo-csm"], "mars-land": ["msl-skycrane"]}.get(kind, ["blue-ghost"])
    o = {**stations.craft("iss")["orbit"]}
    d = draft(kind, parts(*ships), last_stage="Second stage", site={"world": "moon", "latitude": 0, "longitude": 0}, target={"name": "ISS", **o}, waiting=[])
    assert all(x.startswith(("It comes home to its usual area", "It lands where it can be caught")) for x in d["say"]) and all(s["do"] in STEPS for s in d["steps"])
    assert bool(d["steps"]) == (kind != "own")


def test_a_ship_from_a_station_comes_home_to_its_area_and_a_missing_place_is_refused_at_once(world):
    iss = {"name": "ISS", **stations.craft("iss")["orbit"]}
    for ship, where in (("crew-dragon", "Pacific"), ("soyuz-ms", "Dzhezkazgan"), ("shenzhou", "Dongfeng")):
        last = draft("station", parts(ship), last_stage="Second stage", site=None, target=iss, waiting=[])["steps"][-1]
        assert last["do"] == "land" and where in last["site"]["name"]
    s, project = world
    jobs = len(s.jobs._running)
    with pytest.raises(CortexaError, match="Step 2.*no landing place"):
        s.flights.fly(project_id=project, plan={"rocket": {"register": "falcon-9"}, "pad": {"place": "ksc", "pad": "lc-39a"}, "craft": parts("crew-dragon"), "steps": [{"do": "cast", "parts": ["Second stage"]}, {"do": "land"}]})
    assert len(s.jobs._running) == jobs


def test_a_draft_says_what_is_missing():
    assert "heat shield" in " ".join(draft("mars-land", parts("blue-ghost"), last_stage="S", site=None, target=None, waiting=[])["say"])
    assert "no lander" in " ".join(draft("moon-return", parts("orion"), last_stage="S", site=None, target=None, waiting=[])["say"])


# -- flights -------------------------------------------------------------------------------------------------------------------------
def test_a_satellite_stays_in_orbit_until_it_is_set_aside(world):
    s, project = world
    e = flown(s, to_orbit(s, project, 5000))
    assert e["verdict"] == "holds", e["assessment"]["summary"]
    h = e["metrics"]["headline"]
    assert h["liftoff_mass"] > 500e3 and h["margin"] > 0 and e["lock"]["environment"] and e["files"]["flight.json"]
    mine = [c for c in s.fleet.listing(project) if c["flight"] == e["id"]]
    assert len(mine) == 1 and 380e3 < mine[0]["orbit"]["low_m"] < 420e3 and len(mine[0]["path"]) == 180
    s.fleet.aside(e["id"], True)
    assert not [c for c in s.fleet.listing(project) if c["flight"] == e["id"]]
    s.fleet.aside(e["id"], False)
    s.fleet.rename(mine[0]["id"], "Probe One")
    assert [c["name"] for c in s.fleet.listing(project) if c["flight"] == e["id"]] == ["Probe One"]
    # the same flight again gives the same figures
    again = flown(s, s.flights.repeat(e["id"], newest=False, overrides={}))
    assert again["metrics"]["headline"] == h and again["parent_id"] == e["id"]


def test_what_the_picture_needs_is_in_the_record(world):
    """Between two calculated points the browser draws a curve: it needs the exact velocity at both, or things that meet miss each other."""
    import json

    s, project = world
    e = flown(s, to_orbit(s, project, 5000, orbit={"height_km": 300}, steps=[{"do": "raise", "height_km": 900}]))
    assert e["verdict"] == "holds", e["assessment"]["summary"]
    f = json.loads(s.store.read(e["files"]["flight.json"]))
    burns = [x for x in f["stretches"] if x["kind"] == "burn"]
    assert burns and all(min(b["g"]) > 0.01 for b in burns)
    for x in f["stretches"]:
        if "v" not in x:
            continue
        t, p, v = (np.array(x[k], float) for k in ("t", "path", "v"))
        assert len(t) == len(p) == len(v) and (np.diff(t) > 0).all()
        # leave out every point in turn and draw the curve from its neighbours: it must pass where the point was
        w, u = t[2:] - t[:-2], ((t[1:-1] - t[:-2]) / (t[2:] - t[:-2]))[:, None]
        drawn = (2 * u**3 - 3 * u**2 + 1) * p[:-2] + (u**3 - 2 * u**2 + u) * w[:, None] * v[:-2] + (3 * u**2 - 2 * u**3) * p[2:] + (u**3 - u**2) * w[:, None] * v[2:]
        if x["kind"] == "climb":  # its push jumps where a stage goes; everywhere else the curve is as good
            miss = np.linalg.norm(drawn - p[1:-1], axis=1)
            assert np.median(miss) < 0.5 and miss.max() < 60, (np.median(miss), miss.max())
            continue
        r = np.linalg.norm(p, axis=1)
        wave = (np.linalg.norm(v, axis=1) / r).max()
        allowed = 3 * (w * wave) ** 4 / 384 * r.max() + 3.0  # what a curve of this kind misses by itself on a round orbit
        assert (np.linalg.norm(drawn - p[1:-1], axis=1) < allowed).all(), x["name"]
        assert allowed.min() < 100
    ends = [(np.array(a["path"][-1]), np.array(b["path"][0])) for a, b in zip(f["stretches"], f["stretches"][1:], strict=False) if a["frame"] == b["frame"] == "stars" and a["world"] == b["world"]]
    assert ends and max(float(np.linalg.norm(a - b)) for a, b in ends) < 1.0


def test_a_craft_in_orbit_flies_on_and_is_then_used(world):
    s, project = world
    tug = [{"name": "Tug", "look": "service", "dry_kg": 1500, "propellant_kg": 3000, "thrust_n": 8000, "isp_s": 320, "diameter_m": 3}]
    first = flown(s, to_orbit(s, project, craft=tug))
    here = next(c for c in s.fleet.listing(project) if c["flight"] == first["id"])
    second = flown(s, s.flights.fly(project_id=project, plan={"resume": here["id"], "steps": [{"do": "raise", "height_km": 900}]}))
    assert second["verdict"] == "holds", second["assessment"]["summary"]
    now = s.fleet.listing(project)
    assert here["id"] not in {c["id"] for c in now}
    moved = next(c for c in now if c["flight"] == second["id"])
    assert 880e3 < moved["orbit"]["low_m"] < 920e3 and moved["mass_kg"] < here["mass_kg"]
    s.fleet.aside(second["id"], True)  # only a trial: the tug is where it was
    assert here["id"] in {c["id"] for c in s.fleet.listing(project)}


def test_too_much_is_refused_with_the_reason(world):
    s, project = world
    e = flown(s, to_orbit(s, project, 35000))
    assert e["verdict"] == "fails" and "kg" in e["assessment"]["summary"] and not [c for c in s.fleet.listing(project) if c["flight"] == e["id"]]


def test_a_plan_that_names_nothing_is_refused(world):
    s, project = world
    for plan, said in (({"steps": []}, "rocket"), ({"rocket": {"register": "falcon-9"}}, "place"), ({"rocket": {"register": "iss"}}, "not a rocket"), ({"resume": "x.0"}, "not known"),
                       ({"rocket": {"register": "falcon-9"}, "pad": {"world": "earth", "latitude": 28, "longitude": -80}, "waiting": [{"station": "gateway"}]}, "not in orbit")):
        with pytest.raises(CortexaError, match=said):
            s.flights.fly(project_id=project, plan=plan)


def test_the_stations_stand_where_their_orbits_say():
    for id, low, tilt in (("iss", 380e3, 51.6), ("tiangong", 370e3, 41.5)):
        c = stations.craft(id)
        r, v = np.array(c["fixed"][:3]), np.array(c["fixed"][3:]) + np.cross([0, 0, 7.2921159e-5], c["fixed"][:3])
        n = np.cross(r, v)
        assert abs(np.degrees(np.arccos(n[2] / np.linalg.norm(n))) - tilt) < 0.1 and np.linalg.norm(r) - 6378137 > low and c["parts"][0]["dry_kg"] > 60e3


def test_a_mountain_in_the_way_is_found(world):
    """The path is laid over the map of heights: a descent that would run through Olympus Mons is refused."""
    s, _ = world
    from cortexa.simulation.flights import SHAPE

    high, r = np.radians([18.65, 226.2]), SHAPE["mars"][0]
    at = lambda lat, lon, h: ((r + h) * np.array([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)])).tolist()  # noqa: E731
    away = [at(high[0], high[1] + d, 3000 + 1e5 * abs(d) * 3) for d in np.linspace(0.1, -0.1, 60)]
    struck = s.flights.under_ground({"stretches": [{"world": "mars", "kind": "descent", "path": away}]})
    assert "strike the ground" in struck and "north" in struck
    free = [at(high[0], high[1] + d, 60e3) for d in np.linspace(0.1, -0.1, 60)]
    assert s.flights.under_ground({"stretches": [{"world": "mars", "kind": "descent", "path": free}]}) == ""


def test_an_orbit_is_inclined_enough_to_point_at_mars(shared):
    """From 28.6 degrees north a launch due east just misses the way to Mars; the inclination is then raised and that is said."""
    rows = {r["id"]: r for r in shelf()["rockets"]}
    assert not rows["falcon-heavy"]["problem"]
    from cortexa.industry.register import register

    r = register()
    rocket = {"entry": r.get("falcon-heavy"), "engines": {s["engine"]: r.get(s["engine"]) for s in r.get("falcon-heavy")["stages"]}}
    f = flight_plan.fly(shared.astro, shared.astro.et(frozen.ARRANGEMENT), {"rocket": rocket, "pad": {"world": "earth", "latitude": 28.608, "longitude": -80.604, "height": 3}, "payload_kg": 3000,
                                                                          "steps": [{"do": "leave", "world": "mars", "days": 300, "height_km": 400, "pass": True}]})
    assert f["ok"], f["why"]
    assert any("points" in n and "inclined" in n for n in f["notes"])
