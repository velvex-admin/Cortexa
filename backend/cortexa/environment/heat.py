"""Heat moving through the ground, day after day, until every day is like the one before (D-82).

One column of soil, warmed at the top by a flux that repeats, losing heat to space, fed from below by the heat of the
world. Implicit steps, so any step length is stable; after each day the deep layers are moved to where the average
flow of heat is the same at every depth, which replaces centuries of waiting.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_banded

SIGMA = 5.670374419e-8
Property = Callable[[np.ndarray], np.ndarray]


@dataclass(frozen=True, slots=True)
class Ground:
    depth: np.ndarray  # metres, the middle of each layer
    temperature: np.ndarray  # kelvin, by time and layer; layer 0 is the surface
    rest: float  # largest difference between the last two days, kelvin

    @property
    def surface(self) -> np.ndarray:
        return self.temperature[:, 0]


def settle(absorbed: np.ndarray, period: float, depth: np.ndarray, density: np.ndarray, conductivity: Property, capacity: Property,
           *, emissivity: float, from_below: float, start: float | None = None, floor: float = 0.0,
           air: tuple[np.ndarray, np.ndarray] | None = None, days: int = 40, close: float = 0.05) -> Ground:
    """`absorbed`: W/m² taken up by the surface at equal steps of one period. `floor`: the surface cannot fall below this
    (frost of carbon dioxide holds the ground of Mars at its own temperature). `air`: W/m² per kelvin that moving air carries
    off, and its temperature, at the same times."""
    n, m = len(absorbed), len(depth)
    dt = period / n
    gap = np.diff(depth)
    thick = np.empty(m)
    thick[0], thick[1:-1], thick[-1] = gap[0] / 2, (gap[1:] + gap[:-1]) / 2, gap[-1]
    mean = max(1.0, float(np.mean(absorbed)))
    t = np.full(m, start or (mean / emissivity / SIGMA) ** 0.25 * 0.95)
    grip, around = air if air else (np.zeros(n), np.zeros(n))
    out, before = np.empty((n, m)), np.zeros((n, m))
    band = np.empty((3, m))
    rest = np.inf
    for _day in range(days):
        flow, stiff = np.zeros(m - 1), np.zeros(m - 1)
        for i in range(n):
            k = conductivity(t)
            g = 2 * k[:-1] * k[1:] / (k[:-1] + k[1:]) / gap
            c = density * capacity(t) * thick / dt
            top = t[0]
            band[0, 1:], band[0, 0] = -g, 0
            band[2, :-1], band[2, -1] = -g, 0
            band[1] = c
            band[1, :-1] += g
            band[1, 1:] += g
            band[1, 0] += 4 * emissivity * SIGMA * top**3 + grip[i]
            right = c * t
            right[0] += absorbed[i] + 3 * emissivity * SIGMA * top**4 + grip[i] * around[i]
            right[-1] += from_below
            t = solve_banded((1, 1), band, right, overwrite_b=True, check_finite=False)
            if t[0] < floor:
                t[0] = floor
            np.maximum(t, 2.0, out=t)
            out[i] = t
            flow += g * (t[1:] - t[:-1]) / n
            stiff += g / n
        rest = float(np.abs(out - before)[:, 0].max())
        before[:] = out
        if rest < close and _day > 3:
            break
        # upward flow must equal what comes from below at every depth: shift each layer against the one above it
        t = t + np.r_[0.0, np.cumsum((from_below - flow) / stiff)] * 0.9
        np.maximum(t, 5.0, out=t)
    return Ground(depth, out, rest)


def layers(skin: float, *, first: float = 0.1, growth: float = 0.2, reach: float = 8.0) -> np.ndarray:
    """Depths that start fine at the surface and grow, down to several times the depth a day's warmth reaches."""
    z, step = [0.0], skin * first
    while z[-1] < skin * reach:
        z.append(z[-1] + step)
        step *= 1 + growth
    return np.array(z)
