"""Air on the worlds that have any. Each model says what it is and how far to trust it."""

from __future__ import annotations

import math
from dataclasses import dataclass

from cortexa.core.provenance import Class

R_AIR = 287.05287
G0 = 9.80665


@dataclass(frozen=True, slots=True)
class Air:
    pressure: float  # Pa
    density: float  # kg/m³
    temperature: float  # K
    sound: float  # m/s


VACUUM = Air(0.0, 0.0, 0.0, 0.0)

# U.S. Standard Atmosphere 1976: base geopotential height (m), temperature (K), lapse (K/m), pressure (Pa)
_LAYERS = (
    (0.0, 288.15, -0.0065, 101325.0), (11000.0, 216.65, 0.0, 22632.06), (20000.0, 216.65, 0.001, 5474.889),
    (32000.0, 228.65, 0.0028, 868.0187), (47000.0, 270.65, 0.0, 110.9063), (51000.0, 270.65, -0.0028, 66.93887),
    (71000.0, 214.65, -0.002, 3.956420),
)
# the same standard above 86 km: geometric height (km), temperature (K), pressure (Pa), density (kg/m³)
_HIGH = (
    (86, 186.87, 3.7338e-1, 6.958e-6), (90, 186.87, 1.8359e-1, 3.416e-6), (100, 195.08, 3.2011e-2, 5.604e-7),
    (110, 240.00, 7.1042e-3, 9.708e-8), (120, 360.00, 2.5382e-3, 2.222e-8), (150, 634.39, 4.5422e-4, 2.076e-9),
    (200, 854.56, 8.4736e-5, 2.541e-10), (250, 941.33, 2.4767e-5, 6.073e-11), (300, 976.01, 8.7704e-6, 1.916e-11),
    (400, 995.83, 1.4518e-6, 2.803e-12), (500, 999.24, 3.0236e-7, 5.215e-13), (600, 999.85, 8.2130e-8, 1.137e-13),
    (800, 999.99, 1.7036e-8, 1.136e-14), (1000, 1000.0, 7.5138e-9, 3.561e-15),
)


def earth(z: float) -> Air:
    if z >= 1e6:
        return VACUUM
    if z >= 86000:
        km = z / 1000
        for (a, ta, pa, ra), (b, tb, pb, rb) in zip(_HIGH, _HIGH[1:], strict=False):
            if km <= b:
                f = (km - a) / (b - a)
                t = ta + f * (tb - ta)
                return Air(math.exp(math.log(pa) + f * math.log(pb / pa)), math.exp(math.log(ra) + f * math.log(rb / ra)),
                           t, math.sqrt(1.4 * R_AIR * t))
    h = 6356766.0 * z / (6356766.0 + z)  # geopotential height
    base, t0, lapse, p0 = next(layer for layer in reversed(_LAYERS) if h >= layer[0] or layer[0] == 0)
    t = t0 + lapse * (h - base)
    p = p0 * (t0 / t) ** (G0 / (R_AIR * lapse)) if lapse else p0 * math.exp(-G0 * (h - base) / (R_AIR * t0))
    return Air(p, p / (R_AIR * t), t, math.sqrt(1.4 * R_AIR * t))


def mars(z: float) -> Air:
    """NASA Glenn's simple curve fit to Mars Global Surveyor data (April 1996 fit)."""
    if z > 200000:
        return VACUUM
    t = 249.75 - 0.00222 * z if z > 7000 else 242.15 - 0.000998 * z
    t = max(t, 130.0)  # the fit's straight line would reach absolute zero; air there stays near 130 K
    p = 699.0 * math.exp(-0.00009 * z)
    return Air(p, p / (192.1 * t), t, math.sqrt(1.29 * 192.1 * t))


def _table(rows: tuple[tuple[float, float, float], ...], gas: float, gamma: float, z: float) -> Air:
    """Rows of height (m), temperature (K), pressure (Pa); pressure blended on a log scale."""
    if z > rows[-1][0]:
        (a, _, pa), (b, t, pb) = rows[-2:]
        p = math.exp(math.log(pb) + (z - b) * math.log(pb / pa) / (b - a))
        return VACUUM if p < 1e-9 else Air(p, p / (gas * t), t, math.sqrt(gamma * gas * t))
    z = max(z, rows[0][0])
    for (a, ta, pa), (b, tb, pb) in zip(rows, rows[1:], strict=False):
        if z <= b:
            f = (z - a) / (b - a)
            t, p = ta + f * (tb - ta), math.exp(math.log(pa) + f * math.log(pb / pa))
            return Air(p, p / (gas * t), t, math.sqrt(gamma * gas * t))
    raise AssertionError


# Venus International Reference Atmosphere (Kliore et al. 1985), rounded
_VENUS = (
    (0, 735.3, 9.21e6), (10e3, 658.2, 4.74e6), (20e3, 580.7, 2.25e6), (30e3, 496.9, 9.85e5), (40e3, 417.6, 3.50e5),
    (50e3, 350.5, 1.07e5), (60e3, 262.8, 2.36e4), (70e3, 229.8, 3.69e3), (80e3, 197.1, 4.76e2), (90e3, 169.4, 3.74e1),
    (100e3, 175.4, 2.66),
)
# Titan, Huygens entry measurements (Fulchignoni et al. 2005), rounded
_TITAN = (
    (0, 93.65, 1.467e5), (10e3, 83.0, 9.0e4), (20e3, 76.0, 5.2e4), (40e3, 70.5, 1.45e4), (60e3, 90.0, 4.6e3),
    (100e3, 145.0, 1.0e3), (200e3, 180.0, 6.0e1), (300e3, 185.0, 5.0),
)


def venus(z: float) -> Air:
    return _table(_VENUS, 191.4, 1.2, z)


def titan(z: float) -> Air:
    return _table(_TITAN, 290.0, 1.4, z)


MODELS = {"earth": earth, "mars": mars, "venus": venus, "titan": titan}

ABOUT: dict[str, tuple[Class, str]] = {
    "earth": ("calculated", "U.S. Standard Atmosphere 1976: an average day, not today's weather"),
    "mars": ("approximated", "NASA Glenn Research Center simple Mars atmosphere fit: no seasons, dust or weather"),
    "venus": ("interpolated", "Venus International Reference Atmosphere (1985), rounded table"),
    "titan": ("interpolated", "Huygens probe descent profile (2005), rounded table"),
}


def air(body: str, z: float) -> Air:
    f = MODELS.get(body)
    return f(z) if f else VACUUM


def top(body: str) -> float:
    """Height above which this air no longer matters to a flight."""
    return {"earth": 150e3, "mars": 125e3, "venus": 220e3, "titan": 900e3}.get(body, 0.0)
