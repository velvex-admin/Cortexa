"""Engines and rockets against real ones, and flights on which something goes wrong."""

from __future__ import annotations

import copy

import numpy as np
import pytest

from cortexa.core.errors import CortexaError
from cortexa.geometry import recipe, rocket_shape
from cortexa.rocketry import engines, rockets
from cortexa.simulation import trials
from cortexa.simulation.flight import run

EARTH = {"id": "earth", "equatorial_radius": 6378136.6, "polar_radius": 6356751.9, "gm": 3.986004418e14, "spin_rate": 7.2921150e-5}
# published figures: chamber pressure (bar), nozzle, seconds in vacuum and at sea level
REAL = [
    ("Merlin 1D", "kerosene", "simple", 97, 16, 311, 282), ("Merlin Vacuum", "kerosene", "simple", 97, 165, 348, None), ("F-1", "kerosene", "simple", 70, 16, 304, 263),
    ("RD-180", "kerosene", "strong", 267, 36.9, 338, 311), ("Raptor 2", "methane", "strong", 300, 34, 347, 327), ("RS-25", "hydrogen", "strong", 206, 69, 452, 366),
    ("Vulcain 2", "hydrogen", "simple", 117, 58, 431, None), ("J-2", "hydrogen", "simple", 52.6, 27.5, 421, None), ("RL10B-2", "hydrogen", "strong", 44, 285, 465.5, None),
    ("RL10A-4-2", "hydrogen", "strong", 42, 84, 450.5, None), ("AJ10-118K", "storable", "none", 9, 65, 320, None), ("Apollo service engine", "storable", "none", 7, 62.5, 314, None),
]


@pytest.mark.parametrize("name, fuel, feed, bar, nozzle, vacuum, sea", REAL, ids=[r[0] for r in REAL])
def test_real_engines_are_met_within_four_percent(name, fuel, feed, bar, nozzle, vacuum, sea):
    e = engines.figures({"fuel": fuel, "feed": feed, "pressure_bar": bar, "throat_m": 0.25, "nozzle": nozzle})
    assert e["isp_vac_s"] == pytest.approx(vacuum, rel=0.04)
    if sea:
        assert e["isp_sea_s"] == pytest.approx(sea, rel=0.04)
        assert e["works_at_sea"]


def test_a_nozzle_for_space_does_not_work_at_sea_level():
    ready = {e["id"]: engines.figures(e) for e in engines.READY}
    assert ready["kerosene-medium"]["works_at_sea"] and not ready["kerosene-space"]["works_at_sea"] and not ready["hydrogen-space"]["works_at_sea"]
    with pytest.raises(CortexaError):
        engines.clean({"fuel": "kerosene", "feed": "none", "pressure_bar": 90, "throat_m": 0.2, "nozzle": 16})


def test_stages_weigh_about_what_real_ones_do():
    ready = {e["id"]: e for e in engines.READY}
    f = rockets.work_out(rockets.start())  # much like a Falcon 9 thrown away: 25.6 t with legs, 3.9 t
    assert 16e3 < f["stages"][0]["dry_kg"] < 26e3 and 3.2e3 < f["stages"][1]["dry_kg"] < 5.2e3 and 60 < f["height_m"] < 75
    j2 = {"fuel": "hydrogen", "feed": "simple", "pressure_bar": 52.6, "throat_m": 0.375, "nozzle": 27.5}
    moon = rockets.start() | {"diameter": 10, "nose": 6.6, "nose_length": 12, "payload_kg": 45e3, "stages": [
        {"engine": ready["kerosene-giant"], "count": 5, "propellant_kg": 2.16e6}, {"engine": j2, "count": 5, "propellant_kg": 443e3}, {"engine": j2, "count": 1, "propellant_kg": 107e3}]}
    f = rockets.work_out(moon)  # a Saturn V: 131 t, 36 t, 11 t
    assert [s["dry_kg"] for s in f["stages"]] == [pytest.approx(131e3, rel=0.25), pytest.approx(36e3, rel=0.25), pytest.approx(11e3, rel=0.25)]


def test_circles_fit_without_touching():
    for n in range(1, 38):
        room = 0.5 * 1.05 * (2.2 * n**0.5 + 0.4)
        rings = rockets.arrange(n, 0.5, room)
        assert rings and sum(k for k, _ in rings) == n
        at = [(ring * np.cos(2 * np.pi * i / k), ring * np.sin(2 * np.pi * i / k)) for k, ring in rings for i in range(k)]
        assert all(np.hypot(*p) + 0.5 <= room + 1e-6 for p in at)
        assert all(np.hypot(p[0] - q[0], p[1] - q[1]) > 0.98 for i, p in enumerate(at) for q in at[:i])
    assert rockets.arrange(9, 1.0, 2.0) is None


def boosted(kind="solid", n=2):
    s = rockets.start()
    s["boosters"] = {"kind": kind, "count": n, "propellant_kg": 130e3, "diameter": 2.0 if kind == "solid" else 3.0, "engine": s["stages"][0]["engine"] if kind == "liquid" else None, "engines": 4}
    return s


