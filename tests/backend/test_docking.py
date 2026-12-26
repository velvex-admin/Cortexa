"""The last way to a port: compared with the plan of a real approach, and refused where a real mechanism would not catch."""

from __future__ import annotations

import copy
import math

import numpy as np
import pytest

from cortexa.flight import dock, ports
from cortexa.simulation import stations
from tests.backend.test_voyage import DATA, astro, fly, rocket, unbroken  # noqa: F401

G = 3.986004418e14


def round_(height: float):
    r = 6371e3 + height
    n = math.sqrt(G / r**3)
    return n, lambda t: np.stack([r * np.cos(n * t), r * np.sin(n * t), 0 * t, -r * n * np.sin(n * t), r * n * np.cos(n * t), 0 * t], 1)


def test_a_drifting_craft_moves_as_two_real_orbits_do():
    """The turning axes against the plain difference of two orbits that know nothing of each other."""
    from scipy.integrate import solve_ivp

    _, target = round_(400e3)
    at, speed = np.array([-300.0, 200.0, 50.0]), np.array([0.1, -0.2, 0.05])
    ax, spin, _, _ = dock.frame(target(np.zeros(1)), G)
    s0 = target(np.zeros(1))[0] + dock.outward(ax[0], float(spin[0]), at, speed)
    q = solve_ivp(lambda _t, y: np.concatenate([y[3:], -G * y[:3] / np.linalg.norm(y[:3]) ** 3]), (0, 3000), s0, rtol=1e-12, atol=1e-6)
    t = np.array([3000.0])
    axes, _, _, _ = dock.frame(target(t), G)
    true = axes[0] @ (q.y[:3, -1] - target(t)[0][:3])
    a = dock.Approach(np.array([0.0, 1.0]), np.stack([at, at]), np.stack([speed, speed]), 0, 0, 0, [])
    ours = dock.drifting(target, G, a.at[0], a.speed[0], 3000.0)
    assert np.linalg.norm(ours - true) < 0.004 * np.linalg.norm(true) + 0.5


def test_burns_of_the_european_cargo_ship():
    """ATV-3, March 2012: places (ESA), hours and strength of the burns (DLR). Only places and hours go in."""
    n, _ = round_(390e3)
    first, last = dock.hop(n, (100.0, -3500.0), (0.0, -249.0), 2065.0)
    assert np.linalg.norm(first) == pytest.approx(1.49, abs=0.12)  # closing manoeuvre 1
    assert np.linalg.norm(last) == pytest.approx(1.55, abs=0.12)  # closing manoeuvre 4


@pytest.mark.parametrize("kind,model,minutes", [("dragon", "crew-dragon", {"Round to the axis of the port": 24, "Along the axis to 20 m": 12, "The last 20 metres": 5}), ("shenzhou", "shenzhou", {"The last 30 metres": 5})])
def test_the_hours_of_real_approaches(kind, model, minutes):
    way = ports.WAYS[kind]
    _, target = round_(420e3)
    a = dock.approach(target, G, np.array(way.begin), list(way.pieces), 12500, ports.JETS.get(model) or dock.Jets(375, 290, 0.05), blind=way.blind)
    took = {name: (e - b) / 60 for name, b, e in a.marks}
    for name, real in minutes.items():
        assert took[name] == pytest.approx(real, rel=0.15), name
    assert ports.judge(ports.BY[model], a) == ""
    assert np.linalg.norm(np.diff(a.at, axis=0), axis=1).max() < 2.0  # no jump anywhere


def test_the_first_touch_is_judged():
    def touch(**k):
        return dock.Approach(np.zeros(1), np.zeros((1, 3)), np.zeros((1, 3)), 0, 0, 0, [], **{"closing": 0.07, "aside": 0.02, "sideways": 0.01, **k})

    assert ports.judge(ports.IDSS, touch()) == ""
    assert "too slowly" in ports.judge(ports.IDSS, touch(closing=0.02)) and "at most" in ports.judge(ports.IDSS, touch(closing=0.2))
    assert "beside" in ports.judge(ports.IDSS, touch(aside=0.2)) and "sideways" in ports.judge(ports.IDSS, touch(sideways=0.1))
    # Apollo 14 tried five times in vain at 0.043 to 0.152 m/s: its latches were at fault, not its speed. The limits do not forbid what was tried.
    assert all(ports.judge(ports.APOLLO, touch(closing=v)) == "" for v in (0.043, 0.152))
    assert ports.judge(ports.PROBE, touch(closing=0.25, aside=0.3)) == ""  # as the manual of Soyuz has it


DRAGON = [{"name": "Trunk", "dry_kg": 800, "stays": True, "model": "crew-dragon.0"}, {"name": "Capsule", "dry_kg": 8900, "propellant_kg": 1400, "thrust_n": 6400, "isp_s": 300, "shell": "capsule", "diameter_m": 3.7, "model": "crew-dragon.1"}]


def to_station(astro, **more):  # noqa: F811
    return fly(astro, rocket=rocket("falcon-9"), craft=copy.deepcopy(DRAGON), orbit={"height_km": 260, "inclination": 51.64}, waiting={"ISS": stations.craft("iss")},
               steps=[{"do": "cast", "parts": ["Second stage"]}, {"do": "meet", "name": "ISS", **more}])


def test_a_flight_to_the_station_ends_at_the_port(astro):  # noqa: F811
    f = to_station(astro)
    assert f["ok"], f["why"]
    unbroken(astro, f)
    d = f["marks"]["docking"][0]
    assert 0.05 <= d["found"]["closing"] <= 0.10 and d["found"]["aside"] < 0.1 and 2 < d["spent_ms"] < 12
    s, o = next(s for s in f["stretches"] if s["kind"] == "approach"), next(o for o in f["others"] if o["name"] == "ISS")
    assert s["t"] == o["t"][-len(s["t"]):]  # both are drawn at the same moments
    gap = np.linalg.norm(np.array(s["path"]) - np.array(o["path"][-len(s["t"]):]), axis=1)
    assert gap[-1] < 0.1 and gap[0] == pytest.approx(400, abs=20)
    assert [e["kind"] for e in f["events"]][-2:] == ["docked", "closed"]


def test_too_fast_a_touch_does_not_dock(astro):  # noqa: F811
    f = to_station(astro, touch_ms=0.25)
    assert not f["ok"] and "bears at most 0.10 m/s" in f["why"]
    assert f["marks"]["docking"][0]["found"]["closing"] > 0.2 and "ISS" in f["left"]
