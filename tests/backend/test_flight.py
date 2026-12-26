"""Rockets of the owner's own make with the flight core: sensible differences between places, honest failures (A14, A23)."""

from __future__ import annotations

import math

import pytest

from cortexa.core import geo
from cortexa.flight import decay
from cortexa.flight import plan as flight_plan
from cortexa.flight.ascent import MOST_Q, SHAPE, Goal, Pad, climb, gentle, outside
from cortexa.flight.landing import spot
from cortexa.flight.plan import rocket
from cortexa.flight.vehicle import G0, from_register, timetable
from cortexa.geometry import recipe
from cortexa.geometry.designs import Designs
from cortexa.industry.register import register
from cortexa.rocketry import rockets
from cortexa.simulation import verify

LOW = {"earth": 200e3, "moon": 60e3, "mars": 250e3}


def launch(world: str, lat: float, load: float, key: str = "two-stage-rocket", **more):
    facts = recipe.facts(Designs.hangar_item(key)["recipe"])
    v = rocket({"facts": facts, "name": key, **more}, load, fairing=world == "earth")
    return climb(v, Pad(world, lat, 0.0, 0.0), Goal(LOW[world]), again=True)


def test_every_textbook_example_is_reproduced():
    bad = [r for r in verify.run() if not r["ok"]]
    assert not bad


def test_the_equator_helps_and_the_pole_does_not():
    margins = [launch("earth", lat, 5000).margin_ms for lat in (0.5, 45, 80)]
    assert margins == sorted(margins, reverse=True) and margins[-1] > 0
    # the ground moves at 465 m/s at the equator and at 81 m/s at 80 degrees
    assert 340 < margins[0] - margins[-1] < 520


def test_the_same_inputs_give_the_same_flight():
    a, b = launch("earth", 28.6, 5000), launch("earth", 28.6, 5000)
    assert a.margin_ms == b.margin_ms and a.mass == b.mass


def test_too_much_cargo_falls_short_and_far_too_much_does_not_rise():
    short, heavy = launch("earth", 28.6, 30000), launch("earth", 28.6, 900000)
    assert not short.ok and short.kind == "short" and "kg" in short.why
    assert not heavy.ok and heavy.kind == "lift"


def test_a_liquid_rocket_slows_its_engines_when_the_air_presses_too_hard():
    """Falcon Heavy at full thrust would meet 61 kPa; the ground rule for new rockets is 38 kPa."""
    e = register().get("falcon-heavy")
    v = rocket({"entry": e}, 40000, fairing=True)
    pad, goal = Pad("earth", 28.6, -80.6, 3.0), Goal(300e3)
    free, held = climb(v, pad, goal), gentle(v, pad, goal)
    assert free.peak_q > 50e3 and held.peak_q <= 1.02 * MOST_Q
    assert held.throttled and 0.2 <= held.throttled[2] < 0.7 and held.ok


def test_the_losses_of_a_climb_add_up():
    c = launch("earth", 28.6, 5000)
    spent = sum(c.losses[k] for k in ("gravity", "drag", "steering", "pressure", "ground"))
    assert c.losses["ideal"] - spent == pytest.approx(c.losses["speed"], abs=12)


def test_the_air_brings_low_orbits_down():
    days = [decay.lifetime(h * 1e3, h * 1e3, 100) for h in (170, 200, 300, 400, 500)]
    assert days[0] == 0 and days[1] < 1 and 10 < days[2] < 30 and 100 < days[3] < 400 and days[4] > 1000
    # the printed example of the source: 300 km, 100 kg, effective surface 1 m², quiet Sun: 46 days
    assert decay.lifetime(300e3, 300e3, 200, [(70, 0)]) == pytest.approx(46, abs=4)
    # a stretched orbit loses its height at the highest point first and lives longer than the round one at its lowest
    assert decay.lifetime(300e3, 900e3, 100) > 5 * days[2]
    up = decay.stays({"low_m": 700e3, "high_m": 700e3}, [{"dry_kg": 500, "diameter_m": 2}])
    assert up["least"] and decay.words(up).startswith("more than")


@pytest.mark.parametrize(("world", "lat", "lon"), [("earth", 28.6, -80.6), ("mars", 18.38, 77.58), ("mars", -60, 10), ("moon", -85, 31)])
def test_a_place_of_a_flight_is_the_place_on_the_map(world, lat, lon):
    """On Mars the two meanings of latitude lie up to 20 km apart (D-61)."""
    p = Pad(world, lat, lon, 1200.0)
    assert p.place == pytest.approx(geo.place(world, *SHAPE[world], lat, lon, 1200.0), abs=0.01)
    assert spot(world, p.place) == pytest.approx((lat, lon), abs=2e-3)
    assert float(p.up @ p.place) / math.hypot(*p.place) > 0.9999


