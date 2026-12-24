"""Whole flights from a plan: one clock, one path without gaps, one ledger of propellant."""

from __future__ import annotations

import copy
import math
import os
from pathlib import Path

import numpy as np
import pytest

from cortexa.astro import frozen
from cortexa.astro.service import Astronomy
from cortexa.flight import plan
from cortexa.flight.sky import FRAMES, Sky
from cortexa.industry.register import register

DATA = os.environ.get("CORTEXA_TEST_DATA")
pytestmark = pytest.mark.skipif(not DATA, reason="needs the positions of the worlds")
PAD = {"world": "earth", "latitude": 28.608, "longitude": -80.604, "height": 3, "name": "39A"}
SHIP = [{"name": "Service module", "dry_kg": 5000, "propellant_kg": 18410, "thrust_n": 91190, "isp_s": 314.5}, {"name": "Command module", "dry_kg": 5560, "shell": "capsule", "diameter_m": 3.91}]
LANDER = [{"name": "Descent stage", "dry_kg": 2034, "propellant_kg": 8212, "thrust_n": 45040, "isp_s": 311}, {"name": "Ascent stage", "dry_kg": 2445, "propellant_kg": 2376, "thrust_n": 15570, "isp_s": 311}]
DRAGON = [{"name": "Trunk", "dry_kg": 800, "stays": True}, {"name": "Capsule", "dry_kg": 8000, "propellant_kg": 1400, "thrust_n": 6400, "isp_s": 300, "shell": "capsule", "diameter_m": 3.7}]
SEA = {"world": "moon", "latitude": 0.674, "longitude": 23.473, "height": -1900}
JEZERO = {"world": "mars", "latitude": 18.44, "longitude": 77.45, "height": -2560}


@pytest.fixture(scope="module")
def astro():
    a = Astronomy(Path(str(DATA)) / "datasets")
    yield a
    a.close()


def rocket(id: str, **more) -> dict:
    r = register()
    return {"entry": r.get(id), "engines": {b["id"]: r.get(b["id"]) for b in r.all() if b["kind"] == "engine"}, **more}


def fly(astro, **p) -> dict:
    p.setdefault("pad", PAD)
    p.setdefault("steps", [])
    return plan.fly(astro, astro.et(frozen.ARRANGEMENT), p)


def unbroken(astro, f: dict) -> None:
    """Every piece begins where the one before it ended: in time, and in space seen from the stars."""
    end = max(s["t"][-1] for s in f["stretches"])
    sky = Sky(astro, f["lift_off_et"], end + 100)

    def place(s: dict, i: int) -> np.ndarray:
        r = np.array(s["path"][i], float)
        return sky.turn(FRAMES[s["world"]], s["t"][i]).T @ r if s["frame"] == "fixed" else r

    for a, b in zip(f["stretches"], f["stretches"][1:], strict=False):
        assert b["t"][0] >= a["t"][-1] - 0.02, (a["name"], b["name"])
        assert all(y >= x for x, y in zip(b["t"], b["t"][1:], strict=False)), b["name"]
        gap = b["t"][0] - a["t"][-1]
        pa, pb = place(a, -1), place(b, 0)
        if a["world"] != b["world"]:
            pa = pa + sky.relative(a["world"], b["world"], a["t"][-1])
        near = 30.0 + 1.2 * max(a["speed"][-1], b["speed"][0]) * (gap + 0.02)
        assert float(np.linalg.norm(pa - pb)) < max(near, 2e4 if "sun" in (a["world"], b["world"]) else 0), (a["name"], b["name"], float(np.linalg.norm(pa - pb)), gap)


def balanced(f: dict, isp: dict[str, float]) -> None:
    """The rocket equation holds for each entry of the ledger, and no tank gives more than it held."""
    for x in f["ledger"]:
        assert x["left_kg"] >= -0.5
        if x["part"] in isp:
            before, after = x["mass_kg"] + x["burnt_kg"], x["mass_kg"]
            assert x["speed_ms"] == pytest.approx(isp[x["part"]] * 9.80665 * math.log(before / after), rel=0.02), x["what"]


def test_a_load_reaches_orbit_and_too_much_does_not(astro):
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=15000)
    assert f["ok"] and 185e3 < f["orbit"]["low_m"] <= f["orbit"]["high_m"] < 205e3
    unbroken(astro, f)
    assert [d["part"] for d in f["climb"]["dropped"]] == [0, "fairing"] and all(d["lands"] for d in f["climb"]["dropped"])
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=45000)
    assert not f["ok"] and f["kind"] == "short" and "kg are missing" in f["why"]
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=400000)
    assert not f["ok"] and f["kind"] in ("short", "lift")


def test_a_failed_engine(astro):
    whole = fly(astro, rocket=rocket("falcon-9"), payload_kg=15000)
    f = fly(astro, rocket=rocket("falcon-9", fault={"stage": 0, "share": 0.3}), payload_kg=15000)
    assert f["ok"] and f["climb"]["margin_kg"] < whole["climb"]["margin_kg"] - 200
    assert any(e["kind"] == "engine out" for e in f["events"])
    f = fly(astro, rocket=rocket("falcon-9", fault={"stage": 1, "share": 0.5}), payload_kg=15000)
    assert not f["ok"] and f["kind"] == "fault" and f["climb"]["margin_ms"] < -1000 and not f["left"]
    assert f["climb"]["dropped"][-1]["all"] and f["climb"]["dropped"][-1]["lands"]


