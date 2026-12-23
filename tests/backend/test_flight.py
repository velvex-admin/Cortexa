"""Flights: textbook answers, sensible differences between places, honest failures (A14, A23)."""

from __future__ import annotations

import pytest
from conftest import needs_data
from cortexa.geometry import recipe
from cortexa.geometry.designs import Designs
from cortexa.simulation import verify
from cortexa.simulation.flight import run

EARTH = {"id": "earth", "equatorial_radius": 6378136.6, "polar_radius": 6356751.9, "gm": 3.986004355e14, "spin_rate": 7.2921159e-5}
LEVEL = [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]]


def launch(lat: float, payload: float | None = None, **more):
    facts = recipe.facts(Designs.hangar_item("two-stage-rocket")["recipe"])
    return run.fly({"body": EARTH, "vehicle": facts, "payload_kg": payload, "rotation": LEVEL,
                    "site": {"latitude": lat, "longitude": 0.0, "elevation": 0.0}, **more}, lambda *_: None)


def test_every_textbook_example_is_reproduced():
    bad = [r for r in verify.run() if not r["ok"]]
    assert not bad


def test_the_equator_helps_and_the_pole_does_not():
    margins = [launch(lat)["margin"] for lat in (0, 45, 75, 89.9)]
    assert margins == sorted(margins, reverse=True) and margins[-1] > 0
    # the ground moves at 465 m/s at the equator; needing less speed also means a shorter, cheaper burn
    assert 465 < margins[0] - margins[-1] < 620


def test_the_same_inputs_give_the_same_flight():
    a, b = launch(28.6), launch(28.6)
    assert a["margin"] == b["margin"] and a["path_fixed"] == b["path_fixed"]


def test_too_much_cargo_fails_without_an_error():
    f = launch(28.6, 60000)
    assert not f["reached"]


def test_a_rocket_too_heavy_to_lift_says_so():
    f = launch(28.6, 900000)
    assert f["impossible"] and not f["reached"]


@needs_data
def test_mars_window_of_late_2026(shared):
    j = run.journey({"origin": "earth", "target": "mars", "earliest_et": shared.astro.et("2026-06-01")}, shared.astro, lambda *_: None)
    assert shared.astro.utc(j["depart_et"])[:7] in ("2026-10", "2026-11")
    assert 3400 < j["first_burn"] < 3800


@pytest.mark.parametrize("key", ["two-stage-rocket", "cargo-lander", "space-tug"])
def test_flying_things_have_engine_figures(key):
    f = recipe.facts(Designs.hangar_item(key)["recipe"])
    assert f["stages"] and all(s["isp_vac_s"] > 100 for s in f["stages"])
