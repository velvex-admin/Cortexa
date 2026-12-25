"""Heat through the wall of a suit: what the Sun, the ground, the sky and the air do to its outside, and how much of it passes.

The wearer is taken as an upright cylinder with a lid. The half that faces the Sun, the half in shade and the lid are worked out
apart, because each comes to a temperature of its own.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from cortexa.proving.physics import SIGMA, cooling_by_air, through
from cortexa.proving.surroundings import Course

TALL = 1.9  # m, a person in a suit


@dataclass(frozen=True, slots=True)
class Skin:
    area: float  # m² of outside, pack included
    insulation: dict[str, float]  # conductivity in a vacuum, at the pressure of Mars and at one atmosphere
    thickness: float  # m
    absorbs: float  # share of sunlight taken up
    emits: float  # share of heat radiation given off
    extra: float = 0.0  # W/K through joints, boots, gloves and the window

    @property
    def radius(self) -> float:
        return (-TALL + (TALL**2 + self.area / np.pi) ** 0.5)


@dataclass(frozen=True, slots=True)
class Passed:
    heat: np.ndarray  # W into the suit; negative when the suit loses heat
    lit: np.ndarray  # K, outside of the half in the Sun
    shade: np.ndarray  # K, outside of the half in shade
    conductance: np.ndarray  # W/m²K through the wall
    top: np.ndarray  # K, outside of the lid


def pass_through(skin: Skin, c: Course, moving: np.ndarray | float = 0.0, inside: float = 294.3, start: np.ndarray | None = None) -> Passed:
    """`moving`: how fast the wearer walks, m/s, which adds to the wind. `inside`: temperature of the inner wall, K. `start`: a first guess of the outside."""
    if len(c.t) > 2 and np.ndim(moving) == 0 and not any(np.ptp(x) for x in (c.pressure, c.air, c.wind, c.ground, c.sky, c.beam, c.spread, c.sun)):
        one = pass_through(skin, c.at(c.t[:1]), moving, inside)  # conditions held steady: one moment stands for all
        return Passed(*(np.full(len(c.t), float(x[0])) for x in (one.heat, one.lit, one.shade, one.conductance, one.top)))
    r = skin.radius
    side, lid = np.pi * r * TALL, np.pi * r * r  # one half of the side, and the lid
    height = np.radians(np.clip(c.sun, 0, 90))
    level = c.beam * np.sin(height) + c.spread
    from_ground = c.albedo * level * 0.5
    warm = 0.5 * 0.95 * SIGMA * c.ground**4 + 0.5 * c.sky
    taken = np.stack([  # W/m² that each part takes up from outside: the half in the Sun, the half in shade, the lid
        skin.absorbs * (c.beam * np.cos(height) * 2 / np.pi + 0.5 * c.spread + from_ground) + skin.emits * warm,
        skin.absorbs * (0.5 * c.spread + from_ground) + skin.emits * warm,
        skin.absorbs * level + skin.emits * c.sky,
    ])
    wind = np.sqrt(np.asarray(c.wind) ** 2 + np.asarray(moving) ** 2)
    u = through(skin.insulation, c.pressure) / skin.thickness
    if start is None and len(c.t) > 200 and np.ndim(moving) == 0:  # a few moments first: from there every minute is found in two or three steps
        few = np.unique(np.linspace(0, len(c.t) - 1, len(c.t) // 10).astype(int))
        near = pass_through(skin, c.at(c.t[few]), moving, inside, np.full((3, len(few)), 250.0))
        start = np.stack([np.interp(c.t, c.t[few], x) for x in (near.lit, near.shade, near.top)])
    t = np.full_like(taken, 250.0) if start is None else start
    for _ in range(60):
        h = cooling_by_air(c.gas, c.pressure, c.air, t, wind, 2 * r, c.gravity) if c.gas else np.zeros_like(c.t)
        wrong = taken + h * (c.air - t) + u * (inside - t) - skin.emits * SIGMA * t**4
        step = wrong / (4 * skin.emits * SIGMA * t**3 + h + u)
        t = np.maximum(t + np.clip(step, -40, 40), 40.0)
        if np.abs(step).max() < 0.01:
            break
    lit, shade, top = t
    heat = u * (side * (lit - inside) + side * (shade - inside) + lid * (top - inside))
    return Passed(heat + skin.extra * (0.5 * (lit + shade) - inside), lit, shade, u, top)