def test_two_flights_meet_in_orbit_and_the_crew_comes_home(astro):
    a = fly(astro, rocket=rocket("falcon-heavy"), orbit={"height_km": 460, "inclination": 33}, craft=[{"name": "Test article", "dry_kg": 16000, "propellant_kg": 2000, "thrust_n": 20000, "isp_s": 320}],
            steps=[{"do": "cast", "parts": ["Second stage"]}])
    assert a["ok"] and [p["name"] for p in a["left"][""]["parts"]] == ["Test article"]
    f = fly(astro, rocket=rocket("falcon-9"), orbit={"height_km": 250, "inclination": 33}, craft=DRAGON, waiting={"Article": a["left"][""]},
            steps=[{"do": "cast", "parts": ["Second stage"]}, {"do": "meet", "name": "Article"}, {"do": "rest", "hours": 24}, {"do": "split", "parts": ["Trunk", "Capsule"], "keep": "Article"},
                   {"do": "land", "site": {"world": "earth", "latitude": 29, "longitude": -79, "height": 0}}])
    assert f["ok"], f["why"]
    assert next(e for e in f["events"] if e["kind"] == "docked")["miss"] < 200
    assert f["marks"]["landing"]["miss_m"] < 500 and 7 < f["marks"]["landing"]["speed_ms"] < 10
    assert f["left"]["Article"]["orbit"]["low_m"] > 440e3
    unbroken(astro, f)
    balanced(f, {"Capsule": 300})


def test_to_the_moon_down_up_and_home(astro):
    f = fly(astro, rocket=rocket("saturn-v"), orbit={"height_km": 185}, craft=[*SHIP, *LANDER],
            steps=[{"do": "leave", "world": "moon", "days": 3, "height_km": 111, "site": SEA}, {"do": "stop", "height_km": 111}, {"do": "rest", "hours": 2},
                   {"do": "split", "parts": ["Descent stage", "Ascent stage"], "keep": "Command ship"}, {"do": "land", "site": SEA}, {"do": "rest", "hours": 21.6},
                   {"do": "up", "to": "Command ship"}, {"do": "cast", "parts": ["Ascent stage"]}, {"do": "home", "days": 2.6}])
    assert f["ok"], f["why"]
    unbroken(astro, f)
    balanced(f, {"Service module": 314.5, "Descent stage": 311, "Ascent stage": 311, "S-IVB with instrument unit": 424})
    speeds = {x["what"]: x["speed_ms"] for x in f["ledger"]}
    assert speeds["Leaving for the Moon"] == pytest.approx(3182, rel=0.02)  # Apollo 11: 3,182 m/s
    assert speeds["Landing on the Moon"] == pytest.approx(2065, rel=0.03)  # Apollo 11: 2,065 m/s
    assert speeds["Leaving the Moon for the Earth"] == pytest.approx(1002, rel=0.06)  # Apollo 11: 1,000 m/s
    assert f["marks"]["entry"]["slope_deg"] == pytest.approx(-6.48, abs=0.1)
    assert f["left"][""]["ground"] and [p["name"] for p in f["parts"]] == ["Command module"]


def test_round_the_moon_without_another_burn(astro):
    f = fly(astro, rocket=rocket("saturn-v"), orbit={"height_km": 185}, craft=copy.deepcopy(SHIP), steps=[{"do": "around", "height_km": 6500}])
    assert f["ok"], f["why"]
    assert f["marks"]["passing"]["closest_m"] == pytest.approx(6.5e6, abs=5e3)
    assert 4.0e8 < f["marks"]["passing"]["farthest_m"] < 4.2e8  # Artemis II: 406,771 km from the Earth
    assert f["marks"]["entry"]["speed_ms"] == pytest.approx(11000, abs=80) and f["marks"]["entry"]["slope_deg"] == pytest.approx(-6.48, abs=0.1)
    assert len(f["ledger"]) == 2
    unbroken(astro, f)


def test_straight_down_to_mars(astro):
    craft = [{"name": "Cruise stage", "dry_kg": 539, "propellant_kg": 70, "thrust_n": 400, "isp_s": 220}, {"name": "Lander", "dry_kg": 2920, "propellant_kg": 421, "thrust_n": 24000, "isp_s": 213, "least": 0.13, "shell": "cone", "diameter_m": 4.5}]
    f = fly(astro, rocket=rocket("falcon-heavy"), orbit={"height_km": 200, "inclination": 28.7}, craft=craft,
            steps=[{"do": "leave", "world": "mars", "days": 300, "site": JEZERO, "straight": True}, {"do": "land", "site": JEZERO}])
    assert f["ok"], f["why"]
    unbroken(astro, f)
    g = f["left"][""]["ground"]
    assert abs(g["latitude"] - 18.44) < 0.01 and abs(g["longitude"] - 77.45) < 0.01
    assert 9 < f["marks"]["entry"]["peak_g"] < 14  # Perseverance felt 10.7 g, arriving more slowly


def test_what_is_missing_is_said(astro):
    f = fly(astro, rocket=rocket("falcon-heavy"), craft=[*copy.deepcopy(DRAGON)], steps=[{"do": "leave", "world": "moon", "days": 3}, {"do": "stop", "height_km": 100}, {"do": "land", "site": SEA}])
    assert not f["ok"] and f["kind"] == "short" and "kg are missing" in f["why"] and f["steps_done"] == 1
    assert f["stretches"][-1]["world"] == "moon"  # everything flown until then is kept
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=100, steps=[{"do": "land", "site": JEZERO}])
    assert not f["ok"] and "is at the Earth" in f["why"]
