"""Where the worlds are and how they are turned during one flight.

The positions come from NASA's ephemerides. They are read once for the whole flight, at even steps, and joined by curves:
an hour apart the error of the Moon is below 2 cm, which no spacecraft can feel.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import spiceypy as spice
from scipy.spatial.transform import Rotation

from cortexa.astro.service import Astronomy
from cortexa.flight.gravity import field

NAIF = {"sun": 10, "earth": 399, "moon": 301, "mars": 499, "jupiter": 5}
FRAMES = {"earth": "ITRF93", "moon": "MOON_ME", "mars": "IAU_MARS"}  # maps and places; the Moon's field has its own frame
GM_SUN = 1.3271244004127942e20
GM_JUPITER = 1.26712764e17
# Inside this distance a world is the middle of the sums; outside, its parent is (Laplace's sphere of influence).
REACH = {"moon": 66.1e6, "earth": 924e6, "mars": 577e6}
PARENT = {"moon": "earth", "earth": "sun", "mars": "sun"}


def gm(world: str) -> float:
    return GM_SUN if world == "sun" else GM_JUPITER if world == "jupiter" else field(world).gm


class Sky:
    """The worlds between two moments. Times are seconds after `start`, which is in TDB seconds past J2000."""

    def __init__(self, astro: Astronomy, start: float, seconds: float, *, back: float = 0.0) -> None:
        self.start, self.seconds, self.back = start, seconds, back
        whole = seconds + back
        step = 3600.0 if whole <= 60 * 86400 else 7200.0
        n = max(int(math.ceil(whole / step)) + 2, 4)
        self.at = np.linspace(-back - step / 2, seconds + step / 2, n)

        def read() -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
            states = {b: np.array([spice.spkgeo(code, start + t, "J2000", 0)[0] for t in self.at]) * 1000.0 for b, code in NAIF.items()}
            turns = {f: np.array([spice.pxform("J2000", f, start + t) for t in self.at])
                     for f in {*FRAMES.values(), "MOON_PA"}}
            return states, turns

        states, turns = astro.run(read)
        self.ready: dict[tuple[str, int | None, tuple[str, ...]], Any] = {}  # what `coast` has made ready for the fast sums
        self._know = states
        self._plain = {w: [tuple(x) for x in v.tolist()] for w, v in states.items()}
        self._step = float(self.at[1] - self.at[0])
        self._first = float(self.at[0])
        self._turn = {}
        for f, m in turns.items():
            r = Rotation.from_matrix(m)
            between = (r[1:] * r[:-1].inv()).as_rotvec()
            # Earth turns once a day: steps of an hour stay far below half a turn, so the short way round is the right one.
            self._turn[f] = (m, between)

    def _where(self, t: float) -> tuple[int, float]:
        x = (t - self._first) / self._step
        i = min(max(int(x), 0), len(self.at) - 2)
        return i, x - i

    def place(self, world: str, t: float) -> np.ndarray:
        """From the middle of all masses, J2000, metres: a curve of third order through places and speeds."""
        i, u = self._where(t)
        a, b, h, w = self._know[world][i], self._know[world][i + 1], self._step, 1 - u
        return (1 + 2 * u) * w * w * a[:3] + u * u * (3 - 2 * u) * b[:3] + h * u * w * (w * a[3:] - u * b[3:])

    def spot(self, world: str, t: float) -> tuple[float, float, float]:
        """The same as `place`, as plain numbers: much faster inside a sum over many steps."""
        x = (t - self._first) / self._step
        i = min(max(int(x), 0), len(self._plain[world]) - 2)
        u = x - i
        w = 1 - u
        a, b = self._plain[world][i], self._plain[world][i + 1]
        p, q = (1 + 2 * u) * w * w, u * u * (3 - 2 * u)
        c, d = self._step * u * w * w, -self._step * u * u * w
        return p * a[0] + q * b[0] + c * a[3] + d * b[3], p * a[1] + q * b[1] + c * a[4] + d * b[4], p * a[2] + q * b[2] + c * a[5] + d * b[5]

    def speed(self, world: str, t: float) -> np.ndarray:
        i, u = self._where(t)
        a, b, h = self._know[world][i], self._know[world][i + 1], self._step
        return 6 * u * (1 - u) / h * (b[:3] - a[:3]) + (1 - u) * (1 - 3 * u) * a[3:] + u * (3 * u - 2) * b[3:]

    def relative(self, world: str, middle: str, t: float) -> np.ndarray:
        return self.place(world, t) - self.place(middle, t)

    def state(self, world: str, middle: str, t: float) -> np.ndarray:
        return np.concatenate([self.relative(world, middle, t), self.speed(world, t) - self.speed(middle, t)])

    def turn(self, frame: str, t: float) -> np.ndarray:
        """The matrix from the fixed stars (J2000) to a frame that turns with its world."""
        m, between = self._turn[frame]
        i, s = self._where(t)
        x, y, z = between[i]
        size = math.sqrt(x * x + y * y + z * z)
        a = size * s
        x, y, z = x / size, y / size, z / size
        c, d = math.cos(a), math.sin(a)
        e = 1 - c
        return np.array(((c + x * x * e, x * y * e - z * d, x * z * e + y * d), (y * x * e + z * d, c + y * y * e, y * z * e - x * d),
                         (z * x * e - y * d, z * y * e + x * d, c + z * z * e))) @ m[i]

    def spin(self, world: str, t: float) -> np.ndarray:
        """The turning of a world as a vector in J2000, rad/s."""
        m, between = self._turn[FRAMES[world]]
        i, _ = self._where(t)
        # The step turns the frame, so the world turns by the opposite; seen from the stars it is this.
        return -(m[i].T @ between[i]) / self._step

    def hour(self, world: str, longitude: float, t: float) -> float:
        """True solar time at a place, 0 to 24."""
        s = self.turn(FRAMES[world], t) @ self.relative("sun", world, t)
        return (12 + (longitude - math.degrees(math.atan2(s[1], s[0]))) / 15) % 24

    def season(self, t: float) -> float:
        """The season on Mars as the angle of the Sun, 0 to 360: 0 is the beginning of northern spring."""
        s = self.relative("sun", "mars", t)
        n = np.cross(s, -self.speed("mars", t) + self.speed("sun", t))
        n /= np.linalg.norm(n)
        axis = self.turn(FRAMES["mars"], t)[2]
        node = np.cross(axis, n)
        node /= np.linalg.norm(node)
        return math.degrees(math.atan2(float(np.cross(n, node) @ s), float(node @ s))) % 360
