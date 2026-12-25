"""The way back of a first stage (D-97)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from cortexa.core.errors import CortexaError
from cortexa.flight import plan, recover
from cortexa.flight.ascent import Goal, Pad
from cortexa.flight.landing import layers
from cortexa.flight.recover import Fall, Plan, Way
from cortexa.industry.register import register
from cortexa.simulation.shelf import shelf

LC39A = Pad("earth", 28.60839, -80.60433, 3.0)
LZ2 = ("Landing Zone 2", Pad("earth", 28.48778, -80.54491, 3.0))
LZ1 = ("Landing Zone 1", Pad("earth", 28.48571, -80.54291, 3.0))


def rocket(id: str, load: float):
    return plan.rocket({"register": id, "entry": register().get(id)}, load, fairing=True)


def test_the_fast_sums_and_the_python_beside_them_agree():
    s = rocket("falcon-9", 1e4).stages[0]
    f = Fall("earth", s, 3.66, Way(), 3.0, layers("earth"))
    assert f.quick is not None, "run tools/build_swift.sh"
    slow = Fall("earth", s, 3.66, Way(), 3.0, layers("earth"))
    slow.quick = None
    c, z = math.cos(0.5) * 6433e3, math.sin(0.5) * 6433e3
    y = (c, 0.0, z, 900.0, -300.0, 500.0, 40e3)
    a, b = (x.burn(y, 0.0, 20.0, 3, 1.0, (0.6, 0.8, 0.0), None) for x in (f, slow))
    assert np.allclose(a[0], b[0], rtol=1e-12) and a[1] == pytest.approx(b[1])
    a, b = (x.down(y, 0.0, 2e3, None, press=1000.0) for x in (f, slow))
    assert np.allclose(a[0], b[0], rtol=1e-9) and a[1:] == pytest.approx(b[1:], rel=1e-9)
    low = (*a[0][:3], *(0.55 * x for x in a[0][3:6]), 28e3)
    a, b = (x.last(low, 0.0, None) for x in (f, slow))
    assert a[4] == pytest.approx(b[4], abs=1e-3) and np.allclose(a[0][:3], b[0][:3], atol=0.05) and a[0][6] == pytest.approx(b[0][6], abs=0.5)


@pytest.fixture(scope="module")
def crew():
    return recover.climb(rocket("falcon-9", 12500), LC39A, Goal(263e3, 51.63), [Plan(0, 3.66, "pad", Way(), (LZ2,))])


def test_the_stage_stands_at_its_landing_place(crew):
    c, v, (h,) = crew
    assert c.ok and h.out.ok and h.out.touch < 1.0
    end = np.array(h.states[-1][1][:3])
    assert np.linalg.norm(end - LZ2[1].place) < 25
    # it takes along what it burns, and nothing that would have to be braked as well
    assert v.stages[0].kept - rocket("falcon-9", 1).stages[0].kept == pytest.approx(h.out.used, rel=0.01)
    assert h.states[0][1][6] - h.states[-1][1][6] == pytest.approx(h.out.used, abs=60)
    t = [x[0] for x in h.states]
    assert all(b >= a for a, b in zip(t, t[1:], strict=False)) and len(t) < 900


def test_the_record_says_where_it_goes_and_how_it_points(crew):
    _, _, (h,) = crew
    d, events = recover.told(h, "First stage", "legs", 0)
    n = len(d["t"])
    assert n == len(d["path"]) == len(d["v"]) == len(d["nose"]) == len(d["height"]) == len(d["speed"])
    nose, up = np.array(d["nose"][-1]), np.array(d["path"][-1]) / np.linalg.norm(d["path"][-1])
    assert nose @ up > 0.999  # it stands upright
    burn = next(b for b in d["home"]["burns"] if b["what"] == "back")
    i = next(k for k, t in enumerate(d["t"]) if t > burn["from"] + 5)
    home = LZ2[1].place - np.array(d["path"][i])
    assert np.array(d["nose"][i]) @ home > 0  # its engines push it back towards the coast
    turn = [math.degrees(math.acos(min(1.0, float(np.array(a) @ np.array(b))))) / max(t1 - t0, 1e-3) for a, b, t0, t1 in zip(d["nose"], d["nose"][1:], d["t"], d["t"][1:], strict=False) if t1 - t0 > 0.05]
    assert max(turn) < 18.5
    assert [e["kind"] for e in events].count("home") == 1 and "Landing Zone 2" in events[-1]["what"]


def test_to_a_ship_it_costs_less_than_back_to_land(crew):
    c, _, (h,) = recover.climb(rocket("falcon-9", 12500), LC39A, Goal(263e3, 51.63), [Plan(0, 3.66, "sea", Way())])
    assert h.out.ok and "back" not in h.out.parts and h.out.used < 0.6 * crew[2][0].out.used and c.margin_kg > crew[0].margin_kg + 1000


def test_two_boosters_land_side_by_side_and_the_middle_on_a_ship():
    c, _, homes = recover.climb(rocket("falcon-heavy", 25000), LC39A, Goal(300e3, 28.6), [Plan(0, 3.66, "pad", Way(), (LZ1, LZ2)), Plan(1, 3.66, "sea", Way())])
    assert c.ok and [h.place for h in homes] == ["Landing Zone 1", "Landing Zone 2", ""] and all(h.out.ok for h in homes)
    a, b = (np.array(h.states[-1][1][:3]) for h in homes[:2])
    assert np.linalg.norm(a - b) == pytest.approx(302, abs=30)


def test_the_booster_of_starship_comes_back_to_its_tower():
    way = Way(back=13, brake=0, land=5, first=13)
    c, _, (h,) = recover.climb(rocket("starship-v3", 60000), Pad("earth", 25.9968, -97.1581, 3.0), Goal(300e3, 26.5), [Plan(0, 9.0, "pad", way, (("the tower", Pad("earth", 25.9968, -97.1581, 20.0)),))])
    assert c.ok and h.out.ok and "brake" not in h.out.parts and h.out.touch < 1.0


def test_what_the_register_says_about_returns_can_be_flown():
    s = {r["id"]: r for r in shelf()["rockets"]}
    assert s["falcon-9"]["back"][0]["to"] == ["pad", "sea"] and s["starship-v3"]["back"][0]["by"] == "tower" and not s["ariane-64"]["back"]
    for e in register().entries.values():
        for x in e.get("return") or []:
            assert not e["stages"][x["stage"]]["propellants"] == "solid" and x["stage"] < len(e["stages"]) - 1
            assert max(x["back"], x["brake"], x["land"], x.get("first", 0)) <= e["stages"][x["stage"]]["engines"]


def test_what_cannot_come_back_is_refused():
    v = rocket("ariane-64", 1e4)
    with pytest.raises(CortexaError, match="solid motor"):
        plan.returning(v, [{"stage": 0, "to": "sea", "wide": 3.4}], LC39A)
    with pytest.raises(CortexaError, match="below the last"):
        plan.returning(v, [{"stage": len(v.stages) - 1, "to": "sea", "wide": 5.4}], LC39A)
    with pytest.raises(CortexaError, match="Earth only"):
        plan.returning(rocket("falcon-9", 1), [{"stage": 0, "to": "sea", "wide": 3.66}], Pad("moon", 0, 0, 0))


def test_a_heavy_and_fast_stage_of_ones_own_finds_its_way():
    """Thirty tonnes empty, let go at twice the speed of a Falcon 9: one engine is too weak to land it, and the first guesses lie far off."""
    facts = {"core_m": 3.7, "diameter_m": 3.7, "fairing_kg": 1505, "stages": [
        {"name": "Boosters", "drops": "boosters", "each": 2, "engines": 2, "engine": None, "held_back": 0.78, "dry_kg": 29900, "propellant_kg": 495600, "thrust_vac_n": 12278140, "thrust_sea_n": 11042485, "isp_vac_s": 290.5, "pause_s": 0},
        {"name": "Stage 1", "engines": 9, "engine": {}, "dry_kg": 30335, "propellant_kg": 144400, "thrust_vac_n": 7992929, "thrust_sea_n": 7206297, "isp_vac_s": 311},
        {"name": "Stage 2", "engines": 1, "engine": {}, "dry_kg": 8634, "propellant_kg": 92000, "thrust_vac_n": 947690, "thrust_sea_n": 153111, "isp_vac_s": 342.2}]}
    v = plan.works(facts, 2000, "Own")
    core = v.stages[1]
    assert recover.usual(core).land == 1
    for to, places in (("sea", ()), ("pad", (LZ2,))):
        c, _, (h,) = recover.climb(v, LC39A, Goal(300e3, 28.6), [Plan(1, 3.7, to, recover.usual(core), places)])
        assert c.ok and h.out.ok and h.out.press < 66e3, (to, h.out)
        assert next(b for b in h.out.burns if b[0] == "land")[3] == 3
