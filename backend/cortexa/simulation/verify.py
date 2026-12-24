"""The checks that earn a calculation its evidence grade on this computer (blueprint 12.5).

Reference values are published worked examples; each names its source.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.environment import atmosphere, gravity
from cortexa.simulation.flight import orbits
from cortexa.simulation.flight.ascent import Pad, Rocket, Stage, launch

GM = 398600.4418e9


def _rocket() -> tuple[float, float]:
    # Sutton & Biblarz's form of Tsiolkovsky's equation: Isp 300 s, mass ratio e gives exactly the exhaust speed
    return orbits.rocket_equation(300, math.e, 1), 300 * 9.80665


def _hohmann() -> tuple[float, float]:
    # Vallado, Fundamentals of Astrodynamics, example 6-1: 191.344 km to 35,781.349 km, total 3.935224 km/s
    a, b, _ = orbits.hohmann(GM, 6378137.0 + 191344.11, 6378137.0 + 35781348.57)
    return a + b, 3935.224


def _lambert() -> tuple[float, float]:
    # Vallado, example 7-5: v1 = (2.058925, 2.915956, 0) km/s after 76 minutes
    v1, _ = orbits.lambert(GM, np.array([15945340.0, 0, 0]), np.array([12214838.99, 10249467.31, 0]), np.array([76 * 60.0]))
    return float(np.linalg.norm(v1[0])), math.hypot(2058.925, 2915.956)


def _kepler() -> tuple[float, float, float]:
    # Vallado, example 2-4: position after 40 minutes, size of (-4219.7527, 4363.0292, -3958.7666) km
    p = orbits.kepler(GM, np.array([1131340.0, -2282343.0, 6672423.0]), np.array([-5643.05, 4303.33, 2428.79]), np.array([2400.0]))[0]
    want = np.array([-4219752.7, 4363029.2, -3958766.6])
    size = float(np.linalg.norm(want))
    return float(np.linalg.norm(p)), size, float(np.linalg.norm(p - want)) / size  # the error counts the direction too


def _air() -> tuple[float, float]:
    # U.S. Standard Atmosphere 1976, table I: density at 11,000 m geopotential = 0.363918 kg/m³
    return atmosphere.earth(11019.07).density, 0.363918


def _weight() -> tuple[float, float]:
    # WGS 84: normal gravity at 45° latitude on the ellipsoid = 9.80619777 m/s²
    return gravity.surface("earth", {}, 45.0, 0.0), 9.806197769


def _launch() -> tuple[float, float]:
    # Energy bookkeeping of a flight in vacuum: ideal speed = orbital speed + losses + what is left
    r = Rocket((Stage(4e3, 9e3, 90e3, 320),), 2e3, 4)
    pad = Pad("moon", 4.9028e12, 1737.4e3, 0.0, 4.6)
    f = launch(r, pad, altitude=60e3, level_out=15e3)
    assert f.first_orbit
    speed = math.sqrt(4.9028e12 * (2 / f.first_orbit.periapsis - 1 / f.first_orbit.a))
    return speed - 4.6 + sum(f.losses.values()) + f.margin + f.steering["round_off"], r.ideal_speed()


# name, source, unit, digits shown, calculation, allowed share of error
BENCHMARKS: list[tuple[str, str, str, int, Callable[[], tuple[float, ...]], float]] = [
    ("Rocket equation, 300 s, mass ratio e", "Sutton and Biblarz, closed form", "m/s", 3, _rocket, 1e-9),
    ("Transfer between two circular orbits, 191 to 35,781 km", "Vallado, example 6-1", "m/s", 1, _hohmann, 1e-3),
    ("Path between two places in 76 minutes, speed at departure", "Vallado, example 7-5", "m/s", 1, _lambert, 1e-3),
    ("Motion along an orbit, distance after 40 minutes", "Vallado, example 2-4", "m", 0, _kepler, 1e-4),
    ("Air density at 11,019 m", "U.S. Standard Atmosphere 1976, table I", "kg/m³", 6, _air, 1e-3),
    ("Gravity at 45° latitude", "WGS 84", "m/s²", 6, _weight, 1e-6),
    ("Energy bookkeeping of a launch from the Moon", "conservation of energy; compares Cortexa with itself", "m/s", 1, _launch, 1e-2),
]


def run() -> list[dict[str, Any]]:
    out = []
    for name, source, unit, digits, f, tolerance in BENCHMARKS:
        got, want, *known = f()
        error = known[0] if known else abs(got - want) / abs(want)
        out.append({"name": name, "source": source, "unit": unit, "digits": digits, "got": got, "expected": want, "error": error,
                    "tolerance": tolerance, "ok": bool(error <= tolerance)})
    return out
