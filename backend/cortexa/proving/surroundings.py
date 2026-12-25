"""What a suit or a machine meets through a day: air, light and heat, at equal steps of time.

Everything comes from the one provider of conditions (D-20). A test chamber, or a case taken from a paper, is written in the
same terms, so that every calculation runs unchanged in all of them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from cortexa.environment import lunar, martian
from cortexa.environment.provider import SUNLIGHT, Environment
from cortexa.proving.physics import SIGMA

AU = 149597870700.0


@dataclass(frozen=True, slots=True)
class Course:
    """Conditions at times `t` in seconds from the beginning. Temperatures in kelvin."""

    name: str
    t: np.ndarray
    gas: str  # "co2", "air" or "" for a vacuum
    pressure: np.ndarray
    air: np.ndarray
    wind: np.ndarray
    ground: np.ndarray
    sky: np.ndarray  # W/m² of heat that comes from the sky
    beam: np.ndarray  # W/m² straight from the Sun, on a surface that faces it
    spread: np.ndarray  # W/m² of sunlight from the whole sky, on level ground
    sun: np.ndarray  # degrees above level
    albedo: float
    gravity: float
    dose: float = 0.0  # mSv a day
    notes: tuple[str, ...] = field(default_factory=tuple)
    facts: dict[str, Any] = field(default_factory=dict)
    cells: np.ndarray | None = None  # share of the light from the sky that solar cells can use; None: all of it

    def at(self, t: np.ndarray) -> Course:
        def f(v: np.ndarray) -> np.ndarray:
            return np.interp(t, self.t, v)
        return Course(self.name, t, self.gas, f(self.pressure), f(self.air), f(self.wind), f(self.ground), f(self.sky), f(self.beam),
                      f(self.spread), f(self.sun), self.albedo, self.gravity, self.dose, self.notes, self.facts, None if self.cells is None else f(self.cells))


def steady(name: str, *, hours: float = 24.0, gas: str = "", pressure: float = 0.0, air: float = 293.0, wind: float = 0.0, ground: float = 293.0,
           sky: float | None = None, beam: float = 0.0, spread: float = 0.0, sun: float = 45.0, albedo: float = 0.2, gravity: float = 9.80665,
           notes: tuple[str, ...] = (), facts: dict[str, Any] | None = None) -> Course:
    """Conditions that do not change. `sky`: temperature of the surroundings above, in kelvin; the ground's if not given."""
    t = np.array([0.0, hours * 3600])
    def same(v: float) -> np.ndarray:
        return np.full(2, float(v))
    return Course(name, t, gas, same(pressure), same(air), same(wind), same(ground), same(SIGMA * (ground if sky is None else sky) ** 4), same(beam),
                  same(spread), same(sun), albedo, gravity, 0.0, notes, facts or {})


def on_mars(env: Environment, lat: float, lon: float, *, ls: float, storm: bool = False, start: float = 8.0, gravity: float, height: float,
            horizon: Any, wind: str = "usual") -> Course:
    """Two Martian days from a local hour on. `wind`: "usual", or "gusts" for the strong wind that one reading in fifty reaches."""
    s = env.sol(lat, lon, height, 0.0, horizon, ls=ls, storm=storm)
    hours = np.linspace(start, start + 48, 48 * 6 + 1)
    def f(v: np.ndarray) -> np.ndarray:
        return np.interp(hours % 24, np.r_[s.hour, 24.0], np.r_[v, v[0]])
    beam, sun = f(s.beam), f(s.sun)
    straight = beam * np.clip(np.sin(np.radians(sun)), 0, None)
    level = f(s.light)
    spread = np.clip(level - straight, 0, None)
    cells = np.clip(np.divide(f(s.useful) - level + spread, spread, out=np.ones_like(spread), where=spread > 1e-6), 0, 1)
    blow = f(s.wind) if wind == "usual" else np.maximum(f(s.wind), s.gust)
    return Course("Mars", (hours - start) * 3600 * martian.SOL / 86400, "co2", f(s.pressure), f(s.air), blow, f(s.ground), f(s.sky), beam,
                  spread, sun, s.albedo, gravity, martian.RADIATION["dose_equivalent_msv_day"],
                  ("Averages over about 300 km; hills and craters make their own wind.",),
                  {"ls": ls, "dust": s.dust, "pressure": float(s.pressure.mean()), "coldest": float(s.air.min()), "warmest": float(s.air.max()), "start": start, "storm": storm}, cells)


def on_moon(env: Environment, lat: float, lon: float, et: float, *, horizon: Any, gravity: float) -> Course:
    """The hours that follow a moment on the Moon, up to one lunar day."""
    d = env.daylight("moon", lat, lon, et, horizon)
    g = env.moon_ground(lat, lon, d, horizon)
    t = d["times"][180:] - et
    au = d["distance"] / AU
    beam = SUNLIGHT / au**2 * np.asarray(d["seen"])[180:]
    n = len(t)
    zero = np.zeros(n)
    surface = np.r_[g["surface"], g["surface"][0]][180:180 + n]
    return Course("Moon", t, "", zero, surface, zero, surface, zero, beam, zero, np.asarray(d["height"])[180:], 0.12, gravity,
                  lunar.RADIATION["dose_equivalent_usv_h"] * 24 / 1000, ("The slope and the stones close by are not included.",),
                  {"sun": float(d["now"]), "coldest": float(surface.min()), "warmest": float(surface.max())})
