"""The wind over the launch sites, and what it does to a climb (D-99)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from cortexa.core.errors import CortexaError
from cortexa.flight import gates, meet, plan, recover, swift, wind
from cortexa.flight.ascent import Goal, Pad, Problem, blown, gentle
from cortexa.flight.landing import layers
from cortexa.flight.recover import Fall, Plan, Way
from cortexa.industry.register import register

PADS = {e["id"]: e for e in register().entries.values() if e.get("type") == "launch_site"}


def rocket(id: str, load: float):
    return plan.rocket({"register": id, "entry": register().get(id)}, load, fairing=True)


def pad(site: str, id: str, blows=None) -> Pad:
    p = next(x for x in PADS[site]["pads"] if x["id"] == id)
    return Pad("earth", p["lat"], p["lon"], 3.0, blows)


# -- the measured winds ------------------------------------------------------------------------------------------------------------------

def test_the_average_over_florida_is_that_of_the_saturn_reports():
    """For Apollo 8, in December 1968, NASA planned with a jet of 38 m/s at 12.5 km (AS-503, figure 11-1)."""
    e, n = wind.usual("ksc").at(np.arange(0, 25e3, 250.0))
    fast = np.hypot(e, n)
    assert 32 < fast.max() < 40 and 12e3 < 250 * fast.argmax() < 14e3
    assert e[50] > 0.95 * fast[50]  # the jet blows to the east


def test_every_site_has_real_days_in_their_order():
    d = wind._all()
    assert len(d["sites"]) >= 15 and "xichang" in d["sites"]
    for id, s in d["sites"].items():
        about = wind.site(id)
        assert about["soundings"] >= 250 and s["km"] < 400, id
        assert about["days"]["middling"]["off"] < about["days"]["strong"]["off"] < about["days"]["strongest"]["off"], id
        assert all(x["date"][5:7] == "12" and x["fastest"] < 130 for x in about["days"].values()), id
        for k, x in about["days"].items():  # the peak that is named is the peak of the chart, and that of the sounding
            v = np.hypot(*wind.day(id, k).at(wind.SHOWN))
            assert (x["fastest"], x["at"]) == (round(float(v.max()), 1), wind.SHOWN[v.argmax()]), (id, k)
            assert x["at"] <= x["top"], (id, k)  # measured by the balloon, not continued above it
            raw = wind._all()["stations"][wind._all()["sites"][id]["station"]]["days"][k]
            low = v[wind.SHOWN <= 18000]  # the fastest below 18 km, as it was derived from the sounding itself
            assert abs(low.max() - raw["fastest"]) < 2, (id, k, low.max(), raw["fastest"])
    assert wind.site("nowhere") is None


def test_ahead_and_to_the_right():
    w = wind.along([0, 20e3], [10, 10], [4, 4], 90.0)  # eastwards: its right is the south
    assert [round(float(x[0]), 6) for x in w.at(np.array([5e3]))] == [10, -4]


# -- the climb -----------------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def planned():
    return gentle(rocket("falcon-9", 12500), pad("ksc", "lc-39a", wind.usual("ksc")), Goal(263e3, 51.63))


def test_the_path_is_made_for_the_average_wind(planned):
    assert planned.ok and planned.slant < 0.2  # in the wind for which it is planned the rocket flies straight into the stream


def test_the_wind_of_the_day_presses_and_the_orbit_is_reached(planned):
    loads = []
    for k in ("middling", "strong", "strongest"):
        c = blown(planned, wind.day("ksc", k))
        assert c.ok, (k, c.why)
        wide = [1 / (2 / np.linalg.norm(x.state[:3]) - x.state[3:] @ x.state[3:] / 3.986004418e14) for x in (planned, c)]  # half the length of the orbit
        assert wide[1] == pytest.approx(wide[0], abs=1500)
        assert c.inclination == pytest.approx(51.63, abs=0.03) and abs(c.margin_kg - planned.margin_kg) < 300
        assert 5e3 < c.loaded_at[1] < 14e3 and c.pressed > c.load and 50 < c.drift < 3000
        loads.append(c.load)
    assert loads[0] < loads[1] < loads[2]


@pytest.mark.parametrize("id,site,pad_id,load,lean", [("sls-block-1", "ksc", "lc-39b", 47e3, 30.6), ("ariane-62", "kourou", None, 5000, 28.0), ("atlas-v-n22", "ccsfs", None, 7000, 30.6), ("falcon-9", "vandenberg", None, 4000, 97.6)])
def test_rockets_of_every_kind_find_their_way(id, site, pad_id, load, lean):
    """The short solid boosters, the long last stages and the polar orbits each had their own way to fail."""
    p = next(x for x in PADS[site]["pads"] if "lat" in x and (x["id"] == pad_id if pad_id else id in x.get("rockets", [])))
    here = Pad("earth", p["lat"], p["lon"], 3.0)
    still = gentle(rocket(id, load), here, Goal(300e3, lean))
    c = gentle(rocket(id, load), Pad("earth", p["lat"], p["lon"], 3.0, wind.usual(site)), Goal(300e3, lean))
    assert c.ok and c.margin_kg > 0.9 * still.margin_kg and c.peak_q < 1.2 * still.peak_q
    d = blown(c, wind.day(site, "strongest"))
    assert d.ok and d.load > c.load


def test_the_c_and_the_python_agree_in_the_wind(monkeypatch):
    if swift.library() is None:
        pytest.skip("the C is not built here")
    p = Problem(rocket("falcon-9", 5000), pad("ksc", "lc-39a", wind.day("ksc", "strongest")), Goal(250e3, 51.6))
    x = np.array([[3.0], [0.8], [0.7], [-0.8], [0.1], [1.5], [p.dry_at - 20], [200e3], [-0.4]])
    fast = p.run(x, fine=1.0)
    s = rocket("falcon-9", 1e4).stages[0]
    y = (math.cos(0.5) * 6392e3, 0.0, math.sin(0.5) * 6392e3, -350.0, 40.0, -150.0, 40e3)  # 18 km up
    a = Fall("earth", s, 3.66, Way(), 3.0, layers("earth"), wind.day("ksc", "strongest")).down(y, 0.0, 2e3, None, press=90e3)
    still = Fall("earth", s, 3.66, Way(), 3.0, layers("earth")).down(y, 0.0, 2e3, None, press=90e3)
    monkeypatch.setattr(swift, "library", lambda: None)
    slow = p.run(x, fine=1.0)
    assert np.abs(fast["r"] - slow["r"]).max() < 1e-3
    f = Fall("earth", s, 3.66, Way(), 3.0, layers("earth"), wind.day("ksc", "strongest"))
    f.quick = None
    b = f.down(y, 0.0, 2e3, None, press=90e3)
    assert np.allclose(a[0], b[0], rtol=1e-9) and np.linalg.norm(np.subtract(a[0][:3], still[0][:3])) > 50


# -- the way back ----------------------------------------------------------------------------------------------------------------------------

def test_a_stage_comes_back_to_california_with_what_was_kept_for_it():
    """Until 2.11.0 the search for steepness and propellant swung to and fro here, and an answer was given that did not fit its own climb."""
    v, goal = rocket("falcon-9", 6000), Goal(500e3, 97.4, south=True)
    plans = [Plan(0, 3.66, "pad", Way(), (("Landing Zone 4", Pad("earth", 34.63299, -120.61534, 100.0)),))]
    here = pad("vandenberg", "slc-4e") if any(x["id"] == "slc-4e" for x in PADS["vandenberg"]["pads"]) else Pad("earth", 34.632, -120.6106, 3.0)
    c, w, (h,) = recover.climb(v, here, goal, plans)
    assert c.ok and h.out.ok and not c.note
    assert w.stages[0].kept - v.stages[0].kept == pytest.approx(h.out.used, rel=0.02)
    assert 44e3 < h.out.used < 56e3


# -- in a plan --------------------------------------------------------------------------------------------------------------------------------

def test_what_the_load_is_compared_with():
    assert wind.beyond(50e3) == 0 and 1 <= wind.beyond(200e3) <= 3 and wind.beyond(1e6) == len(wind.BREAKS)
    calm = {"load_lag": 60e3, "beyond": 0, "least_break": 124e3}
    assert gates.aloft(calm)["state"] == "met"
    assert gates.aloft(calm | {"load_lag": 200e3, "beyond": 2})["state"] == "note"
    assert gates.aloft(calm | {"load_lag": 220e3, "beyond": 3})["state"] == "action"
    assert gates.aloft(calm | {"load_lag": 500e3, "beyond": 6})["state"] == "open"


def test_a_failure_and_a_place_without_soundings_are_refused(shared):
    base = {"rocket": {"register": "falcon-9", "entry": register().get("falcon-9")}, "payload_kg": 5000, "steps": []}
    here = {"world": "earth", "latitude": 28.608, "longitude": -80.604, "height": 3.0}
    with pytest.raises(CortexaError, match="same flight"):
        plan.fly(shared.astro, 0.0, base | {"pad": here, "wind": {"site": "ksc", "day": "strong"}, "rocket": base["rocket"] | {"fault": {"stage": 0, "share": 0.5}}})
    with pytest.raises(CortexaError, match="soundings"):
        plan.fly(shared.astro, 0.0, base | {"pad": here, "wind": {"site": "nowhere", "day": "strong"}})


def test_no_meeting_is_planned_just_opposite():
    """There the plane of the way is not defined, and a small error of the plane once made a burn of 45 m/s into one of 267."""
    g, r = 3.986004418e14, 6.65e6
    v = math.sqrt(g / r)
    own = np.array([[r, 0, 0, 0, v, 0]] * 3)
    turn = np.radians([150.0, 179.0, 200.0])
    far = 6.8e6
    other = np.stack([far * np.cos(turn), far * np.sin(turn), 0 * turn + 5e3, -math.sqrt(g / far) * np.sin(turn), math.sqrt(g / far) * np.cos(turn), 0 * turn], 1)
    cost = meet._cost(g, own, other, turn / (2 * math.pi) * 5450.0, 6.5e6)
    assert np.isinf(cost[1]) and np.isfinite(cost[0]) and np.isfinite(cost[2])
