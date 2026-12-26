"""The fast sums in C say the same as the Python beside them (D-95)."""

from __future__ import annotations

import platform
from contextlib import contextmanager

import numpy as np
import pytest

from cortexa.astro import frozen
from cortexa.flight import coast, plan, swift
from cortexa.flight.ascent import Goal, Pad, Problem
from cortexa.flight.sky import Sky
from cortexa.industry.register import register

pytestmark = pytest.mark.skipif(platform.system() != "Linux" or platform.machine() != "x86_64", reason="the C is only built for 64-bit Linux on Intel and AMD")


@contextmanager
def python_only(monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(swift, "library", lambda: None)
        yield


@pytest.fixture(scope="module")
def sky(shared):
    return Sky(shared.astro, shared.astro.et(frozen.ARRANGEMENT), 6 * 86400.0)


def test_the_compiled_file_is_there_and_belongs_to_this_source():
    assert swift.library() is not None, "run tools/build_swift.sh"


@pytest.mark.parametrize("world", ["earth", "moon", "mars", "sun"])
@pytest.mark.parametrize("detail", [None, 4, 0])
def test_gravity_is_the_same(sky, monkeypatch, world, detail):
    rng = np.random.default_rng(5)
    for far in (1.02, 1.6, 9.0, 60.0):
        way = rng.normal(size=3)
        r = way / np.linalg.norm(way) * coast.RADIUS[world] * far
        t = float(rng.uniform(0, 5 * 86400))
        fast = coast.pull(sky, world, t, r, detail)
        with python_only(monkeypatch):
            slow = coast.pull(sky, world, t, r, detail)
        assert np.abs(fast - slow).max() < 1e-13 * np.linalg.norm(slow) * 10


def test_a_free_flight_is_the_same(sky, monkeypatch):
    start = np.array([6778e3, 0.0, 0.0, 0.0, 4800.0, 6000.0])
    a = coast.fly(sky, "earth", start, 0.0, 86400.0)[-1]
    with python_only(monkeypatch):
        b = coast.fly(sky, "earth", start, 0.0, 86400.0)[-1]
    assert np.linalg.norm(a.states[-1][:3] - b.states[-1][:3]) < 0.01  # metres, after sixteen turns
    t = np.linspace(100.0, 86000.0, 50)
    assert np.abs(a.solution(t)[:3] - b.solution(t)[:3]).max() < 0.01
    # out to the Moon, where another world takes over
    out = np.array([6578e3, 0.0, 0.0, 0.0, 10930.0, 0.0])
    ways = [coast.fly(sky, "earth", out, 0.0, 4 * 86400.0)]
    with python_only(monkeypatch):
        ways.append(coast.fly(sky, "earth", out, 0.0, 4 * 86400.0))
    assert [x.middle for x in ways[0]] == [x.middle for x in ways[1]]
    assert np.linalg.norm(ways[0][-1].states[-1][:3] - ways[1][-1].states[-1][:3]) < 1.0


@pytest.mark.parametrize("world,rocket", [("earth", "falcon-9"), ("earth", "ariane-64"), ("mars", "falcon-9")])
def test_the_climb_is_the_same(monkeypatch, world, rocket):
    v = plan.rocket({"register": rocket, "entry": register().get(rocket)}, 5000.0, fairing=True)
    p = Problem(v, Pad(world, 28.6, -80.6, 0.0), Goal(250e3, 51.6 if world == "earth" else None))
    rng = np.random.default_rng(1)
    n = 24
    xs = np.zeros((9, n))
    xs[0], xs[1], xs[2], xs[3], xs[4] = rng.uniform(0.2, 8, n), 0.8, rng.uniform(0.1, 1.4, n), rng.uniform(-1.5, -0.2, n), rng.uniform(-0.3, 0.3, n)
    xs[6], xs[7], xs[8] = p.dry_at - rng.uniform(0, 40, n), 200e3, rng.uniform(-0.8, 0.8, n)
    for watch in (False, True):
        fast = p.run(xs, fine=1.0, watch=watch)
        with python_only(monkeypatch):
            slow = p.run(xs, fine=1.0, watch=watch)
        assert np.abs(fast["r"] - slow["r"]).max() < 1e-3 and np.abs(fast["v"] - slow["v"]).max() < 1e-6
        for k in ("t", "m", "low", "found", "at"):
            assert np.allclose(fast[k], slow[k], rtol=1e-10, atol=1e-6, equal_nan=True), k
