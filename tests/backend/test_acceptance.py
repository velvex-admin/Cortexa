"""The points of the plan's acceptance list (blueprint 21.3) that no other test covers."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from conftest import needs_data

pytestmark = needs_data
HORIZONS = json.loads((Path(__file__).parents[1] / "fixtures" / "horizons.json").read_text())
# Horizons and Cortexa use slightly different editions of the same NASA files; these are the differences found, rounded up
EDITIONS_KM = {"jupiter": 20, "io": 20, "triton": 500}


@pytest.mark.parametrize("body", list(HORIZONS["km"]))
def test_a2_positions_agree_with_jpl_horizons(shared, body):
    for jd, r in zip(HORIZONS["jd_tdb"], HORIZONS["km"][body], strict=True):
        ours = np.asarray(shared.astro.state(body, (jd - 2451545.0) * 86400, "sun")[:3]) / 1000
        assert np.linalg.norm(ours - r) < EDITIONS_KM.get(body, 8), jd


def test_a7_every_picture_and_height_has_a_catalogue_entry(shared):
    from cortexa.astro.bodies import BODIES
    from cortexa.data import catalogue

    seen = 0
    for b in BODIES:
        for got in (shared.maps.tile(b, "color", 2, 1, 1), shared.heights.tile(b, 2, 1, 1)):
            if got and got[0]:
                e = catalogue.entry(got[1])
                assert e["title"] and e["publisher"] and e["licence"], got[1]
                seen += 1
    assert seen >= 25


def test_a8_every_value_says_what_it_is_and_where_it_comes_from(shared):
    et = shared.astro.et("2026-12-23T12:00:00")
    for body, lat, lon in (("earth", 28.6, -80.6), ("earth", -75.1, 123.35), ("moon", -89.45, -137.3), ("mars", 18.65, -133.8), ("titan", 10, 20), ("venus", 0, 0), ("pluto", 25, 175)):
        report = shared.environment.report(body, lat, lon, et).as_dict()
        assert len(report["quantities"]) >= 5, body
        for q in report["quantities"]:
            assert q["label"] in ("Real", "Calculated", "Illustrative") and q["source"] and q["text"], (body, q["key"])


def test_a19_without_a_connection_the_worlds_are_still_there(shared):
    assert not shared.remote.online
    for body in ("mercury", "venus", "earth", "moon", "mars", "phobos", "jupiter", "io", "europa", "ganymede", "callisto", "saturn", "titan", "uranus", "neptune", "triton", "pluto", "charon"):
        for z, x, y in ((0, 0, 0), (1, 1, 1), (2, 1, 2)):
            got = shared.maps.tile(body, "color", z, x, y)
            assert got and got[0][:2] == b"\xff\xd8", (body, z)
    for body in ("earth", "moon", "mars"):
        assert shared.heights.tile(body, 3, 2, 3)[0]
    report = shared.environment.report("earth", 31.95, 35.93, shared.astro.et("2026-12-23T12:00:00"))
    assert report.get("elevation").value > 500 and report.get("daylight").value > 0


LANDMARKS = [
    ("earth", "Amman", 31.95, 35.93, 0.15), ("earth", "Paris", 48.86, 2.35, 0.15), ("earth", "Tokyo", 35.68, 139.75, 0.25), ("earth", "Cape Town", -33.92, 18.42, 0.2),
    ("earth", "New York", 40.71, -74.0, 0.3), ("earth", "Rio de Janeiro", -22.91, -43.2, 0.3), ("earth", "Mount Everest", 27.988, 86.925, 0.1), ("earth", "Reykjavík", 64.15, -21.94, 0.2),
    ("moon", "Tycho", -43.3, -11.36, 0.3), ("moon", "Copernicus", 9.62, -20.08, 0.3), ("moon", "Plato", 51.62, -9.38, 0.3), ("moon", "Mare Tranquillitatis", 8.35, 30.83, 0.6),
    ("moon", "Shackleton", -89.67, 129.78, 0.3), ("moon", "Aristarchus", 23.73, -47.49, 0.3),
    ("mars", "Olympus Mons", 18.65, -133.8, 0.5), ("mars", "Gale", -5.37, 137.81, 0.3), ("mars", "Jezero", 18.41, 77.69, 0.3), ("mars", "Hellas Planitia", -42.43, 70.5, 1.0),
    ("mars", "Ascraeus Mons", 11.92, -104.08, 0.5), ("mars", "Arsia Mons", -8.26, -120.09, 0.5),
]


@pytest.mark.parametrize(("body", "name", "lat", "lon", "within"), LANDMARKS)
def test_a21_landmarks_are_where_they_should_be(shared, body, name, lat, lon, within):
    found = [f for f in shared.names.search(name, 12, body) if f["name"].lower().startswith(name.lower())]
    assert found, name

    def off(f):
        dlon = (f["lon"] - lon + 180) % 360 - 180
        return math.hypot(f["lat"] - lat, dlon * math.cos(math.radians(lat)))

    assert min(off(f) for f in found) < within, [(f["name"], f["lat"], f["lon"]) for f in found]


@pytest.mark.parametrize(("slope", "aspect"), [(0.0, 0), (3.0, 90), (12.0, 180), (31.0, 225)])
def test_a22_height_and_slope_of_a_known_hillside(shared, monkeypatch, slope, aspect):
    side, n = 90.0, 9
    axis = np.linspace(-side / 2, side / 2, n)
    east, north = np.meshgrid(axis, -axis)
    t = math.tan(math.radians(slope))
    fall = math.radians(aspect)  # the way downhill
    hill = 500 - t * (east * math.sin(fall) + north * math.cos(fall))
    monkeypatch.setattr(shared.heights, "patch", lambda *a, **k: {"height": hill, "spacing_m": side / (n - 1), "source": "earth-etopo"})
    g = shared.environment.ground("earth", 10, 20, side)
    assert abs(g["height"] - 500) < 1e-9 and abs(g["slope"] - slope) < 1e-6
    if slope:
        assert abs((g["aspect"] - aspect + 180) % 360 - 180) < 1e-6
