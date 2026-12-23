"""Positions, light and shadow against published facts (A1 to A5)."""

from __future__ import annotations

import math

import numpy as np
import pytest
from conftest import needs_data

pytestmark = needs_data


def test_every_world_is_near_its_orbit_through_all_fifty_years(shared):
    """Caught damaged Pluto and Saturn files once; keep it."""
    from cortexa.astro.bodies import BODIES

    a = shared.astro
    for b in BODIES.values():
        if not b.parent:
            continue
        lo, hi = a._span(b)
        for t in np.linspace(max(lo, 0) + 100, min(hi, 1.577e9) - 100, 240):
            r = float(np.linalg.norm(a.state(b.id, t, b.parent)[:3]))
            assert 0.4 * b.orbit < r < 1.7 * b.orbit, (b.id, a.utc(t))


def test_total_eclipse_of_april_2024(shared):
    e = min(shared.astro.eclipses(shared.astro.et("2024-01-01"), 400), key=lambda e: abs(e["et"] - shared.astro.et("2024-04-08T18:17:00")))
    assert abs(e["et"] - shared.astro.et("2024-04-08T18:17:16")) < 120
    assert abs(e["latitude"] - 25.3) < 0.4 and abs(e["longitude"] + 104.1) < 0.6


def test_june_solstice_sun_overhead_at_the_tropic(shared):
    lat, _ = shared.astro.sub_solar("earth", shared.astro.et("2026-06-21T08:25:00"))
    assert abs(lat - 23.43) < 0.03


def test_mars_closest_approach_of_2003(shared):
    t = shared.astro.et("2003-08-27T09:51:00")
    d = np.linalg.norm(shared.astro.state("mars", t, "earth")[:3])
    assert abs(d / 1.495978707e11 - 0.37272) < 2e-5


def test_the_browser_blend_stays_within_a_kilometre(shared):
    """The same cubic blend the engine uses, compared with the kernels."""
    from cortexa.astro.service import unpack

    a = shared.astro
    start = a.et("2026-12-01")
    head, data = unpack(a.window(start, start + 20 * 86400))
    for b in head["bodies"]:
        if b["status"] != "ok" or not b["parent"]:
            continue
        n, o = b["position"]["count"], b["position"]["offset"]
        s = data[o:o + n * 6].reshape(n, 6)
        h = (head["end"] - head["start"]) / (n - 1)
        for i in np.linspace(0, n - 2, min(6, n - 1)).astype(int):
            mid = (s[i, :3] + s[i + 1, :3]) / 2 + h / 8 * (s[i, 3:] - s[i + 1, 3:])
            true = a.state(b["id"], head["start"] + (i + 0.5) * h, b["parent"])[:3]
            assert np.linalg.norm(mid - true) < 1500, b["id"]


def test_polar_night_and_midnight_sun(shared):
    env, a = shared.environment, shared.astro
    dark = env.report("earth", -89.99, 0, a.et("2026-06-21T00:00:00"), full=False)
    light = env.report("earth", -89.99, 0, a.et("2026-12-21T00:00:00"), full=False)
    assert "does not rise" in dark.get("daylight").text
    assert light.get("daylight").value > dark.get("daylight").value


def test_places_differ_as_they_should(shared):
    env, et = shared.environment, shared.astro.et("2026-12-23")
    cape = env.report("earth", 28.6, -80.6, et, full=False)
    ice = env.report("earth", -75.1, 123.35, et, full=False)
    moon = env.report("moon", -89.45, -137.3, et, full=False)
    assert cape.get("spin_boost").value > 400 > 130 > ice.get("spin_boost").value > 110
    assert math.isclose(moon.get("gravity").value, 1.62, abs_tol=0.02)
    assert ice.get("cover").value != "sea"


@pytest.mark.parametrize(("body", "lat", "lon", "metres", "within"), [
    ("earth", 27.988, 86.925, 8700, 160), ("earth", 31.5, 35.48, -415, 30), ("earth", -90, 0, 2830, 40), ("mars", 18.65, -133.8, 19000, 2600), ("moon", 0.674, 23.473, -1930, 120)])
def test_known_heights(shared, body, lat, lon, metres, within):
    shared.remote.enabled = True
    try:
        g = shared.environment.ground(body, lat, lon)
    finally:
        shared.remote.enabled = False
    assert abs(g["height"] - metres) < within


def test_names_find_what_people_look_for(shared):
    n = shared.names
    assert n.search("Amman", 3)[0]["name"] == "Amman"
    assert n.search("Olympus Mons", 3)[0]["body"] == "mars"
    assert n.nearest("moon", -43.3, -11.2)["name"].startswith("Tycho")
    assert any("Apollo 11" in s["name"] for s in n.sights("moon"))
