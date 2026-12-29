"""Mars with people: landings beside real ones, the ways between the planets, plans and journeys (D-128)."""

from __future__ import annotations

import json
from dataclasses import replace
from math import isinf

import pytest
from conftest import needs_data

from cortexa.astro.frozen import EARTH_DAY
from cortexa.core.errors import CortexaError
from cortexa.expedition import entry, people, plan, reference, run, travel
from cortexa.expedition.service import Expeditions


def test_landings_come_out_as_measured_and_as_nasa_studied():
    c = {x.id: x for x in reference.in_the_air()}
    assert {i for i, x in c.items() if not x.agrees} == set()
    assert c["ascent-5"].calculated == pytest.approx(48.9, abs=3)


def test_who_flies_with_mars_is_pressed_less_and_steering_saves_propellant():
    east, west = (entry.Air(0.0, 0.0, -2000.0, 45.0, 12.0, east=e) for e in (1.0, -1.0))
    c = entry.Craft(49000.0, 155.0, 0.15, 0.8 * 8e5)
    load = [max(r[6] for r in entry.glide(c, a, 5000.0, -12.0, 0.5, lambda *_: False)[0]) for a in (east, west)]
    assert load[0] < load[1]
    held, steered = entry.land(c, east, 4600.0, -11.0), entry.steered(c, east, 4600.0, -11.0)
    assert held.ok and steered.ok and steered.propellant < held.propellant
    assert entry.steered(c, east, 4600.0, -11.0).propellant == steered.propellant


def test_a_heavier_load_needs_a_wider_shield():
    air = entry.Air(4.98, 24.25, 0.0, 45.8, 12.0)
    v = plan.begin("long")
    small, large = run.landing(v | {"payload": 20.0, "wide": 1.0}, air, run.AS_DRAWN), run.landing(v | {"payload": 75.0, "wide": 1.0}, air, run.AS_DRAWN)
    assert small["ok"] and small["start"]["mach"] < 2.6
    assert not large["ok"] or large["burnt"] / 75 > 1.3 * small["burnt"] / 20
    wide = run.landing(v | {"payload": 75.0, "wide": 1.9, "thrust": 2600.0}, air, run.AS_DRAWN)
    assert wide["ok"] and wide["burnt"] / 75 < 1.4 * small["burnt"] / 20


def test_tanks_that_weigh_too_much_cannot_do_it():
    a, p = travel.before(1000.0, 4000.0, 360.0, 0.1)
    assert a == pytest.approx(1000.0 + 1.1 * p) and p / a == pytest.approx(1 - 2.718281828 ** (-4000 / (360 * 9.80665)))
    assert isinf(travel.before(1000.0, 9000.0, 360.0, 0.12)[0])


def test_illness_passes_through_both_published_missions():
    for days, events, home, death in ((426, 156.45, 0.0625, 0.0057), (923, 603.03, 0.294, 0.0158)):
        e, a, b = people.illness(4, days)
        assert e == pytest.approx(events, rel=1e-6) and people.chance(a) == pytest.approx(home, rel=0.02) and people.chance(b) == pytest.approx(death, rel=0.02)


@pytest.fixture(scope="module")
def sky(shared):
    return travel.Skies(shared.astro, shared.astro.et(EARTH_DAY))


@needs_data
def test_the_ways_between_the_planets(shared, sky):
    c = {x.id: x for x in reference.cases(shared.astro)}
    assert c["trip-850"].agrees and c["window-2035"].agrees and c["venus-2039"].agrees
    late = travel.Skies(shared.astro, shared.astro.et("2039-04-26T00:00:00"))
    assert late.leg("mars", "earth", 335.0, 354.0).into > 20000 > 5000 > late.past("mars", "earth", 335.0, 354.0).into  # without Venus nobody could come home on these days
    far, angle = sky.apart(0.0)
    assert 7 < far / run.LIGHT / 60 < 8.5 and angle > 100
    costs = travel.costs(sky, 500.0, "1 sol", "direct", "high")
    cheap = [d for d, s in zip(costs["days"], costs["speed"], strict=True) if s < 3500]
    assert any(640 <= d <= 760 for d in cheap) and any(1400 <= d <= 1540 for d in cheap) and not any(100 < d < 550 for d in cheap)


