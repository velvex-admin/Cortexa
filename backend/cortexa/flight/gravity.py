"""The pull of a world that is not a perfect ball, from the published fields measured by satellites.

`gravity.json` holds the first degrees of each field: EGM2008 for Earth, GRAIL for the Moon, JGMRO-120F for Mars. The sum is
the recursion of Cunningham (Montenbruck and Gill, Satellite Orbits, 3.2), written with complex numbers and for many points at once.
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

TABLE = Path(__file__).with_name("gravity.json")
FELT = 1e-10  # terms smaller than this share of the pull are left out


class Field:
    def __init__(self, name: str, d: dict[str, Any]) -> None:
        self.name, self.model, self.source, self.frame = name, d["model"], d["source"], d["frame"]
        self.gm, self.radius, self.degree = float(d["gm"]), float(d["radius"]), int(d["degree"])
        n = self.degree
        k = np.zeros((n + 1, n + 1), complex)
        k[0, 0] = 1.0
        for a, row in enumerate(d["normalised"], 2):
            for b in range(a + 1):
                scale = math.sqrt((1 if b == 0 else 2) * (2 * a + 1) * math.factorial(a - b) / math.factorial(a + b))
                k[a, b] = complex(row[2 * b], -row[2 * b + 1]) * scale
        self.j2 = -k[2, 0].real
        a, b = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        half = np.where(b == 0, 1.0, 0.5)
        self._up = k * half  # with the row and order above
        self._down = k * 0.5 * (a - b + 2) * (a - b + 1) * (b > 0)
        self._along = k * (a - b + 1)
        self.strength = [0.0, 0.0] + [float(np.sqrt((np.abs(np.array(r)) ** 2).sum())) * (i + 1) for i, r in enumerate(d["normalised"], 2)]

    def needed(self, distance: float) -> int:
        """How many degrees matter at this distance from the centre."""
        q = self.radius / max(distance, 1.0)
        for n in range(self.degree, 1, -1):
            if self.strength[n] * q**n > FELT:
                return n
        return 0

    def pull(self, r: np.ndarray, degree: int | None = None) -> np.ndarray:
        """Acceleration in the turning frame of the world, m/s². `r` is (3,) or (3, many)."""
        n = self.needed(float(np.sqrt((r * r).sum(0)).min())) if degree is None else min(degree, self.degree)
        x, y, z = r
        d2 = x * x + y * y + z * z
        if n < 2:
            return -self.gm * r / (d2 * np.sqrt(d2))
        q = self.radius / d2
        many = np.shape(x)
        f = np.zeros((n + 2, n + 2, *many), complex)
        f[0, 0] = self.radius / np.sqrt(d2)
        flat, up, back = (x + 1j * y) * q, z * q, q * self.radius
        ones = (1,) * len(many)
        for a in range(1, n + 2):
            m = np.arange(a)
            f[a, a] = (2 * a - 1) * flat * f[a - 1, a - 1]
            f[a, :a] = ((2 * a - 1) / (a - m)).reshape(-1, *ones) * up * f[a - 1, :a]
            if a > 1:
                m = np.arange(a - 1)
                f[a, : a - 1] -= ((a + m - 1) / (a - m)).reshape(-1, *ones) * back * f[a - 2, : a - 1]
        g = self.gm / self.radius**2
        s = slice(0, n + 1)
        cut = lambda k: k[s, s].reshape(n + 1, n + 1, *ones)  # noqa: E731
        side = -(cut(self._up) * f[1:, 1:]).sum((0, 1)) + np.conj((cut(self._down)[:, 1:] * f[1:, : n]).sum((0, 1)))
        return g * np.array([side.real, side.imag, -(cut(self._along) * f[1:, : n + 1]).sum((0, 1)).real])


@lru_cache(maxsize=1)
def fields() -> dict[str, Field]:
    return {k: Field(k, v) for k, v in json.loads(TABLE.read_text()).items()}


def field(world: str) -> Field:
    return fields()[world]