def test_boosters_burn_together_with_the_stage_between_them():
    s = boosted()
    f, plain = rockets.work_out(s), rockets.work_out(rockets.start())
    assert not f["problems"] and len(f["phases"]) == 3 and f["phases"][0]["drops"] == "boosters"
    burnt = sum(p["propellant_kg"] for p in f["phases"])
    assert burnt == pytest.approx(380e3 + 92e3 + 260e3)
    assert f["phases"][0]["thrust_vac_n"] > plain["phases"][0]["thrust_vac_n"] and f["speed_ms"] > plain["speed_ms"]


@pytest.mark.parametrize("spec", [rockets.start(), boosted(), boosted("liquid", 4)], ids=["plain", "solid", "liquid"])
def test_every_rocket_has_a_shape_that_matches_its_figures(spec):
    f = rockets.work_out(spec)
    r = rocket_shape.recipe(spec, f, "k")
    parts = recipe.resolve(r)
    facts = recipe.facts(r)
    assert facts["body_key"] == "k" and facts["stages"][0]["name"] in ("Stage 1", "Boosters") and facts["own_works"]
    tops = [p["at"][2] + p["size"].get("height", 0) for p in parts]
    assert max(tops) == pytest.approx(f["height_m"], abs=0.3)
    assert any(p["id"].startswith("nose_") for p in parts) and any(p["id"].startswith("cargo_") for p in parts)
    assert any(p["id"].startswith("booster_") for p in parts) == bool(spec["boosters"])


def fly(spec, mishap=None):
    f = rockets.work_out(spec)
    facts = rockets.facts(spec, f)
    return run.fly({"body": EARTH, "site": {"latitude": 28.6, "longitude": -80.6, "elevation": 3.0}, "vehicle": facts, "rotation": np.eye(3).tolist(), "payload_kg": None,
                    "altitude_m": 200e3, "inclination_deg": None, "mishap": mishap}, lambda *_: None)


def test_what_is_let_go_comes_down_and_the_nose_opens_above_the_air():
    o = fly(boosted())
    assert o["reached"] and [d["part"] for d in o["dropped"]] == [0, 1, "nose"]
    for d in o["dropped"]:
        assert d["lands"] and len(d["t"]) == len(d["path_fixed"])
        i = int(np.argmin(np.abs(np.subtract(o["series"]["t"], d["t0"]))))
        assert np.linalg.norm(np.subtract(d["path_fixed"][0], o["path_fixed"][i])) < 5  # it starts where the rocket is
    i = next(k for k, t in enumerate(o["series"]["t"]) if t >= o["nose_off_s"])
    assert 80e3 < o["series"]["height"][i] < 140e3


def test_one_engine_of_nine_can_be_spared_and_the_only_one_cannot():
    whole, hurt = fly(rockets.start()), fly(rockets.start(), {"kind": "engine_out", "stage": 0, "share": 0.4})
    assert hurt["reached"] and hurt["margin"] < whole["margin"] and hurt["mishap"]["left"] == 8
    assert set(hurt["series"]["stage"]) <= {0, 1}  # still two stages, although one burns in two ways
    alone = fly(rockets.start(), {"kind": "engine_out", "stage": 1, "share": 0.4})
    assert not alone["reached"] and alone["mishap"]["left"] == 0


def test_a_rocket_that_breaks_up_ends_there():
    o = fly(rockets.start(), {"kind": "breakup", "stage": 0, "share": 0.0})
    assert not o["reached"] and o["falls_back"] and o["series"]["t"][-1] == pytest.approx(o["mishap"]["t"], abs=0.01)
    assert 40 < o["mishap"]["t"] < 100 and o["max_q"] == pytest.approx(max(o["series"]["q"]), rel=0.05)


def test_trying_things_makes_them_safer_and_only_that_thing():
    e = engines.figures({"fuel": "methane", "feed": "strong", "pressure_bar": 320, "throat_m": 0.2, "nozzle": 30})
    new = trials.engine_risk({}, e)
    assert new > 0.15
    assert trials.engine_risk({e["key"]: {"good": 5, "bad": 0}}, e) < new and trials.engine_risk({e["key"]: {"good": 0, "bad": 2}}, e) < new / 3
    other = engines.figures({**copy.copy(e), "pressure_bar": 310})
    assert trials.engine_risk({e["key"]: {"good": 9, "bad": 9}}, other) == other["untried"]
    ready = engines.figures(engines.READY[0])
    assert trials.engine_risk({}, ready) < 0.002


def test_luck_strikes_as_often_as_it_says(db, monkeypatch):
    import random

    monkeypatch.setattr(trials, "LUCK", random.Random(5))
    spec = rockets.start() | {"margin": 1.05, "metal": "carbon"}
    f = rockets.work_out(spec)
    facts = rockets.facts(spec, f) | {"body_key": trials.body_key(f, spec)}
    with db.begin() as tx:
        hits = [trials.draw(tx, facts) for _ in range(400)]
    broke = sum(1 for h in hits if h and h["kind"] == "breakup") / 400
    assert broke == pytest.approx(f["breaks"], abs=0.08)
    assert trials.learned(facts, None)[facts["body_key"]] == [1.0, 0.0]
