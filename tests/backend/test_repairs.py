"""Errors that a search on 28 December 2026 found in releases 2.23 and 2.24 (D-123). Each was reproduced first, and each stays repaired."""

from __future__ import annotations

import copy
import json
import math

import numpy as np
import pytest
from cortexa.astro import frozen
from cortexa.core.errors import CortexaError
from cortexa.faults import afar, reference, rule, service
from cortexa.fleet import days
from cortexa.flight import bearing, hearing, plan, space, wind
from cortexa.orbit import risk

from tests.backend.test_faults import fly as launch
from tests.backend.test_faults import world  # noqa: F401
from tests.backend.test_voyage import JEZERO, PAD, SEA, SHIP, astro, rocket  # noqa: F401


def fly(astro, **p) -> dict:  # noqa: F811
    return plan.fly(astro, astro.et(frozen.ARRANGEMENT), {"pad": PAD, "orbit": {"height_km": 185}, **copy.deepcopy(p)})


def ill(cause: str, step: int, at: float = 0.4) -> dict:
    return {"cause": cause, "stage": 0, "step": step, "at": at, "size": 1.0}


@pytest.mark.parametrize("cause", ["restart", "overrun"])
def test_a_failure_on_the_way_home_ends_the_flight_at_once(astro, cause):  # noqa: F811
    f = fly(astro, rocket=rocket("saturn-v"), craft=SHIP, steps=[{"do": "halo"}, {"do": "home"}], ill=ill(cause, 1))
    assert not f["ok"] and f["kind"] in ("fault", "crashed", "dead"), f["why"]
    burns = [x for x in f["ledger"] if x["what"].startswith("Leaving the halo")]
    assert len(burns) <= 2 and sum(e["kind"] == "fault" for e in f["events"]) == 1  # the overrun is entered beside the burn itself
    if f["left"]:
        assert not f["left"][""].get("halo")  # it is no longer there


def test_a_craft_taken_up_again_in_the_halo_orbit(astro):  # noqa: F811
    lander = {"name": "Lander", "dry_kg": 3000, "propellant_kg": 9000, "thrust_n": 45040, "isp_s": 340}
    f = fly(astro, rocket=rocket("saturn-v"), craft=[*SHIP, lander], steps=[{"do": "halo"}, {"do": "split", "parts": ["Lander"], "keep": "Ship"}])
    assert f["ok"], f["why"]
    g = fly(astro, resume=f["left"][""], pad=None, steps=[{"do": "lower", "height_km": 100, "site": SEA}, {"do": "land", "site": SEA}])
    assert g["ok"], g["why"]


def test_what_a_step_does_depends_on_the_world_it_is_in():
    steps = [{"do": "halo"}, {"do": "lower"}, {"do": "land"}]
    assert "land_moon" in afar.phases(steps, {""}, "earth")[2] and "entry" not in afar.phases(steps, {""}, "earth")[2]
    parts = [{"name": "X", "shell": "cone"}]
    straight = [{"do": "leave", "world": "mars"}, {"do": "land"}]
    assert afar.where(afar.CAUSES["overrun"], straight, parts, "earth") == [0]  # the ground ends the last burn on Mars
    assert afar.where(afar.CAUSES["spark"], straight, parts, "earth") == [0, 1]


def test_the_ship_fails_as_a_ship_and_not_as_its_load():
    from cortexa.industry.register import register
    parts, w = service.craft_of({"rocket": {"entry": register().get("starship-v3"), "ship": {"name": "Ship"}}, "craft": [{"name": "Satellites", "dry_kg": 48000}], "pad": {"world": "earth"}})
    assert afar.type_of(parts)[0] == "craft:starship-v3-ship"
    row = afar.stage([{"do": "cast", "parts": ["Satellites"]}, {"do": "land"}], parts, w)
    assert row and "entry" in row["does"]
    assert afar.stage([{"do": "land"}], service.craft_of({"rocket": {"entry": register().get("starship-v3"), "ship": {"name": "Ship"}}, "craft": []})[0], w)


def test_where_a_craft_goes_that_the_moon_did_not_catch(astro):  # noqa: F811
    f = fly(astro, rocket=rocket("saturn-v"), craft=SHIP, steps=[{"do": "leave", "world": "moon", "days": 3, "height_km": 111, "site": SEA}, {"do": "stop", "height_km": 111}], ill=ill("spark", 1))
    assert "around the Earth" in f["why"] and "Sun" not in f["why"]


def test_an_orbit_round_the_earth_is_round():
    """The bulge pulls harder over the equator. Circular speed there: that of a round Earth times 1 + 0.75 J2 (R/r)²."""
    r = 6378137.0 + 300e3
    v = math.sqrt(3.986004418e14 / r)
    pole = np.array([0.0, 0.0, 1.0])
    naive = space.around("earth", np.array([r, 0, 0]), np.array([0, v, 0]), pole)
    true = space.around("earth", np.array([r, 0, 0]), np.array([0, v * (1 + 0.75 * 1.08263e-3 * (6378137 / r) ** 2), 0]), pole)
    assert np.ptp(naive) > 15e3 and np.ptp(true) < 400


