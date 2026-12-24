"""The one tile scheme every world uses (D-54). packages/engine/src/tiling.ts is its twin.

Tiles are cut by latitude and longitude: two at level 0, and halved each level. Towards the
poles a full grid would shrink to slivers, so a tile that is already much narrower than it is
tall is halved in latitude only. How often that has happened is its `reduction`, which depends
on nothing but level and row.
"""

from __future__ import annotations

import math
from functools import lru_cache

EDITION = 2  # changes when tiles are cut differently: what was kept or prepared before is then made anew
NARROW = 0.70  # below cos 45°: at 0.71 every tile was cut twice as wide as it is tall, and half the sharpness was lost


@lru_cache(maxsize=65536)
def reduction(z: int, y: int) -> int:
    k = 0
    for i in range(z):
        row = y >> (z - i)
        lat = 90 - (row + 0.5) * 180 / 2**i
        if math.cos(math.radians(lat)) * 2**k < NARROW:
            k += 1
    return k


def columns(z: int, y: int) -> int:
    return 2 ** (z + 1 - reduction(z, y))


def exists(z: int, x: int, y: int) -> bool:
    return 0 <= z <= 24 and 0 <= y < 2**z and 0 <= x < columns(z, y)


def box(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    """North edge, west edge, height and width, in degrees."""
    tall = 180 / 2**z
    wide = tall * 2 ** reduction(z, y)
    return 90 - y * tall, -180 + x * wide, tall, wide


def meets(z: int, x: int, y: int, area: list[float]) -> bool:
    """Does the tile touch the area (south, west, north, east)?"""
    north, west, tall, wide = box(z, x, y)
    s, w, n, e = area
    return north > s and north - tall < n and west < e and west + wide > w


def at(z: int, lat: float, lon: float) -> tuple[int, int]:
    """Column and row of the tile holding a place."""
    y = min(2**z - 1, max(0, int((90 - lat) / 180 * 2**z)))
    n = columns(z, y)
    return min(n - 1, int(((lon + 180) % 360) / 360 * n)), y
