"""The air, light and ground temperature of Mars by place, season and hour (D-82).

Air: a table cut from the OpenMARS reanalysis (measurements of the Mars Climate Sounder joined with a climate model; Mars
year 30, and the global dust storm of Mars year 34), moved from the average height of its 5 degree fields to the height of
the place. Light: a two-stream calculation through the dust. Ground: heat conduction with the thermal inertia and
brightness that the Thermal Emission Spectrometer measured.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.environment import heat, packed

GAS = 191.8  # J/kg/K, the mixture of Martian air
CP = 770.0
GAMMA = 1.29
G = 3.72076
SOL = 88775.24409
SUN = 1361.0
TABLES = Path(__file__).with_name("tables")
SOURCE = "OpenMARS reanalysis, Mars year 30 (Holmes and others 2020), moved to the height of this place"
STORM = "OpenMARS reanalysis, the global dust storm of Mars year 34, moved to the height of this place"
GROUND = "Heat conduction with thermal inertia and brightness from the Thermal Emission Spectrometer (Putzig and Mellon 2007)"
DUST = (0.94, 0.70)  # share of light scattered rather than absorbed, and forward scattering, whole sunlight (Wolff and others 2009)
CELLS = (0.89, 0.70)  # the same for the light that solar cells use, in which the dust is darker; set so that Opportunity has 22 Wh at an optical depth of 10.8 (10 June 2018)
STEPS = 96

RADIATION: dict[str, Any] = {
    "absorbed_mgy_day": 0.210, "plus_minus": 0.040, "dose_equivalent_msv_day": 0.64, "dose_equivalent_plus_minus": 0.12,
    "source": "Measured by the RAD instrument on Curiosity in Gale crater, 2012 and 2013 (Hassler and others 2014, Science 343, 1244797)",
    "note": "Measured 4.4 km below the zero level, where the air shields more than on high ground. "
            "Over the cycle of the Sun it may range from about 0.35 (active Sun) to 1.15 mSv a day (quiet Sun), by the models of Guo and others 2015, ApJ 810, 24. "
            "Outbursts of the Sun come on top.",
}
SOIL: dict[str, Any] = {
    "friction_deg": [30, 37], "cohesion_kpa": [0, 2],
    "source": "Wheel trenches of Spirit and Opportunity (Sullivan and others 2011, J. Geophys. Res. 116, E02006)",
}


def distance(ls: float) -> float:
    """Mars to Sun in astronomical units at a solar longitude: farthest at 71°."""
    e = 0.0934
    return 1.52368 * (1 - e * e) / (1 + e * math.cos(math.radians(ls - 251)))


def tilt(ls: float) -> float:
    """Latitude under the Sun, degrees."""
    return math.degrees(math.asin(math.sin(math.radians(25.19)) * math.sin(math.radians(ls))))


def through_dust(tau: float, mu: np.ndarray, albedo: float, dust: tuple[float, float] = DUST) -> tuple[np.ndarray, np.ndarray]:
    """Shares of sunlight above the air that reach level ground: all of it, and the part that comes straight from the Sun.

    Delta-Eddington approximation (Joseph, Wiscombe and Weinman 1976; Meador and Weaver 1980), with light thrown up by the
    ground and sent back down by the dust."""
    mu = np.clip(mu, 0.02, 1.0)
    w0, g0 = dust
    f = g0 * g0
    t, w, g = (1 - w0 * f) * tau, (1 - f) * w0 / (1 - w0 * f), g0 / (1 + g0)
    if t < 1e-6:
        return np.ones_like(mu), np.ones_like(mu)
    g1, g2, g3 = (7 - w * (4 + 3 * g)) / 4, -(1 - w * (4 - 3 * g)) / 4, (2 - 3 * g * mu) / 4
    g4, k = 1 - g3, math.sqrt(g1 * g1 - g2 * g2)
    a1 = g1 * g4 + g2 * g3
    up, down, straight = math.exp(k * t), math.exp(-k * t), np.exp(-t / mu)
    m = np.where(np.abs(1 - k * mu) < 1e-4, mu * 1.0003, mu)
    below = (1 - (k * m) ** 2) * ((k + g1) * up + (k - g1) * down)
    pass_ = straight - w / below * ((1 + k * m) * (a1 + k * g4) * up * straight - (1 - k * m) * (a1 - k * g4) * down * straight
                                    - 2 * k * (g4 + a1 * m))
    back = g2 * (1 - down * down) / (k + g1 + (k - g1) * down * down)
    return np.clip(pass_, 0, 1) / (1 - albedo * back), np.exp(-tau / mu)


@dataclass(frozen=True, slots=True)
class Sol:
    """One Martian day at a place, at equal steps from local midnight."""

    hour: np.ndarray
    pressure: np.ndarray  # Pa
    air: np.ndarray  # K, about 1.6 m above the ground
    ground: np.ndarray  # K
    wind: np.ndarray  # m/s, about 5 m above the ground
    gust: float  # m/s, exceeded in one of fifty two-hour readings
    heading: np.ndarray  # degrees the wind comes from
    sun: np.ndarray  # degrees above level
    light: np.ndarray  # W/m² on level ground
    useful: np.ndarray  # W/m² of it that solar cells can use
    beam: np.ndarray  # W/m² of it straight from the Sun, on a surface facing the Sun
    sky: np.ndarray  # W/m² of heat from the air and dust
    dust: float  # optical depth
    inertia: float
    albedo: float
    ls: float
    frost: bool
    moved: float  # m, between this place and the average height of its field: the pressure is carried over that distance

    def density(self) -> np.ndarray:
        return self.pressure / (GAS * self.air)

    def at(self, name: str, hour: float) -> float:
        return float(np.interp(hour % 24, np.r_[self.hour, 24], np.r_[getattr(self, name), getattr(self, name)[0]]))


class MarsClimate:
    def __init__(self) -> None:
        self._t: dict[str, np.ndarray] = {}

    @property
    def t(self) -> dict[str, np.ndarray]:
        if not self._t:
            with np.load(TABLES / "mars-ground.npz") as b:
                self._t = packed.load(TABLES / "mars-climate.xz") | {k: b[k] for k in b}
        return self._t

    # -- looking up -------------------------------------------------------------------------------------------
    def _where(self, lat: float, lon: float) -> tuple[list[tuple[int, int]], np.ndarray]:
        r, c = min(35.0, max(0.0, (87.5 - lat) / 5)), ((lon + 180) % 360) / 5
        r0, c0 = min(34, int(r)), int(c)
        fr, fc = r - r0, c - c0
        return ([(r0, c0 % 72), (r0, (c0 + 1) % 72), (r0 + 1, c0 % 72), (r0 + 1, (c0 + 1) % 72)],
                np.array([(1 - fr) * (1 - fc), (1 - fr) * fc, fr * (1 - fc), fr * fc]))

    def _season(self, ls: float, storm: bool) -> tuple[str, int, int, float]:
        tag = "storm_" if storm else ""
        have = self.t[f"{tag}ls"]
        if storm:
            ls = min(max(ls, float(have[0])), float(have[-1]))
        i = int(np.searchsorted(have, ls)) % len(have)
        before = (i - 1) % len(have)
        span = float(have[i] - have[before]) % 360
        return tag, before, i, (float(ls - have[before]) % 360) / span if span else 0.0

    def _look(self, name: str, scale: float, zero: float, lat: float, lon: float, season: tuple[str, int, int, float]) -> np.ndarray:
        tag, a, b, f = season
        v = self.t[tag + name]
        at, share = self._where(lat, lon)
        return sum(s * ((1 - f) * v[a][..., r, c].astype(float) + f * v[b][..., r, c]) for (r, c), s in zip(at, share, strict=True)) * scale + zero

    def field_height(self, lat: float, lon: float) -> float:
        at, share = self._where(lat, lon)
        return float(sum(s * float(self.t["relief"][r, c]) for (r, c), s in zip(at, share, strict=True)))

    def soil(self, lat: float, lon: float) -> tuple[float, float]:
        """Thermal inertia (J m⁻² K⁻¹ s⁻½) and share of sunlight thrown back."""
        r, c = min(719, max(0, int((90 - lat) * 4))), int(((lon + 180) % 360) * 4) % 1440
        return 5 * 1000 ** (float(self.t["inertia"][r, c]) / 255), float(self.t["albedo"][r, c]) / 600

    # -- one day ------------------------------------------------------------------------------------------------
    def sol(self, lat: float, lon: float, height: float, ls: float, *, storm: bool = False, dust: float | None = None,
            inertia: float | None = None, albedo: float | None = None, seen: Any = None) -> Sol:
        """A whole day at a place. `seen(height, azimuth)` may give the share of the Sun that the horizon leaves."""
        season = self._season(ls, storm)
        hour = np.arange(STEPS) * 24 / STEPS
        slot = ((hour - lon / 15) % 24) / 2

        def daily(name: str, scale: float, zero: float = 0.0) -> np.ndarray:
            v = self._look(name, scale, zero, lat, lon, season)
            return np.interp(slot, np.arange(13), np.r_[v, v[0]])

        air = daily("air", 0.8, 130)
        table = daily("ground", 0.8, 130)
        lift = height - self.field_height(lat, lon)
        warm = max(140.0, float(air.mean()))
        pressure = (self._look("pressure", 0.1, 0, lat, lon, season) + daily("tide", 0.5)) * math.exp(-G * lift / (GAS * warm))
        east, north, wind = daily("east", 0.25), daily("north", 0.25), daily("wind", 1 / 6)
        tau = float(self._look("dust", 1 / 40, 0, lat, lon, season)) if dust is None else dust
        own_i, own_a = self.soil(lat, lon)
        inertia, albedo = inertia or own_i, own_a if albedo is None else albedo
        frost = 149.2 + 8.0 * math.log(max(float(pressure.mean()), 50) / 610)  # carbon dioxide freezes out of the air at this temperature

        la, de, h = math.radians(lat), math.radians(tilt(ls)), np.radians(15 * (hour - 12))
        mu = math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * np.cos(h)
        up = np.degrees(np.arcsin(np.clip(mu, -1, 1)))
        way = np.degrees(np.arctan2(-math.cos(de) * np.sin(h), math.sin(de) * math.cos(la) - math.cos(de) * math.sin(la) * np.cos(h))) % 360
        show = np.where(up > 0, 1.0, 0.0) if seen is None else np.where(up > -0.2, seen(up, way), 0.0)
        above = SUN / distance(ls) ** 2
        share, straight = through_dust(tau, mu, albedo)
        level = above * np.clip(mu, 0, 1)
        direct = np.where(mu > 0, straight, 0.0)
        light = level * (np.where(mu > 0, share, 0.0) - direct + direct * show)
        useful = level * (np.where(mu > 0, through_dust(tau, mu, albedo, CELLS)[0], 0.0) - direct + direct * show)
        # heat from the sky: carbon dioxide closes one narrow window, dust half as opaque to heat as to light the rest
        aloft = self._look("high_t", 1.0, 90, lat, lon, season)[:, 3]  # a few kilometres up, four times a day
        aloft = np.interp((slot / 3 - 1 / 3) % 4, np.arange(5), np.r_[aloft, aloft[0]])
        sky = (1 - 0.86 * math.exp(-0.5 * 1.66 * tau / 2)) * heat.SIGMA * (0.5 * air + 0.5 * aloft) ** 4
        grip = CP * pressure / (GAS * air) * 2.5e-3 * np.maximum(wind, 1.0)

        packed = 1.0e6  # J/m³/K, the figure that goes with these thermal inertias
        k = inertia**2 / packed
        z = heat.layers(math.sqrt(k * SOL / math.pi / packed))
        g = heat.settle(light * (1 - albedo) + 0.95 * sky, SOL, z, np.ones_like(z), lambda t: np.full_like(t, k),
                        lambda t: np.full_like(t, packed), emissivity=0.95, from_below=0.0, floor=frost, air=(grip, air), days=30, close=0.05)
        # Frost that lies for a whole season (the polar caps) is known to the table, which follows it through the year; one day
        # worked out by itself cannot know it. While it lies, the ground keeps the temperature at which the gas freezes.
        surface = np.full(STEPS, frost) if table.max() < frost + 8 else g.surface
        # the table gives the air 5 m up; by day the air a person or an instrument stands in is warmed by the ground below it
        near = air + 0.45 * np.maximum(surface - air, 0)
        return Sol(hour, pressure, near, surface, wind, float(self._look("gust", 0.2, 0, lat, lon, season)),
                   (np.degrees(np.arctan2(east, north)) + 180) % 360, up, light, useful, above * direct * show, sky, tau, inertia, albedo, ls,
                   bool(surface.min() <= frost + 0.1), abs(lift))

    # -- upwards ------------------------------------------------------------------------------------------------
    def column(self, lat: float, lon: float, height: float, ls: float, hour: float, *, storm: bool = False) -> dict[str, np.ndarray]:
        """Pressure, temperature, density and wind from the ground up to about 100 km above the zero level."""
        season = self._season(ls, storm)
        q = (((hour - lon / 15) % 24) / 6 - 1 / 3) % 4  # the four averages are centred on 2, 8, 14 and 20 h at longitude 0
        i, f = int(q), q - int(q)

        def at(name: str, scale: float, zero: float = 0.0) -> np.ndarray:
            v = self._look(name, scale, zero, lat, lon, season)
            return (1 - f) * v[i % 4] + f * v[(i + 1) % 4]

        t, u, v = at("high_t", 1.0, 90), at("high_u", 1.5), at("high_v", 1.5)
        base, sigma = self.field_height(lat, lon), self.t["sigma"]
        ground = float(self._look("pressure", 0.1, 0, lat, lon, season))
        p = ground * sigma
        z = base + np.r_[0, np.cumsum(GAS * (t[1:] + t[:-1]) / 2 / G * np.log(p[:-1] / p[1:]))]
        if height < z[0]:  # the place lies deeper than its field: carry the air down
            z = np.r_[height, z]
            p = np.r_[p[0] * math.exp(G * (z[1] - height) / (GAS * t[0])), p]
            t, u, v = np.r_[t[0], t], np.r_[u[0], u], np.r_[v[0], v]
        return {"height": z, "pressure": p, "temperature": t, "density": p / (GAS * t), "east": u, "north": v}
