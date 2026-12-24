"""The standing date (D-79): is the held arrangement really the best one for Mars, and do the clocks tell the true hour?

The transfer is worked out here once more, with its own solver and positions read directly from NASA's file, so that Cortexa
is not compared with itself.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from conftest import DATA, needs_data

from cortexa.astro import frozen
from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError

DAY = 86400.0
SUN, EARTH, MARS = 1.32712440041e20, 3.986004418e14, 4.282837e13


@pytest.fixture(scope="module")
def astro() -> Astronomy:
    a = Astronomy(DATA)
    if not a.ready:
        pytest.skip("no positions")
    return a


def lambert(r1: np.ndarray, r2: np.ndarray, time: float) -> tuple[np.ndarray, np.ndarray] | None:
    """Less than one turn round the Sun, the way the planets go. Universal variables, after Curtis, chapter 5."""
    a, b = np.linalg.norm(r1), np.linalg.norm(r2)
    angle = math.acos(np.clip(r1 @ r2 / (a * b), -1, 1))
    if np.cross(r1, r2)[2] < 0:
        angle = 2 * math.pi - angle
    if abs(angle - math.pi) < 0.02:
        return None
    k = math.sin(angle) * math.sqrt(a * b / (1 - math.cos(angle)))

    def parts(z: float) -> tuple[float, float, float]:
        if z > 1e-6:
            s = math.sqrt(z)
            c2, c3 = (1 - math.cos(s)) / z, (s - math.sin(s)) / s**3
        elif z < -1e-6:
            s = math.sqrt(-z)
            c2, c3 = (math.cosh(s) - 1) / -z, (math.sinh(s) - s) / s**3
        else:
            c2, c3 = 0.5, 1 / 6
        y = a + b + k * (z * c3 - 1) / math.sqrt(c2)
        return c2, c3, y

    def takes(z: float) -> float:
        c2, c3, y = parts(z)
        return -1.0 if y < 0 else ((y / c2) ** 1.5 * c3 + k * math.sqrt(y)) / math.sqrt(SUN)

    low, high = -30.0, 4 * math.pi**2 - 1e-6
    for _ in range(90):
        z = (low + high) / 2
        low, high = (z, high) if takes(z) < time else (low, z)
    y = parts((low + high) / 2)[2]
    f, g, gd = 1 - y / a, k * math.sqrt(y / SUN), 1 - y / b
    return (r2 - f * r1) / g, (gd * r2 - r1) / g


def costs(astro: Astronomy, leave: float, flight: float) -> float:
    e, m = astro.state("earth", leave, "sun"), astro.state("mars", leave + flight, "sun")
    v = lambert(e[:3], m[:3], flight)
    if v is None:
        return math.inf

    def burn(gm: float, r: float, fast: float) -> float:
        return math.sqrt(fast**2 + 2 * gm / r) - math.sqrt(gm / r)

    return burn(EARTH, 6578137, float(np.linalg.norm(v[0] - e[3:]))) + burn(MARS, 3646190, float(np.linalg.norm(v[1] - m[3:])))


@needs_data
def test_solver_agrees_with_a_published_case() -> None:
    """Curtis, Orbital Mechanics for Engineering Students, example 5.2 (Earth), scaled through the constant of gravity."""
    global SUN
    keep, SUN = SUN, 3.986e14
    try:
        v1, v2 = lambert(np.array([5e6, 10e6, 2.1e6]), np.array([-14.6e6, 2.5e6, 7e6]), 3600)  # type: ignore[misc]
    finally:
        SUN = keep
    assert v1 == pytest.approx([-5992.49, 1925.36, 3245.64], abs=0.5)
    assert v2 == pytest.approx([-3312.46, -4196.62, -385.29], abs=0.5)


@needs_data
def test_no_day_of_the_window_is_better_for_mars(astro: Astronomy) -> None:
    held = astro.et(frozen.ARRANGEMENT)
    flights = np.arange(180, 401, 10) * DAY
    here = min(costs(astro, held, f) for f in flights)
    assert here == pytest.approx(5890, abs=15)
    window = astro.et("2028-07-01T12:00:00") + np.arange(0, 310, 5) * DAY
    best = min(costs(astro, t, f) for t in window for f in flights)
    assert here < best + 10  # m/s


@needs_data
def test_mars_has_the_season_of_the_true_date(astro: Astronomy) -> None:
    import spiceypy as spice

    true, shown = (math.degrees(astro.run(spice.lspcn, "MARS", astro.et(t), "LT+S")) for t in ("2026-12-31T12:00:00", frozen.ARRANGEMENT))
    assert abs(true - shown) < 3


@needs_data
@pytest.mark.parametrize(("body", "lon", "hour"), [("mars", -80.6, 12), ("mars", 77.4, 6.5), ("mars", 137.4, 23.9), ("moon", 0, 0), ("moon", -137.3, 18)])
def test_a_clock_can_be_set_to_any_hour(astro: Astronomy, body: str, lon: float, hour: float) -> None:
    e = frozen.elapsed_for(astro, body, lon, hour)
    assert 0 <= e < frozen.LENGTH[body]
    et = frozen.moment(astro, body, e)
    assert (frozen.local_hour(astro, body, lon, et) - hour + 12) % 24 - 12 == pytest.approx(0, abs=0.02)
    up = float(astro.sun_elevation(body, 0, lon, np.array([et]))[0])
    assert up == pytest.approx(math.degrees(math.asin(math.cos(math.radians(15 * (hour - 12))))), abs=26)  # Mars leans by 25°


@needs_data
def test_a_clock_starts_again_and_the_season_never_moves(astro: Astronomy) -> None:
    for body, length in frozen.LENGTH.items():
        start = frozen.moment(astro, body, 0)
        assert frozen.moment(astro, body, 1000 * length + 5) == pytest.approx(start + 5, abs=1e-3)
        assert frozen.moment(astro, body, length * 0.999) - start < 30 * DAY


@needs_data
def test_earth_has_no_hour_to_choose(astro: Astronomy) -> None:
    with pytest.raises(CortexaError, match="always day"):
        frozen.elapsed_for(astro, "earth", 0, 3)


@needs_data
def test_the_other_planets_stand_where_nasa_has_them(astro: Astronomy) -> None:
    """Distances from the Sun of the held arrangement stay within each planet's nearest and farthest point (NASA fact sheets, au)."""
    edges = {"Mercury": (0.307, 0.467), "Venus": (0.718, 0.728), "Jupiter": (4.95, 5.46), "Saturn": (9.0, 10.1), "Uranus": (18.2, 20.1), "Neptune": (29.7, 30.4)}
    lights = {p["name"]: p for p in frozen.about(astro)["lights"]}
    assert set(lights) == set(edges)
    for name, (near, far) in edges.items():
        assert near < np.linalg.norm(lights[name]["position"]) / 1.495978707e11 < far, name
