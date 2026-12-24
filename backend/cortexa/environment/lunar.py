"""The ground of the Moon: its temperature, its strength, and what falls on it (D-82).

Temperature: the heat-conduction model of Hayne and others (2017, J. Geophys. Res. Planets 122, "Global regolith
thermophysical properties of the Moon from the Diviner Lunar Radiometer Experiment"), with their published constants.
Ground in shadow is warmed by the walls around it: sunlight they scatter and the heat they give off.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.environment import heat

SUN = 1361.0  # W/m² at 1 au
RADIUS = 1737.4e3
DAY = 29.530588 * 86400
EMISSIVITY = 0.95
FROM_BELOW = 0.018  # W/m²
SCALE = 0.07  # metres over which the soil packs together
SURFACE_K, DEEP_K, CHI = 7.4e-4, 3.4e-3, 2.7
SURFACE_RHO, DEEP_RHO = 1100.0, 1800.0
STEPS = 360
SOURCE = "Hayne and others 2017, heat conduction in lunar soil"


def albedo(incidence: np.ndarray) -> np.ndarray:
    """Share of sunlight thrown back, by angle from the vertical (radians): low light is reflected more."""
    d = np.degrees(incidence)
    return 0.12 + 0.06 * (d / 45) ** 3 + 0.25 * (d / 90) ** 8


def capacity(t: np.ndarray) -> np.ndarray:
    return np.maximum(-3.6125 + 2.7431 * t + 2.3616e-3 * t**2 - 1.2340e-5 * t**3 + 8.9093e-9 * t**4, 20.0)


def temperatures(absorbed: np.ndarray, close: float = 0.05) -> heat.Ground:
    z = heat.layers(0.045, reach=22)
    pack = np.exp(-z / SCALE)
    rho = DEEP_RHO - (DEEP_RHO - SURFACE_RHO) * pack
    still = DEEP_K - (DEEP_K - SURFACE_K) * (DEEP_RHO - rho) / (DEEP_RHO - SURFACE_RHO)
    return heat.settle(absorbed, DAY, z, rho, lambda t: still * (1 + CHI * (t / 350) ** 3), capacity, emissivity=EMISSIVITY,
                       from_below=FROM_BELOW, close=close)


def sunlight(elevation: np.ndarray, seen: np.ndarray, au: float = 1.0) -> np.ndarray:
    """Watts taken up by level ground, from the height of the Sun (degrees) and the share of its disc that shows."""
    e = np.radians(np.clip(elevation, 0, 90))
    return SUN / au**2 * np.sin(e) * (1 - albedo(math.pi / 2 - e)) * seen


# -- what the ground is like to stand and drive on ------------------------------------------------------------------
def density(depth: np.ndarray | float) -> np.ndarray | float:
    """kg/m³ at a depth in metres (Lunar Sourcebook, 1991, equation 9.10: 1.92 (z + 12.2) / (z + 18), z in cm)."""
    z = np.asarray(depth) * 100
    return 1920 * (z + 12.2) / (z + 18)


SOIL = {  # read in the book on 24 December 2026: averages between the craters; cohesion in kPa, friction angle in degrees
    "layers": [{"cm": [0, 15], "cohesion_kpa": [0.44, 0.62], "friction_deg": [41, 43], "average": [0.52, 42]},
               {"cm": [0, 30], "cohesion_kpa": [0.74, 1.1], "friction_deg": [44, 47], "average": [0.90, 46]},
               {"cm": [30, 60], "cohesion_kpa": [2.4, 3.8], "friction_deg": [52, 55], "average": [3.0, 54]},
               {"cm": [0, 60], "cohesion_kpa": [1.3, 1.9], "friction_deg": [48, 51], "average": [1.6, 49]}],
    "source": "Lunar Sourcebook (1991), table 9.12: recommended typical values",
}


# -- meteoroids -----------------------------------------------------------------------------------------------------
def meteoroids(grams: float) -> float:
    """Hits per square metre and second by grains of at least this mass, on a plate that faces the open sky.

    Grün and others 1985, Icarus 62, 244, the flux at 1 au. The Moon's own pull adds a few per cent, which is left out."""
    m = grams
    f = (2.2e3 * m**0.306 + 15) ** -4.38 + 1.3e-9 * (m + 1e11 * m**2 + 1e27 * m**4) ** -0.36 + 1.3e-16 * (m + 1e6 * m**2) ** -0.85
    return f


# -- radiation --------------------------------------------------------------------------------------------------------
RADIATION: dict[str, Any] = {
    "dose_equivalent_usv_h": 57.1, "plus_minus": 10.6, "absorbed_ugy_h": 13.2,
    "source": "Measured by the LND instrument on Chang'e-4, January and February 2019 (Zhang and others 2020, Science Advances 6, eaaz1334)",
    "note": "Measured when the Sun was quiet, which is when radiation from the Galaxy is strongest. Outbursts of the Sun come on top.",
}


# -- permanent shadow -------------------------------------------------------------------------------------------------
class Shadow:
    """NASA's map of ground that the Sun never reaches, 240 m, both poles (Mazarico and others 2011)."""

    SIZE, PIXEL = 6420, 240.0

    def __init__(self) -> None:
        self._map: dict[str, np.ndarray] | None = None

    def at(self, lat: float, lon: float) -> bool | None:
        """True where the Sun never shines; None where the map does not reach (within 65° of the equator)."""
        if abs(lat) < 65.5:
            return None
        if self._map is None:
            with np.load(Path(__file__).with_name("tables") / "moon-shadow.npz") as f:
                self._map = {k: f[k] for k in f}
        rho = 2 * RADIUS * math.tan(math.radians(90 - abs(lat)) / 2) / self.PIXEL
        mid, lo = (self.SIZE - 1) / 2, math.radians(lon)
        r, c = round(mid - rho * math.cos(lo) * (1 if lat < 0 else -1)), round(mid + rho * math.sin(lo))
        i = r * self.SIZE + c
        return bool(self._map["S" if lat < 0 else "N"][i >> 3] >> (7 - (i & 7)) & 1)
