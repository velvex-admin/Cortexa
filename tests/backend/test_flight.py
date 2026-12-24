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


MOON = {"id": "moon", "equatorial_radius": 1737400.0, "polar_radius": 1737400.0, "gm": 4.9028e12, "spin_rate": 2.6617e-6}
MARS = {"id": "mars", "equatorial_radius": 3396190.0, "polar_radius": 3376200.0, "gm": 4.282837e13, "spin_rate": 7.088218e-5}
ENCELADUS = {"id": "enceladus", "equatorial_radius": 256600.0, "polar_radius": 248300.0, "gm": 7.2027e9, "spin_rate": 5.3073e-5}
DEIMOS = {"id": "deimos", "equatorial_radius": 8000.0, "polar_radius": 5100.0, "gm": 9.6e4, "spin_rate": 5.7596e-5}


@pytest.mark.parametrize(("body", "key"), [(MOON, "two-stage-rocket"), (MOON, "cargo-lander"), (ENCELADUS, "two-stage-rocket"), (DEIMOS, "space-tug")])
def test_small_worlds_are_easy_to_leave(body, key):
    """These once failed with full tanks. The margin must come close to the ideal speed less the speed of the orbit."""
    facts = recipe.facts(Designs.hangar_item(key)["recipe"])
    f = run.fly({"body": body, "vehicle": facts, "rotation": LEVEL, "site": {"latitude": -10.0, "longitude": 0.0, "elevation": 0.0}}, lambda *_: None)
    assert f["reached"] and not f["gave_up"]
    r = body["equatorial_radius"]
    orbit = (body["gm"] / (r + f["altitude_m"])) ** 0.5
    best = f["ideal_speed"] - orbit
    assert best - 0.12 * orbit - 60 < f["margin"] < best + 0.02 * orbit + 12
    # what is drawn after the burn begins where the burn ends and rises to the wanted height
    end, coast = f["path_inertial"][-1], f["coast"]
    assert sum((a - b) ** 2 for a, b in zip(end, coast[0], strict=True)) ** 0.5 < 0.01 * r
    top = sum(x * x for x in coast[-1]) ** 0.5
    assert abs(top - (r + f["altitude_m"])) < 0.05 * r


def test_mars_lets_the_first_stage_go_early():
    facts = recipe.facts(Designs.hangar_item("two-stage-rocket")["recipe"])
    f = run.fly({"body": MARS, "vehicle": facts, "rotation": LEVEL, "site": {"latitude": 0.0, "longitude": 0.0, "elevation": 0.0}}, lambda *_: None)
    assert f["reached"] and f["margin"] > 2000 and f["steering"]["first_stage_burnt"] < 1


def test_a_path_not_found_is_no_verdict_on_the_rocket(monkeypatch):
    """With propellant left, the answer is 'no answer', never 'falls short'."""
    from cortexa.simulation.flight import ascent

    monkeypatch.setattr(ascent, "_search_hop", lambda *a, **k: ascent.Flight(False, margin=-1e9))
    real = ascent._search
    monkeypatch.setattr(ascent, "_search", lambda rocket, *a, **k: ascent.replace(real(rocket, *a, **k), reached=False))
    facts = recipe.facts(Designs.hangar_item("two-stage-rocket")["recipe"])
    f = run.fly({"body": MOON, "vehicle": facts, "rotation": LEVEL, "site": {"latitude": 0.0, "longitude": 0.0, "elevation": 0.0}}, lambda *_: None)
    assert not f["reached"] and f["gave_up"]


@needs_data
def test_the_way_back_starts_where_the_moon_is(shared):
    import numpy as np

    j = run.journey({"origin": "moon", "target": "earth", "earliest_et": shared.astro.et("2026-12-24")}, shared.astro, lambda *_: None)
    moon = shared.astro.state("moon", j["depart_et"], "earth")
    path, times = np.array(j["path"]), np.array(j["path_times"])
    assert np.linalg.norm(path[0] - moon[:3]) < 1e5
    leaving = (path[1] - path[0]) / (times[1] - times[0]) - moon[3:]
    assert 600 < np.linalg.norm(leaving) < 1100  # it was drawn at 63 degrees from the Moon before
    assert 6.4e6 < np.linalg.norm(path[-1]) < 6.8e6
    assert 750 < j["first_burn"] < 1000 and 3050 < j["second_burn"] < 3250


@needs_data
def test_from_the_standing_day_mars_and_the_moon_are_left_for_at_once(shared):
    from cortexa.astro import frozen

    start = shared.astro.et(frozen.ARRANGEMENT)
    for target, days in (("mars", (150, 420)), ("moon", (2, 6))):
        j = run.journey({"origin": "earth", "target": target, "earliest_et": start, "span_s": 3 * 86400.0}, shared.astro, lambda *_: None)
        assert 0 <= j["depart_et"] - start <= 3 * 86400 and days[0] < j["flight_s"] / 86400 < days[1], target
