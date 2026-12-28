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
from cortexa.flight import gates, plan
from cortexa.flight.meet import lap
from cortexa.flight.plan import rocket as make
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
            assert x["speed_ms"] == pytest.approx(x.get("isp_s", isp[x["part"]]) * 9.80665 * math.log(before / after), rel=0.02, abs=0.12), x["what"]


def test_a_load_reaches_orbit_and_too_much_does_not(astro):
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=15000)
    assert f["ok"] and 185e3 < f["orbit"]["low_m"] <= f["orbit"]["high_m"] < 205e3
    unbroken(astro, f)
    assert [d["part"] for d in f["climb"]["dropped"]] == [0, "fairing"] and all(d["lands"] for d in f["climb"]["dropped"])
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=40000)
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


# -- craft that stand in orbit already, and what programmes ask of them (D-87) ----------------------------------------------------------------

def low_moon(parts: list[dict], height: float = 100e3) -> dict:
    """In a round orbit above the equator of the Moon."""
    r = 1737.4e3 + height
    return {"world": "moon", "parts": parts, "fixed": [r, 0, 0, 0, math.sqrt(4902.8e9 / r) - 2.6617e-6 * r, 0]}


SHIP_LANDER = {"name": "Starship lander", "dry_kg": 150800.0, "propellant_kg": 1600000.0, "thrust_n": 15828000.0, "isp_s": 366.0, "least": 0.02}
DEPOT = {"world": "earth", "parts": [SHIP_LANDER], "fixed": [246941.09, -5897995.74, -3109845.11, 7228.277, 707.219, -760.350]}


def event(f: dict, kind: str) -> dict:
    return next(e for e in f["events"] if e["kind"] == kind)


def told(f: dict, begins: str, before: str) -> float:
    """The speed that an event names, m/s."""
    what = next(e["what"] for e in f["events"] if e["what"].startswith(begins))
    return float(what.split(before)[1].split(" m/s")[0].replace(",", ""))


def test_a_craft_in_orbit_waits_until_the_moon_crosses_its_plane(astro):
    """The push out of a low orbit costs 3,050 to 3,200 m/s when it follows the flight, as on every real way to the Moon.
    To turn the plane by 16° at the same time would cost a third more."""
    f = fly(astro, resume=DEPOT, pad=None, steps=[{"do": "leave", "world": "moon", "days": 4, "height_km": 100}])
    assert f["ok"], f["why"]
    waits = event(f, "waits")
    assert waits["beside"] > 10 and 1 < waits["days"] < 12
    assert 3050 < told(f, "Leaving for the Moon", "changes the speed by ") < 3200
    unbroken(astro, f)


def test_a_very_strong_engine_lands_as_cheaply_as_a_weak_one(astro):
    """The plan of Apollo 11 allowed about 2,000 m/s for the braking and the landing. A stronger engine loses no more against gravity."""
    spent = {}
    for name, part in (("strong", SHIP_LANDER | {"propellant_kg": 900000.0}), ("weak", LANDER[0] | {"dry_kg": 6855})):
        f = fly(astro, resume=low_moon([part]), pad=None, steps=[{"do": "land", "site": {"world": "moon", "latitude": 0.0, "longitude": 60.0, "height": 0}}])
        assert f["ok"], f["why"]
        spent[name] = told(f, "Landing on the Moon", "takes away ")
    assert 1800 < spent["strong"] < 2150 and spent["strong"] < spent["weak"] + 100, spent


def test_a_landing_shared_by_two_stages(astro):
    """The propulsion module of Lanyue brakes until it is empty and falls away; the lunar module lands."""
    parts = [{"name": "Propulsion module", "dry_kg": 1850, "propellant_kg": 9000, "thrust_n": 60000, "isp_s": 315}, {"name": "Lunar module", "dry_kg": 4200, "propellant_kg": 6000, "thrust_n": 30000, "isp_s": 313}]
    f = fly(astro, resume=low_moon(parts), pad=None, steps=[{"do": "land", "site": {"world": "moon", "latitude": 0.0, "longitude": 60.0, "height": 0}}])
    assert f["ok"], f["why"]
    said = " ".join(e["what"] for e in f["events"])
    assert "until it is empty" in said and "Lunar module goes on" in said and "Touchdown" in said
    down = f["left"][""]
    assert [p["name"] for p in down["parts"]] == ["Lunar module"] and down["ground"]


