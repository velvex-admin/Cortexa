"""The signal, the people, cold propellant, and standing after a landing (D-105)."""

from __future__ import annotations

import numpy as np
import pytest
from conftest import needs_data
from test_voyage import astro, fly, rocket  # noqa: F401

from cortexa.flight import aboard, signal, standing
from cortexa.flight.ascent import SHAPE
from cortexa.flight.craft import Part
from cortexa.flight.voyage import Pilot

R = SHAPE["earth"][0]


def test_a_line_is_broken_by_a_ball():
    a, ball = np.array([[-10.0, 0, 0]]), np.zeros((1, 3))
    assert signal.clear(a, np.array([[10.0, 0, 0]]), ball, 1.0)[0] == pytest.approx(-1)
    assert signal.clear(a, np.array([[10.0, 4.0, 0]]), ball, 1.0)[0] > 0.9
    assert signal.clear(a, np.array([[-5.0, 0, 0]]), ball, 1.0)[0] == pytest.approx(4)  # the ball lies behind


def test_the_moment_of_losing_sight_is_found_between_two_points():
    t = np.array([0.0, 100.0, 200.0, 300.0])
    assert signal.spells(t, np.array([1.0, -1.0, -1.0, 3.0]), np.zeros(4, bool)) == [(50.0, 225.0)]


def test_the_dose_follows_the_place_and_the_time():
    ground = {"world": "moon", "frame": "fixed", "kind": "ground", "t": [0, 10 * 86400.0], "path": [[1.7374e6, 0, 0]] * 2}
    a = aboard.tell([ground], 2, {"name": "A lander", "days": 3, "crew": 2})
    assert a["dose_msv"] == [pytest.approx(8.1), pytest.approx(13.7)] and a["belts"] == 0
    assert a["needs"]["oxygen_kg"] == pytest.approx(17.9) and not a["ship"]["enough"]
    out = {"world": "earth", "frame": "stars", "kind": "coast", "t": [0, 3600, 7200, 20000], "path": [[1.05 * R, 0, 0], [2 * R, 0, 0], [3 * R, 0, 0], [20 * R, 0, 0]]}
    assert aboard.phases([out])[1] == 1
    assert aboard.tell([out], 0, None) is None


def test_the_stones_and_the_slope():
    # NASA gives below 0.25 percent for a stone of 0.6 m under the 4 m² of Curiosity, at the 10 percent cover of the "many"
    assert 0.0005 < standing.stones("mars", 0.6, 4)["many"]["odds"] < 0.006
    m = standing.stones("moon", 0.3, 20)
    assert m["few"]["count"] < m["many"]["count"] < 1
    # the lunar module was built to bear 1.2 m/s to the side at 2.1 m/s down on 12 degrees
    lm = 4.24 * 0.7071, 0.45 * 7.04
    assert standing.bears(*lm, 12, 2.13, 1.622) > 1.22
    # Odysseus came down with 5.9 and 5.1 m/s on about 12 degrees and fell over
    assert standing.falls(1.57 / 2 * 0.7071, 0.45 * 4.3, 12, 5.9, 5.1, 1.622)
    assert standing.falls(1.0, 1.0, 50, 0, 0, 1.6) and not standing.falls(1.0, 1.0, 5, 0.5, 0.0, 1.6)


@needs_data
def test_cold_propellant_boils_away_with_time(astro):
    p = Pilot(astro, 852076800.0, 2)
    p.stack = [Part("Stage", 2000, 20000, 1e5, 450, boils=0.02), Part("Load", 1000)]
    p.t = 43200.0
    p.boil()
    assert p.stack[0].left == pytest.approx(19800) and p.out.marks["boiled"] == {"Stage": 200.0}
    p.boil()
    assert p.stack[0].left == pytest.approx(19800)


@needs_data
def test_a_flight_says_who_hears_it(astro):
    dsn = {"madrid": {"name": "Madrid", "network": "nasa", "lat": 40.43, "lon": -4.25}}
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=5000, orbit={"height_km": 400}, steps=[{"do": "rest", "hours": 4}], stations=dsn, people={"crew": 4, "name": "Ship", "days": 5})
    assert f["ok"] and f["signal"]["silent_s"] < 60 and max(f["signal"]["delay_s"]) < 0.03
    assert f["aboard"]["crew"] == 4 and 0.1 < f["aboard"]["dose_msv"][0] < 0.2