@needs_data
@pytest.mark.parametrize("which", list(plan.OUTLINES))
def test_every_prepared_plan_holds(sky, shared, which):
    v = plan.begin(which)
    r = run.calculate(v, sky, -2570.0, 40.0)
    assert r["outcome"] == "within_limits", r["summary"]
    assert {c["id"] for c in r["checks"]} >= {"ship", "landing", "load", "climb", "goods", "oxygen", "dose", "bones", "illness", "talk"}
    assert json.loads(json.dumps(r))["summary"] == r["summary"]
    assert r["dose"][0] <= r["gets"] <= r["dose"][1] and (r["gets"] <= 600) == (which == "career")
    assert ("They pass Venus" in " ".join(s["text"] for s in r["steps"])) == (v["past"] != "no")


@needs_data
def test_a_journey_follows_from_what_is_true(sky, shared):
    v = plan.begin("long")
    p = run.calculate(v, sky, -2570.0, 40.0)
    good = run.send(v, p, sky, -2570.0, 40.0, run.AS_DRAWN)
    assert json.dumps(good)
    assert good["outcome"] == "within_limits" and good["log"][-1]["text"].startswith("They are home")
    poor = run.send(v, p, sky, -2570.0, 40.0, replace(run.AS_DRAWN, plant=0.6))
    assert poor["outcome"] == "exceeds_limit" and "stays at home" in poor["summary"]
    weak = run.send(v | {"up_spare": 900.0}, p, sky, -2570.0, 40.0, replace(run.AS_DRAWN, push=0.80))
    assert weak["outcome"] == "crew_lost"


@needs_data
def test_it_is_filed_and_rare_harm_is_added_up(shared):
    s: Expeditions = shared.expeditions
    a, b, c = (s.nature("k", "e", n, 220.0) for n in (0, 0, 1))
    assert a == b != c and all(abs(a[k] - 1) <= 1.3 * w for k, w in {"air": 0.2, "plant": 0.25}.items())
    assert not s.nature("k", "e", 0, 40.0)["storm"]
    r = {"outcome": "within_limits", "summary": "home", "log": []}
    v = plan.begin("long")
    s._rare(r, v, {"sun": [0.95, 1.02], "ill": [0.2, 0.5], "death": [0.1, 0.12]})
    assert [x["level"] for x in r["log"]] == ["bad"] and "outburst" in r["log"][0]["text"] and r["outcome"] == "within_limits"
    s._rare(r, v, {"sun": [0.0, 0.1], "ill": [0.2, 0.5], "death": [0.99, 1.01]})
    assert r["outcome"] == "crew_lost"
    with shared.db.begin() as tx:
        from cortexa.registry import projects
        project = projects.create(tx, "Mars", "")["id"]
    id = s.create(project, "", "long")
    with pytest.raises(CortexaError, match="Calculate the plan"):
        s.send(id, "holds", "")
    s.change(id, values=s.full(id)["values"] | {"crew": 3.0})
    with pytest.raises(CortexaError, match="cannot land"):
        s.calculate(id)
    assert s.listing(project)[0]["crew"] == 3.0


def test_the_sun_and_the_soil_decide_the_dose():
    assert people.quiet((people.QUIET + 11) * 365.25) == pytest.approx(1, abs=1e-3) and people.quiet((people.QUIET + 11 + people.RISES) * 365.25) == pytest.approx(0, abs=1e-3)
    assert people.cover(0, 3) == 1 and people.cover(75, 0) == pytest.approx(0.723) and people.cover(75, 24) == 1
    least, most = (people.dose(0, 200, 500, 200, 1.0, q) for q in (0.0, 1.0))
    assert least < people.dose(0, 200, 500, 200) < most


@needs_data
def test_what_is_possible(sky):
    from cortexa.expedition import ways
    v = plan.begin("long")
    r = ways.possible(v, sky, far=3400.0)
    front = r["rows"]
    assert len(front) > 8 and all(a["mass"] <= b["mass"] and a["dose"] > b["dose"] for a, b in zip(front, front[1:], strict=False))
    pick = {p["id"]: p for p in r["picks"]}
    assert pick["lightest"]["mass"] == front[0]["mass"] and pick["career"]["dose"] <= 600
    # the single calculation says the same of a journey that was picked
    w = pick["lightest"]
    s = run.ship(v | {k: w[k] for k in ("wait", "go", "stay", "back", "past")}, sky, run.AS_DRAWN)
    assert s["mass"] == pytest.approx(w["mass"] / (1 + 0.6 * v["ship_more"] / 100), rel=0.03)
    assert ways.possible(plan.begin("electric"), sky)["rows"] == []