def test_transfer_stages_burn_one_after_another(astro):
    """No stage can send the craft to the Moon alone. Each runs until it is empty, and none is thrown away full."""
    stage = {"dry_kg": 5000, "propellant_kg": 40000, "thrust_n": 133447, "isp_s": 460}
    parts = [{**stage, "name": f"Transfer stage {n}"} for n in (1, 2, 3)] + [{"name": "Lander", "dry_kg": 16000, "propellant_kg": 28500, "thrust_n": 133447, "isp_s": 460}]
    f = fly(astro, resume={**DEPOT, "parts": parts}, pad=None, steps=[{"do": "leave", "world": "moon", "days": 4, "height_km": 100}, {"do": "stop", "height_km": 100}])
    assert f["ok"], f["why"]
    burns = [e["part"] for e in f["events"] if e["kind"] == "burn"]
    assert burns[:3] == ["Transfer stage 1", "Transfer stage 2", "Transfer stage 3"]
    assert all("it is empty" in e["what"] for e in f["events"] if e["kind"] == "drop")
    spent = sum(x["burnt_kg"] for x in f["ledger"])
    left = f["left"][""]
    assert sum(p["propellant_kg"] for p in left["parts"]) + spent == pytest.approx(148500, abs=5) and [p["name"] for p in left["parts"]] == ["Transfer stage 3", "Lander"]


def test_a_lander_alone_with_too_little_propellant_is_refused_in_words(astro):
    alone = {"name": "Lander", "dry_kg": 16000, "propellant_kg": 8000, "thrust_n": 133447, "isp_s": 460}
    f = fly(astro, resume=low_moon([alone]), pad=None, steps=[{"do": "land", "site": {"world": "moon", "latitude": 0.0, "longitude": 60.0, "height": 0}}])
    assert not f["ok"] and "are missing" in f["why"], f["why"]


def test_two_craft_meet_in_a_stretched_orbit_around_the_moon(astro):
    """The second one is launched on the day on which its way leads into the plane of the first, with the lowest point on the same side."""
    ship = {"name": "Ship", "dry_kg": 9000, "propellant_kg": 12000, "thrust_n": 60000, "isp_s": 320}
    there = {"height_km": 100, "high_km": 8000}
    ahead = fly(astro, craft=[ship], rocket=rocket("saturn-v"), steps=[{"do": "leave", "world": "moon", "days": 4, **there}, {"do": "stop", **there}])
    assert ahead["ok"], ahead["why"]
    first = {k: ahead["left"][""][k] for k in ("world", "parts", "fixed")}
    f = fly(astro, craft=[{**ship, "name": "Second"}], rocket=rocket("saturn-v"), waiting={"First": first},
            steps=[{"do": "leave", "world": "moon", "days": 4, **there, "to": "First"}, {"do": "stop", **there}, {"do": "meet", "name": "First", "patience_h": 72}])
    assert f["ok"], f["why"]
    assert event(f, "docked")["miss"] < 500
    assert sum(b["speed_ms"] for b in f["ledger"] if b["what"].startswith(("Setting out", "Matching"))) < 160  # an orbit that does not fit would cost many hundred