@pytest.mark.parametrize(("name", "lat", "lon"), [("ariane-64", 5.26, -52.79), ("falcon-9", 28.56, -80.58)])
def test_a_rocket_reaches_the_height_that_was_ordered(astro, name, lat, lon):  # noqa: F811
    f = fly(astro, rocket=rocket(name), pad={"world": "earth", "latitude": lat, "longitude": lon, "height": 5, "name": "x"}, orbit={"height_km": 300}, payload_kg=4000, steps=[{"do": "rest", "hours": 2}])
    assert f["ok"], f["why"]
    way = np.linalg.norm(np.array(f["stretches"][-1]["path"]), axis=1) - 6378137.0
    assert way.min() > 285e3 and way.max() < 315e3
    o = f["left"][""]["orbit"]
    assert o["low_m"] == pytest.approx(way.min(), abs=3e3) and o["high_m"] == pytest.approx(way.max(), abs=3e3)  # what is said is what is flown


def test_outside_there_is_no_air_on_the_moon():
    seen = {}

    class C:
        table = type("T", (), {"events": []})()
        series = {"t": np.arange(5.0), "mass": np.full(5, 1e5), "g": np.ones(5), "q": np.zeros(5), "height": np.zeros(5)}

    v = plan.rocket(rocket("falcon-9"), 1000.0, fairing=False)
    w = {"r_m": 1.8, "skin_mm": 4.0, "bears_n_m": 1e6, "bar": 3.0, "density": 1000.0, "length_m": 20.0, "yield_pa": 4e8, "by": "weight"}
    for place in ("earth", "moon"):
        seen[place] = bearing.bears(C, v, [w, w], 50.0, place)[0]["bursting"]
    assert seen["moon"] > seen["earth"] * 1.1


def test_a_constellation_does_not_dodge_itself():
    for name, km, *_ in risk.SHELLS:
        assert risk.others(name, km) >= float(risk.loose(np.array(float(km)))) * 0.95
    assert risk.others("OneWeb", 1200) < 0.4 * float(risk.background(np.array(1200.0)))


def sound(k: str) -> bool:
    return not rule.build(k, "falcon-9", 0, reference.STAGES, record=(600.0, 598.0))["wrong"]


def test_only_what_really_failed_stands_still(world, monkeypatch):  # noqa: F811
    s, c, project = world
    monkeypatch.setenv("CORTEXA_BUILT", "1")

    def later() -> None:  # the pad and the booster need their days
        with s.db.begin() as tx:
            days.go(tx, days.now(tx) + 60)

    later()
    parts = [{"name": "Hopper", "dry_kg": 1500, "propellant_kg": 1500, "thrust_n": 4000, "isp_s": 320, "diameter_m": 2.5, "look": "probe"}]
    steps = [{"do": "raise", "height_km": 500}]
    plain = dict(rocket={"register": "falcon-9"}, craft=parts, steps=steps, payload_kg=None, orbit={"height_km": 300})
    file = lambda e, name: json.loads(s.store.read(e["files"][name]))  # noqa: E731

    # a failure that the owner chose: no inquiry, neither of the craft nor of the rocket, and it can be repeated as it was
    key = next(f"q{i}" for i in range(60000) if (w := rule.build(f"q{i}", "falcon-9", 0, reference.STAGES, record=(600.0, 598.0))["wrong"]) and w["cause"] in ("feed", "nozzle", "contact") and w["stage"] == 1)
    asked = lambda: [q for q in c.get("/api/faults").json()["inquiries"] if q["grounds"]]  # noqa: E731
    e = launch(s, project, key, "falcon-9", **plain, ill={"cause": "blocked"})
    assert e["outcome"] != "within_limits" and file(e, "plan.json")["ill"]["cause"] == "blocked" and "made" not in file(e, "plan.json")["rocket"]
    assert not asked()
    later()

    # a refused flight gives nothing hidden away
    key = next(f"r{i}" for i in range(90000) if sound(f"r{i}") and (w := afar.build(f"r{i}", "craft:Cabin", 0, steps, [{**parts[0], "name": "Cabin"}], "earth")["wrong"]) and w["cause"] == "blocked")
    e = launch(s, project, key, "falcon-9", **{**plain, "craft": [{**parts[0], "name": "Cabin"}]}, crew=2)
    assert e["outcome"] == "not_allowed" and "ill" not in file(e, "plan.json") and not [x for x in file(e, "flight.json")["events"] if x["kind"] == "fault"]

    # what already flies may go on after its kind has been grounded
    key = next(f"s{i}" for i in range(90000) if sound(f"s{i}") and (w := afar.build(f"s{i}", "craft:Hopper", 0, steps, parts, "earth")["wrong"]) and w["cause"] == "restart")
    later()
    e = launch(s, project, key, "falcon-9", **plain)
    assert [q["type"] for q in asked()] == ["craft:Hopper"] and e["metrics"]["left"]
    later()
    with pytest.raises(CortexaError, match="stands still"):
        launch(s, project, key, "falcon-9", **plain)
    e = launch(s, project, "calm", "falcon-9", rocket=None, pad=None, orbit=None, payload_kg=None, resume=f"{e['id']}.0", steps=[{"do": "rest", "hours": 1}])
    assert e["outcome"] == "within_limits"


def test_the_sound_follows_the_wind_of_the_chosen_day(world):  # noqa: F811
    s, _, project = world
    e = launch(s, project, "none", "falcon-9", rocket={"register": "falcon-9"}, payload_kg=5000, steps=[], orbit={"height_km": 300}, wind="strongest", trial=True)
    f = json.loads(s.store.read(e["files"]["flight.json"]))
    site, hz = e["lock"]["wind"]["site"], f["sound"]["climb"][0]["hz"]
    assert f["sound"]["far"]["horizon"] == hearing.tables(hz, wind.day(site, "strongest"))["horizon"] != hearing.tables(hz, wind.usual(site))["horizon"]
