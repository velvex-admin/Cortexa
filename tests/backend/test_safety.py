"""Flights that may not be made, blast, and what falls down (D-115)."""

from __future__ import annotations

import json

import numpy as np
import pytest
from conftest import needs_data
from test_flights import flown, world  # noqa: F401

from cortexa.flight import falling
from cortexa.flight.ascent import SPIN, WEIGHT, Pad
from cortexa.safety import blast, fall, near, people, reference
from cortexa.simulation.shelf import shelf


def test_the_real_directions_and_the_real_explosions_come_out():
    """"Finished only when" of stage 6, as far as it could be compared."""
    assert all(c.agrees for c in reference.cases()), [(c.name, c.real, c.calculated, c.note) for c in reference.cases() if not c.agrees]


def test_the_standard_is_kept_in_its_own_table():
    y = 1000 * blast.LB
    for k, p in blast.TABLE:
        assert blast.pressure(k * blast.FT * 10, y) == pytest.approx(p, rel=1e-6) and blast.distance(p, y) == pytest.approx(k * blast.FT * 10, rel=1e-6)
    assert blast.yields(5e5 * blast.LB, "kerosene") == pytest.approx(1e5 * blast.LB) and blast.yields(1e6, "methane") == pytest.approx(1e6) and blast.yields(1e5, "solid") == 0
    b = blast.pad([(3650e3, "methane"), (1600e3, "methane")], [{"name": "LC-39A", "m": 330}, {"name": "far", "m": 40000}])
    assert b["rings"][0]["m"] < b["rings"][-1]["m"] and b["near"][0]["name"] == "LC-39A" and b["near"][1]["does"] == "No damage is expected."


def test_the_falling_point_is_the_end_of_a_free_fall():
    r, v = np.array([[6428137.0, 0, 0]]), np.array([[900.0, 465.1 + 1800.0, 300.0]])
    lat, lon, left = falling.point(r, v, np.array([120.0]))
    q, w, t = r[0].copy(), v[0].copy(), 0.0
    while np.linalg.norm(q) > 6378137:
        a = -WEIGHT["earth"] * q / np.linalg.norm(q) ** 3
        q, w, t = q + w * 0.05 + a * 0.00125, w + a * 0.05, t + 0.05
    assert left[0] == pytest.approx(t, abs=0.1)
    assert lon[0] == pytest.approx(np.degrees(np.arctan2(q[1], q[0]) - SPIN["earth"] * (120 + t)), abs=0.002)
    assert np.isnan(falling.point(np.array([[6678137.0, 0, 0]]), np.array([[0, 7726.0, 0]]), np.zeros(1))[0][0])  # it stays in orbit
    pad = Pad("earth", 28.608, -80.604, 5).place
    assert falling.on_maps(pad[2] / np.linalg.norm(pad)) == pytest.approx(28.608, abs=1e-4)


def test_heavy_pieces_fall_fast_and_light_ones_drift():
    r, v = np.array([6378137.0 + 20000, 0, 0]), np.array([200.0, 1000.0, 0])
    a = fall.rain(r, v, 0.0, 25000, lambda z: (30.0, 0.0))
    s = [x["seconds"] for x in a["rows"]]
    assert s == sorted(s, reverse=True) and a["rows"][0]["lon"] > fall.rain(r, v, 0.0, 25000)["rows"][0]["lon"] and 500 < a["pieces"] < 3000


def test_people_live_where_they_live():
    assert people.dense(31.95, 35.93)[0] > 1000 and people.dense(26, -90)[0] == 0 and 7.5e9 < people.table().sum() < 8.5e9


def test_a_station_overhead_closes_the_second():
    v = np.sqrt(WEIGHT["earth"] / 6698137.0)
    t = np.linspace(0, 500, 60)
    up = np.stack([6378137.0 + 200e3 * t / 500, 0 * t, 0 * t], 1)
    over = [{"name": "Station", "crewed": True, "r": [6698137.0 * np.cos(-0.5), 6698137.0 * np.sin(-0.5), 0], "v": [-v * np.sin(-0.5), v * np.cos(-0.5), 0]}]
    w = np.sqrt(WEIGHT["earth"] / 6578137.0)
    a = near.look(t, up, (np.array([6578137.0, 0, 0]), np.array([0, w, 0])), over)
    assert a["rows"][0]["closest_m"] < 200e3 and a["delay"] and a["rows"][0]["then_m"] >= 200e3
    assert near.look(t, up, None, [{**over[0], "crewed": False}])["rows"][0]["need_m"] == 25e3