def test_propellant_passed_on_is_neither_lost_nor_made(astro):
    a = {"name": "Tanker", "dry_kg": 100000, "propellant_kg": 150000, "thrust_n": 2e6, "isp_s": 370, "tank_kg": 1200000}
    b = {"name": "Depot", "dry_kg": 100000, "propellant_kg": 20000, "thrust_n": 2e6, "isp_s": 370, "tank_kg": 1200000}

    def pass_on(**more) -> dict:
        return fly(astro, resume={**DEPOT, "parts": [b, a]}, pad=None, steps=[{"do": "fill", "parts": ["Tanker"], "into": "Depot", "keep_kg": 30000, **more}])

    f = pass_on()
    assert f["ok"], f["why"]
    left = {p["name"]: p["propellant_kg"] for p in f["left"][""]["parts"]}
    assert event(f, "filled")["kg"] == pytest.approx(120000) and left["Tanker"] == pytest.approx(30000) and left["Depot"] == pytest.approx(140000)
    assert event(pass_on(times=5), "filled")["kg"] == pytest.approx(600000)  # five equal tankers, of which one is flown
    assert event(pass_on(times=60), "filled")["kg"] == pytest.approx(1180000)  # never more than fits


def test_the_heading_to_the_station_is_the_real_one(astro):
    """Rockets to the station leave Florida on about 45° over the ground; seen from there, with the turning of the Earth, a little further north."""
    f = fly(astro, rocket=rocket("falcon-9"), payload_kg=12000, orbit={"height_km": 200, "inclination": 51.6})
    assert f["ok"], f["why"]
    assert gates.heading(next(s for s in f["stretches"] if s["kind"] == "climb")) == pytest.approx(43.5, abs=2.5)
    assert f["climb"]["inclination_deg"] == pytest.approx(51.6, abs=0.1)


def test_a_solid_booster_pushes_hardest_at_lift_off():
    """The S200 of the LVM3: 5,150 kN at its peak. Its burn and its whole push stay as published."""
    s = next(s for s in make(rocket("lvm3"), 5000, fairing=True).stages if s.role == "booster")
    assert s.peak > 1.2
    n = 4000
    left, took, burn = s.usable, 0.0, s.thrust / (s.isp * 9.80665)
    for _ in range(n):  # as much is burnt as it pushes
        took += s.usable / n / (burn * s.push(left - s.usable / n / 2))
        left -= s.usable / n
    assert s.push(s.usable) == pytest.approx(s.peak) and s.push(0.0) < 1 < s.peak
    assert took == pytest.approx(s.usable / burn, rel=0.02)


def test_the_time_until_two_craft_stand_alike():
    g = 398600.4418e9

    def ring(h: float) -> np.ndarray:
        r = 6378.1e3 + h
        return np.array([r, 0, 0, 0, math.sqrt(g / r), 0])

    slow, fast = (2 * math.pi * math.sqrt((6378.1e3 + h) ** 3 / g) for h in (400e3, 200e3))
    assert lap(g, ring(200e3), ring(400e3)) == pytest.approx(1 / (1 / fast - 1 / slow), rel=0.01)


def test_a_starship_comes_home_on_its_belly(astro):
    tower = {"world": "earth", "latitude": 28.6083, "longitude": -80.6008, "height": 3, "name": "Starship pad"}
    f = fly(astro, rocket=rocket("starship-v3", ship={"name": "Ship", "look": "service"}, keep={"0": 330000}), pad=tower, payload_kg=40000, fairing=False, orbit={"height_km": 300},
            steps=[{"do": "cast", "parts": ["Cargo"]}, {"do": "rest", "hours": 20}, {"do": "land", "site": tower}])
    assert f["ok"], f["why"]
    unbroken(astro, f)
    assert 1.2 < f["marks"]["entry"]["peak_g"] < 2.2 and f["marks"]["entry"]["miss_m"] < 300
    burn = next(x for x in f["ledger"] if x["what"] == "The landing burn")
    assert 15 < burn["seconds"] < 30 and 250 < burn["speed_ms"] < 500  # flights 4 to 13: 17 to 27 s
    entry = next(s for s in f["stretches"] if s["kind"] == "entry")
    path, nose = np.array(entry["path"]), np.array(entry["nose"])
    up = path / np.linalg.norm(path, axis=1)[:, None]
    assert abs(float(nose[-1] @ up[-1])) < 0.1  # it lies level when it reaches a thousand metres
