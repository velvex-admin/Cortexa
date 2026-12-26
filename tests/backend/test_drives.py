"""A drive over real ground (D-106)."""

from __future__ import annotations

import numpy as np
import pytest

from cortexa.core.errors import CortexaError
from cortexa.operating import drive
from cortexa.operating.drives import Traverses
from cortexa.proving import rover

R = 1737400.0


def ground(height, step: float = 50.0) -> drive.Ground:
    lat, lon = drive.square(10.0, 20.0, step * (drive.SIDE - 1), R)
    j, i = np.meshgrid(np.arange(drive.SIDE) * step, np.arange(drive.SIDE) * step)
    return drive.Ground(lat, lon, height(j, i), step, step, R, "made up")


def rig(**k):
    return Traverses._real("apollo-lrv") | {"speed": 8.0, "climb": 15.0} | k


def way(g: drive.Ground, v, a=(80, 10), b=(80, 150)):
    return drive.plan(g, v, 1.622, (g.lat[a], g.lon[a]), (g.lat[b], g.lon[b]))


def test_on_level_ground_the_way_is_straight():
    r = way(ground(lambda x, y: 0 * x), rig())
    assert r["ok"] and r["way_m"] == pytest.approx(7000, abs=5) and r["seen"] > 0.3
    # two antennas of 2 m lose each other after about 5.3 km on the round Moon
    assert 0.6 < r["seen"] < 0.85


def test_a_wall_is_gone_round_and_a_closed_one_stops_the_rover():
    wall = lambda x, y: np.where((np.abs(x - 4000) < 200) & (y > 1500), 400.0, 0.0)  # noqa: E731
    r = way(ground(wall), rig())
    assert r["ok"] and r["way_m"] > 7600 and r["steepest_deg"] < 5
    shut = way(ground(lambda x, y: np.where(np.abs(x - 4000) < 200, 400.0, 0.0)), rig())
    assert not shut["ok"] and "nowhere steeper than 15°" in shut["why"]


def test_uphill_costs_what_the_height_is_worth():
    v = rig()
    flat, up = way(ground(lambda x, y: 0 * x), v), way(ground(lambda x, y: x * 0.05), v)
    lifted = (v["mass"] + v["cargo"]) * 1.622 * 350 / 3600  # Wh
    assert up["up_m"] == pytest.approx(350, abs=1) and lifted < up["wheels_wh"] - flat["wheels_wh"] < 3 * lifted


def test_the_way_of_apollo_17_is_found_again():
    r = drive.littrow()
    assert 7.4 < r["2"]["way_m"] / 1000 < 8.224 and 3.0 < r["6"]["way_m"] / 1000 < 3.476  # the crew drove 8.224 and 3.476 km
    assert r["2"]["steepest_deg"] < 15


def test_every_real_rover_can_be_asked_and_nonsense_is_refused():
    for id in drive.REAL:
        v = Traverses._real(id)
        weight = v["mass"] * (1.622 if id == "apollo-lrv" else 3.71)
        assert drive.limit(v, weight)[0] > 8 and np.isfinite(drive.costs(v, weight)[0][45])
    g = ground(lambda x, y: 0 * x)
    with pytest.raises(CortexaError, match="same point"):
        way(g, rig(), b=(80, 10))
    assert rover.KIND.get("ground").options[0].id == "firm"