@needs_data
def test_ordinary_launches_are_allowed_and_forbidden_ones_stay_on_the_ground(world):  # noqa: F811
    s, project = world

    def fly(rocket: str, place: str, load: float, trial: bool = True, **orbit) -> tuple[dict, dict]:
        pad = next(p for p in shelf()["pads"] if rocket in p["rockets"] and p["place"] == place)
        e = flown(s, s.flights.fly(project_id=project, plan={"rocket": {"register": rocket}, "pad": {"place": place, "pad": pad["pad"]}, "orbit": {"height_km": 300, **orbit}, "payload_kg": load, "steps": [], "trial": trial}))
        return e, json.loads(s.store.read(e["files"]["flight.json"]))["safety"]

    for rocket, place, load in (("falcon-9", "ksc", 9000), ("ariane-62", "kourou", 5000), ("electron", "mahia", 150), ("sls-block-1", "ksc", 47000), ("starship-v3", "ksc", 50000), ("firefly-alpha", "vandenberg", 500), ("soyuz-2-1a", "baikonur", 3500)):
        e, j = fly(rocket, place, load)
        assert not j["refused"], (rocket, j["refused"])
    plan = {"rocket": {"register": "falcon-9"}, "pad": {"world": "earth", "latitude": 31.9, "longitude": 34.7, "name": "A hill in the east"}, "orbit": {"height_km": 300}, "payload_kg": 5000, "steps": []}
    e = flown(s, s.flights.fly(project_id=project, plan=plan))  # to the east over towns
    j = json.loads(s.store.read(e["files"]["flight.json"]))["safety"]
    assert e["outcome"] == "not_allowed" and e["verdict"] == "no_answer" and {r["id"] for r in j["rows"] if r["state"] == "refused"} == {"people"}
    assert e["metrics"]["left"] == [] and "may not be made" in e["assessment"]["summary"]
    with s.db.begin() as tx:
        assert e["id"] in __import__("cortexa.registry.projects", fromlist=["x"]).get_setting(tx, "flights_aside", [])
        assert not any(w["title"].startswith("The pad") and w["flight_id"] == e["id"] for w in s.yard.works(tx))


def test_the_sea_and_the_air_are_closed_as_far_as_in_reality():
    """D-121: Starship flights 8 and 9."""
    got = reference.closures()
    assert all(c.agrees for c in got), [(c.name, c.real, c.calculated) for c in got]


def test_a_riskier_rocket_closes_more_and_a_break_up_in_orbit_closes_seconds():
    import numpy as np

    from cortexa.safety import areas, sea, windows
    t = np.arange(0.0, 400.0, 2.0)
    track = {"t": t.tolist(), "lat": (28.5 + 0.02 * t).tolist(), "lon": (-80.6 + 0.0002 * t**2).tolist(), "fall_s": np.minimum(t, 300).tolist(), "stage": [0] * len(t)}
    stages = [{"solid": False, "dry_kg": 20000, "burn_s": 400}]
    few, many = areas.closed(track, stages, [0.01], []), areas.closed(track, stages, [0.4], [])
    long = lambda a, id: next((x["km"] for x in a["areas"] if x["id"] == id), 0)  # noqa: E731
    assert long(many, "air") > long(few, "air") > long(few, "sea") and long(many, "sea") > long(few, "sea") and 80 < few["lost_minutes"] < 110
    ring = many["areas"][0]
    assert ring["lat"][0] == ring["lat"][-1] and len(ring["lat"]) > 20
    below = sea.judge(track)
    assert below["state"] == "open" and "41010" in below["text"] and "7 degrees" in below["rule"]
    assert "no measurements" in sea.judge({**track, "lat": [0.0] * len(t), "lon": [60.0] * len(t)})["text"]
    r = np.stack([6378137 + 1000 * t, 0 * t, 0 * t], 1)
    way = {"t": t, "r": r, "end": [[6378137 + 400e3, 0, 0], [0, 7668.6, 0]]}
    clean = {"km": [200, 400, 1000], "usual": [1e-9, 1.3e-8, 1.6e-8], "own": [0, 0, 0]}
    a, b = windows.share(way, clean), windows.share(way, {**clean, "own": [0, 2e-6, 0]})
    assert 0.01 < a["usual"] < 0.06 and a["now"] == a["usual"] and b["now"] > 0.9
    assert windows.judge(a)["state"] == "kept" and windows.judge(b)["state"] in ("open", "refused") and "break-ups" in windows.judge(b)["text"]
