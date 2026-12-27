"""The thin air from 180 to 2,000 km, and how long it leaves something there (D-116)."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from cortexa.flight import decay

STANDARD = "U.S. Standard Atmosphere 1976, table I, pages 72 and 73 (NASA-TM-X-74335); below 500 km as in the lifetimes of craft"
TABLE = ((500, 5.215e-13), (550, 2.384e-13), (600, 1.137e-13), (650, 5.712e-14), (700, 3.070e-14), (750, 1.788e-14), (800, 1.136e-14), (850, 7.824e-15), (900, 5.759e-15), (950, 4.453e-15), (1000, 3.561e-15))
MEAN = 150.0  # the activity of the Sun for which the table stands; averaged over its eleven years it lies near this value
LOWS = np.array([180, 200, 225, 250, 275, 300, 325, 350, 375, 400, 430, 460, 500, 540, 580, 620, 670, 720, 780, 850, 920, 1000, 1100, 1250, 1500, 2000], float) * 1000
HIGHS = np.concatenate([LOWS, np.array([2500, 3500, 5000, 8000, 14000, 25000, 40000], float) * 1000])


def density(height: np.ndarray, flux: float = decay.FLUX) -> np.ndarray:
    """kg/m³. Above 1,000 km the table is drawn out with its last slope. The activity of the Sun shifts all heights above 500 km as it does at 500."""
    h = np.maximum(np.asarray(height, float), 100e3)
    km = h / 1000
    x, y = np.array([a for a, _ in TABLE], float), np.log([b for _, b in TABLE])
    slope = (y[-1] - y[-2]) / (x[-1] - x[-2])
    high = np.where(km <= x[-1], np.interp(km, x, y), y[-1] + slope * (km - x[-1]))
    shift = math.log(float(decay.density(np.array(500e3), flux)) / TABLE[0][1])
    return np.asarray(np.where(km < 500, decay.density(h, flux), np.exp(high + shift)))


@lru_cache(maxsize=4)
def table(flux: float = decay.FLUX) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Days until 180 km for one square metre to a kilogram, over the lowest and the highest point."""
    low, high = np.meshgrid(LOWS, HIGHS, indexing="ij")
    high = np.maximum(high, low)
    a, e = decay.RADIUS + (low + high) / 2, (high - low) / (2 * decay.RADIUS + low + high)
    day = np.zeros_like(a)
    on = a * (1 - e) - decay.RADIUS > decay.END
    k = decay.DRAG * 2 * math.pi
    for _ in range(6000):
        if not on.any():
            break
        aa, ee = a[on][:, None], e[on][:, None]
        rho = density(aa * (1 - ee * decay.COS) - decay.RADIUS, flux)
        up, down = 1 + ee * decay.COS, 1 - ee * decay.COS
        da = -k * a[on] ** 2 * (rho * up**1.5 / down**0.5).mean(1)
        de = -k * a[on] * (1 - e[on] ** 2) * (rho * np.sqrt(up / down) * decay.COS).mean(1)
        turns = 86400 / (2 * math.pi * np.sqrt(a[on] ** 3 / decay.GM))
        dive = np.abs(da * (1 - e[on]) - a[on] * de)
        step = np.minimum(4000 / (turns * dive), np.maximum(4000.0, 0.03 * a[on] * e[on]) / (turns * np.abs(da)))
        day[on] += step
        a[on], e[on] = a[on] + da * turns * step, np.maximum(e[on] + de * turns * step, 0.0)
        on = a * (1 - e) - decay.RADIUS > decay.END
    return LOWS, HIGHS, np.maximum(day, 0.01)
