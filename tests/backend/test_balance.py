"""The balance of a rocket, its engines against the wind, the first seconds beside the tower, and what the makers hold back."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from cortexa.flight import balance, plan
from cortexa.flight.vehicle import from_register
from cortexa.industry.register import register

R = register()
ENGINES = {b["id"]: b for b in R.entries.values() if b["kind"] == "engine"}


def made(id: str, load: float):
    e = R.get(id)
    return from_register(e, ENGINES, load), balance.read(e)


@pytest.mark.parametrize("id", ["falcon-9", "ariane-62", "atlas-v-n22", "soyuz-2-1a", "starship-v3", "sls-block-1", "h3-24l", "vega-c"])
def test_every_rocket_has_a_sensible_balance(id):
    v, b = made(id, 5000)
    whole = R.get(id)["figures"]["height_m"]["value"]
    assert b.top == pytest.approx(whole, rel=0.12)
    full = {i: 1.0 for i in range(len(v.stages))}
    mass, centre, turning = balance.weigh(v, b, full)
    assert mass == pytest.approx(v.mass, rel=1e-6) and 0.2 * b.top < centre < 0.6 * b.top
    assert 0.02 < turning / (mass * b.top**2) < 0.12  # a rod of even mass has 1/12
    slope, at, _, _ = balance.pushed(b, set(full))
    assert 0.8 < slope < 9 and at > centre  # without steering it turns over; behind a wide fairing the air pulls back a part


def test_the_centre_of_mass_rises_as_the_first_stage_empties():
    v, b = made("falcon-9", 12000)
    heights = [balance.weigh(v, b, {0: f, 1: 1.0})[1] for f in (1.0, 0.6, 0.2, 0.02)]
    assert heights == sorted(heights)


def test_more_wind_asks_for_more_swing():
    v, b = made("falcon-9", 12000)
    t = np.array([0.0, 60.0])
    mass, thrust, q = np.array([v.mass, v.mass - 150e3]), np.array([7.6e6, 8.0e6]), np.array([0.0, 30e3])
    small, large = (balance.swing(v, b, t, mass, thrust, q, np.array([0.0, a]))[1] for a in (2.0, 6.0))
    assert 0.1 < small < large < 5.0 and large == pytest.approx(3 * small, rel=0.35)
    assert balance.gust(np.array([100.0, 5000.0])).tolist() == pytest.approx([5.1, 7.65])


def test_the_wind_near_the_ground_grows_as_nasa_says():
    z = np.array([10.0, 18.3, 61.0, 152.4])
    u = balance.near_ground(10.0, z)
    assert u[0] == pytest.approx(10.0) and (np.diff(u) > 0).all() and u[-1] < 15


def test_a_rocket_drifts_with_the_wind_and_keeps_clear_of_its_tower():
    v, b = made("falcon-9", 12000)
    tower = [{"name": "Tower", "e": -24.0, "n": 0.0, "h": 100.0, "w": 12.0}]
    calm, blown, gusty = (balance.rise(v, b, e, 0.0, gusty=g) for e, g in ((0.0, 1.0), (-13.0, 1.0), (-13.0, 1.5)))
    a, c, d = (balance.clearance(r, b, tower, 3.0)[0] for r in (calm, blown, gusty))
    assert a["still"] == a["least"] == pytest.approx(24 - 6 - b.radius, abs=0.1)
    assert a["least"] > c["least"] > d["least"] > 0
    assert calm.swing < 0.01 and np.abs(calm.aside).max() < 1e-6


def test_what_makers_hold_back_rides_on_the_last_stage():
    table = json.loads((Path(plan.__file__).with_name("held_back.json")).read_text())
    assert table["falcon-9"]["held_kg"] == pytest.approx(1640, abs=250)
    for id, x in table.items():
        e = R.get(id)
        assert x["published_kg"] == e["figures"][x["figure"]]["value"], id  # the register has moved on: run tools/derive/held_back.py again
        a, b = (plan.rocket({"entry": e, "engines": ENGINES, **k}, 1000.0, fairing=True) for k in ({}, {"bare": True}))
        assert a.stages[-1].dry - b.stages[-1].dry == pytest.approx(x["held_kg"])


def test_a_load_beyond_the_makers_figure_is_no_success():
    e = R.get("falcon-9")
    p = {"rocket": {"entry": e}, "pad": {"world": "earth"}, "payload_kg": 25000, "steps": []}
    f = {"ok": True, "marks": {}, "left": {}, "steps_done": 0}
    assert plan.summary(f, p)[0] == "exceeds_limit" and plan.summary(f, {**p, "payload_kg": 20000})[0] == "within_limits"