@pytest.mark.parametrize("kind", ["solid", "liquid"])
def test_the_core_of_an_own_rocket_burns_on_when_its_boosters_go(kind):
    s = rockets.start()
    s["boosters"] = {"kind": kind, "count": 2, "propellant_kg": 130e3, "diameter": 2.0 if kind == "solid" else 3.0, "engine": s["stages"][0]["engine"] if kind == "liquid" else None, "engines": 4}
    f = rockets.work_out(s)
    v = rocket({"facts": rockets.facts(s, f), "name": "Own"}, 5000.0, fairing=True)
    b, core = v.stages[:2]
    given = f["boosters"]
    assert (b.role, b.count, core.role, b.solid) == ("booster", 2, "core", kind == "solid")
    for mine, theirs in ((b.thrust, given["thrust_vac_n"]), (b.isp, given["isp_vac_s"]), (b.dry, given["dry_kg"]), (b.propellant, 130e3), (core.propellant, f["stages"][0]["propellant_kg"])):
        assert mine == pytest.approx(theirs, rel=1e-6)
    assert v.mass == pytest.approx(f["liftoff_kg"] - f["payload_kg"] + 5000)
    t = timetable(v)
    off = next(e for e in t.events if e["kind"] == "boosters off")
    assert off["t"] == pytest.approx(130e3 / (given["thrust_vac_n"] / (given["isp_vac_s"] * G0)), rel=0.01)
    after = t.thrust[(t.at > off["t"] + 0.5) & (t.at < off["t"] + 8)]
    assert len(after) and after.min() > 0.3 * core.thrust


@pytest.mark.parametrize("key", ["two-stage-rocket", "cargo-lander", "space-tug"])
def test_flying_things_have_engine_figures(key):
    f = recipe.facts(Designs.hangar_item(key)["recipe"])
    assert f["stages"] and all(s["isp_vac_s"] > 100 for s in f["stages"])


@pytest.mark.parametrize(("world", "key", "load"), [("moon", "cargo-lander", 500), ("mars", "two-stage-rocket", 2000), ("moon", "two-stage-rocket", 20000)])
def test_the_moon_and_mars_are_easier_to_leave(world, key, load):
    c = launch(world, 0.67, load, key)
    assert c.ok, c.why
    gm, r = {"moon": (4.9028e12, 1737.4e3), "mars": (4.282837e13, 3396.19e3)}[world]
    orbit = math.sqrt(gm / (r + LOW[world]))
    assert orbit * 0.93 < c.losses["ideal"] + c.second < orbit * 1.45  # the speed of the orbit, and what weight, air and steering take
    assert bool(c.note) == (key == "two-stage-rocket")  # made for the Earth: it flies with less propellant and less thrust, and says so


# -- the turn during the climb (D-104) --------------------------------------------------------------------------------------------------------

def _from_the_cape(inclination: float, lanes: tuple[tuple[float, float], ...] = ((35.0, 120.0),), **k):
    v = from_register(register().get("falcon-9"), {b["id"]: b for b in register().entries.values() if b["kind"] == "engine"}, 8000.0)
    return climb(v, Pad("earth", 28.608, -80.604, 3.0, lanes=lanes), Goal(300e3, inclination, **k))


def test_a_rocket_turns_where_it_may_not_leave_straight():
    straight, turned = _from_the_cape(70, ()), _from_the_cape(70)
    assert straight.ok and turned.ok and turned.inclination == pytest.approx(70, abs=0.05)
    assert math.degrees(turned.x[1]) == pytest.approx(35, abs=0.1) and math.degrees(turned.x[8]) < -15  # along the edge, then to the left
    assert 500 < straight.margin_kg - turned.margin_kg < 4000  # it costs payload
    # an orbit that lies within the directions is reached as before
    assert _from_the_cape(51.6).margin_kg == pytest.approx(_from_the_cape(51.6, ()).margin_kg, abs=1)


def test_the_smaller_turn_is_taken():
    japan = Pad("earth", 30.4, 130.97, 30.0, lanes=((90.0, 105.5),))
    assert flight_plan.southward(japan, 400e3, 51.6)  # as H3 flight 7 left with HTV-X
    assert not flight_plan.southward(Pad("earth", 5.24, -52.77, 0.0, lanes=((349.5, 93.5),)), 400e3, 51.6)
    assert outside(((349.5, 93.5),), 355.0)[0] < 0 and outside(((349.5, 93.5),), 180.0)[0] == pytest.approx(86.5)
