"""The bridge to `swift.c`: the same sums as in `coast`, `gravity`, `sky` and `ascent`, twenty times faster (D-95).

What is meant stands in Python. If the compiled file is missing, does not belong to this version or does not fit this computer,
Cortexa calculates in Python; the results are the same up to rounding (`tests/backend/test_swift.py`).
"""

from __future__ import annotations

import ctypes
import hashlib
import os
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
from scipy.integrate import DOP853
from scipy.integrate._ivp import dop853_coefficients as numbers
from scipy.integrate._ivp.rk import Dop853DenseOutput

from cortexa.flight import wind
from cortexa.flight.gravity import field

if TYPE_CHECKING:
    from cortexa.flight.ascent import Problem
    from cortexa.flight.recover import Fall
    from cortexa.flight.sky import Sky

HERE = Path(__file__).parent
REAL, WHOLE, AT = ctypes.c_double, ctypes.c_long, ctypes.c_void_p


class World(ctypes.Structure):
    _fields_ = [("gm", REAL), ("radius", REAL), ("degree", WHOLE), ("cap", WHOLE), ("strength", AT), ("terms", AT), ("first", REAL), ("step", REAL), ("moments", WHOLE),
                ("turn", AT), ("between", AT), ("here", AT), ("others", WHOLE), ("there", AT * 5), ("pulls", REAL * 5)]


class Tableau(ctypes.Structure):
    _fields_ = [(n, AT) for n in ("A", "B", "C", "E3", "E5", "D")]


class Rise(ctypes.Structure):
    _fields_ = [*((n, REAL) for n in ("gm", "j2", "re", "omega", "a_e", "flat", "frontal")), *((n, REAL * 3) for n in ("up0", "east", "north", "start_r", "start_v")),
                *((n, REAL) for n in ("steer", "span", "rise", "leaning", "blend", "last_light", "zero", "r_goal", "apoapsis")), ("air_last", WHOLE), ("air_top", REAL), ("air_step", REAL),
                ("rho", AT), ("press", AT), ("sound", AT), ("moments", WHOLE), ("at", AT), ("mass", AT), ("thrust", AT), ("area", AT), ("pieces", WHOLE), ("starts", AT), ("ends", AT), ("has_air", WHOLE), ("blows", WHOLE), ("wind_e", AT), ("wind_n", AT), ("lift", REAL)]


class Down(ctypes.Structure):
    _fields_ = [*((n, REAL) for n in ("gm", "j2", "re", "spin", "a", "b", "area", "one", "loss", "flow", "ground", "dry", "slow", "hard")), ("layers", WHOLE), ("z", AT), ("log", AT), ("temp", AT),
                ("gas", REAL), ("gamma", REAL), ("fade", REAL), ("first", WHOLE), ("land", WHOLE), ("share", REAL), ("blows", WHOLE), ("wind_e", AT), ("wind_n", AT)]


@lru_cache(maxsize=1)
def library() -> ctypes.CDLL | None:
    if os.environ.get("CORTEXA_PLAIN"):
        return None
    try:
        lib = ctypes.CDLL(str(HERE / "_swift.so"))
        lib.swift_mark.restype = ctypes.c_char_p
        if lib.swift_mark() != b"swift:" + hashlib.sha256((HERE / "swift.c").read_bytes()).hexdigest()[:16].encode():
            return None
    except (OSError, AttributeError):
        return None
    lib.swift_pull.argtypes = [AT, REAL, AT, AT]
    lib.swift_pull.restype = None
    lib.swift_step.argtypes = [AT, AT, *[AT] * 5, REAL, REAL, REAL, REAL, AT]
    lib.swift_curve.argtypes = [AT, AT, REAL, REAL, *[AT] * 5]
    lib.swift_curve.restype = None
    lib.swift_climb.argtypes = [AT, WHOLE, AT, REAL, WHOLE, AT, AT]
    lib.swift_climb.restype = None
    lib.swift_down.argtypes = [AT, AT, REAL, REAL]
    lib.swift_down.restype = None
    lib.swift_burn.argtypes = [AT, AT, REAL, WHOLE, REAL, AT, REAL]
    lib.swift_burn.restype = None
    lib.swift_last.argtypes = [AT, AT]
    lib.swift_last.restype = REAL
    return lib


def _hold(a: Any) -> np.ndarray:
    return np.ascontiguousarray(a, dtype=np.float64)


@lru_cache
def _field(world: str) -> tuple[np.ndarray, np.ndarray]:
    f = field(world)
    n = f.degree + 1
    terms = np.zeros((n, n, 6))
    for a, row in enumerate(f._terms):
        for b, three in enumerate(row):
            terms[a, b] = [x for c in three for x in (complex(c).real, complex(c).imag)]
    return _hold(f.strength), terms


@lru_cache(maxsize=1)
def _tableau() -> tuple[Tableau, list[np.ndarray]]:
    kept = [_hold(getattr(numbers, n)) for n in ("A", "B", "C", "E3", "E5", "D")]
    return Tableau(*(a.ctypes.data for a in kept)), kept


class Pull:
    """All gravity around one world during one flight."""

    def __init__(self, lib: ctypes.CDLL, sky: Sky, middle: str, others: tuple[str, ...], strength: dict[str, float], frame: str | None, detail: int | None) -> None:
        w = self.world = World()
        self.lib = lib
        self.kept: list[np.ndarray] = []

        def keep(a: Any) -> int:
            self.kept.append(_hold(a))
            return int(self.kept[-1].ctypes.data)

        w.gm = strength[middle]
        w.cap = -1 if detail is None else detail
        if frame is not None:
            f = field(middle)
            size, terms = _field(middle)
            w.radius, w.degree, w.strength, w.terms = f.radius, f.degree, keep(size), keep(terms)
            m, between = sky._turn[frame]
            w.turn, w.between = keep(m), keep(between)
        w.first, w.step, w.moments = sky._first, sky._step, len(sky.at)
        w.here, w.others = keep(sky._know[middle]), len(others)
        for i, o in enumerate(others):
            w.there[i], w.pulls[i] = keep(sky._know[o]), strength[o]
        self.at = ctypes.addressof(w)
        self._r, self._a = np.zeros(3), np.zeros(3)
        self._from, self._to = self._r.ctypes.data, self._a.ctypes.data

    def __call__(self, t: float, r: np.ndarray) -> np.ndarray:
        self._r[:] = r
        self.lib.swift_pull(self.at, t, self._from, self._to)
        return self._a.copy()


class Steps(DOP853):  # type: ignore[misc]
    """SciPy's method of Dormand and Prince, with the steps themselves taken in C. Choosing, watching and joining them stays with SciPy."""

    def __init__(self, fun: Any, t0: float, y0: np.ndarray, t_bound: float, pull: Pull, **options: Any) -> None:
        super().__init__(fun, t0, y0, t_bound, **options)
        self.pull = pull
        self.tableau = _tableau()[0]
        self.K_extended = np.zeros((16, 6))
        self.K = self.K_extended[:13]
        self._atol = _hold(np.broadcast_to(self.atol, 6))
        self._io, self._y, self._f, self._old, self._F = np.zeros(3), _hold(self.y).copy(), _hold(self.f).copy(), np.zeros(6), np.zeros((7, 6))
        self._places = [a.ctypes.data for a in (self._io, self._y, self._f, self._old, self.K_extended)]
        self._where, self._limits, self._curve = ctypes.addressof(self.tableau), self._atol.ctypes.data, self._F.ctypes.data

    def _step_impl(self) -> tuple[bool, str | None]:
        self._io[0], self._io[1] = self.t, self.h_abs
        if not self.pull.lib.swift_step(self.pull.at, self._where, *self._places, float(self.direction), float(self.t_bound), float(self.max_step), float(self.rtol), self._limits):
            return False, self.TOO_SMALL_STEP
        self.y_old, self.y, self.f = self.y, self._y.copy(), self._f.copy()
        self.t, self.h_abs, self.h_previous = float(self._io[0]), float(self._io[1]), float(self._io[2])
        return True, None

    def _dense_output_impl(self) -> Dop853DenseOutput:
        _, y, f, old, K = self._places
        self.pull.lib.swift_curve(self.pull.at, self._where, float(self.t_old), self.h_previous, y, f, old, K, self._curve)
        return Dop853DenseOutput(self.t_old, self.t, self.y_old, self._F.copy())


def climb(p: Problem, xs: np.ndarray, stop: np.ndarray, fine: float, watch: bool) -> dict[str, np.ndarray] | None:
    """`Problem.run` without the log. None: calculate it in Python."""
    lib = library()
    if lib is None:
        return None
    made = getattr(p, "_swift", None)
    if made is None:
        cuts, t = p._cuts(), p.table
        kept = [_hold(a) for a in (t.at, t.mass, t.thrust, t.area, [c.start for c in cuts], [c.end for c in cuts])]
        air = [_hold(a) for a in (p.air.rho, p.air.p, p.air.sound)] if p.air.top else []
        blow = [_hold(p.wind.east), _hold(p.wind.north)] if p.wind is not None else []
        three = REAL * 3
        r = Rise(p.gm, p.j2, p.re, float(p.omega[2]), p.a_e, p.flat, p.rocket.frontal, three(*p.up0), three(*p.east), three(*p.north), three(*p.start_r), three(*p.start_v),
                 p.steer, p.span, p.rise, p.leaning, p.BLEND, t.last_light, p.zero, p.r_goal, -1.0 if p.goal.apoapsis is None else p.goal.apoapsis,
                 p.air.last if air else 0, float(p.air.top or 0.0), p.air.STEP, *([a.ctypes.data for a in air] or [None] * 3), len(kept[0]), *(a.ctypes.data for a in kept[:4]), len(cuts),
                 kept[4].ctypes.data, kept[5].ctypes.data, int(p.has_air), len(blow[0]) if blow else 0, *([a.ctypes.data for a in blow] or [None] * 2), wind.LIFT)
        made = p._swift = (r, kept, air, blow)
    n = xs.shape[1]
    x, s, out = _hold(xs), _hold(stop), np.zeros((12, n))
    lib.swift_climb(ctypes.byref(made[0]), n, x.ctypes.data, fine, int(watch), s.ctypes.data, out.ctypes.data)
    return {"r": out[:3], "v": out[3:6], "t": out[6], "low": out[7], "found": out[8], "at": out[9:]}


State = tuple[float, ...]


class Falling:
    """`recover.Fall` in C: the same steps, without keeping them."""

    def __init__(self, lib: ctypes.CDLL, f: Fall, slow: float, hard: float) -> None:
        a = f.air
        self.lib = lib
        self.kept = [_hold(x) for x in (a.z, a.log, a.t)] if a else []
        self.blow = [_hold(f.wind.east), _hold(f.wind.north)] if f.wind else []
        self.it = Down(f.gm, f.j2, f.re, f.spin, f.a, f.b, f.area, f.one, f.loss, f.flow, f.ground, f.stage.dry, slow, hard, len(self.kept[0]) if a else 0, *([k.ctypes.data for k in self.kept] or [None] * 3),
                       a.gas if a else 0.0, a.gamma if a else 1.4, a.fade if a else 0.0, 0, 1, 1.0, len(self.blow[0]) if self.blow else 0, *([b.ctypes.data for b in self.blow] or [None] * 2))
        self.at = ctypes.addressof(self.it)
        self.io, self.aim = np.zeros(10), np.zeros(3)
        self._io, self._aim = self.io.ctypes.data, self.aim.ctypes.data

    def _put(self, y: State, t: float) -> None:
        self.io[:7], self.io[7] = y, t

    def _got(self) -> tuple[State, float, float, float]:
        x = self.io.tolist()
        return tuple(x[:7]), x[7], x[8], x[9]

    def down(self, y: State, t: float, to: float, press: float) -> tuple[State, float, float, float]:
        self._put(y, t)
        self.lib.swift_down(self.at, self._io, to, press)
        return self._got()

    def burn(self, y: State, t: float, seconds: float, n: int, share: float, aim: tuple[float, float, float] | None, step: float) -> tuple[State, float]:
        self._put(y, t)
        if aim:
            self.aim[:] = aim
        self.lib.swift_burn(self.at, self._io, seconds, n, share, self._aim if aim else None, step)
        return self._got()[:2]

    def last(self, y: State, t: float, land: tuple[int, float], first: int) -> tuple[State, float, float, float, float]:
        self.it.land, self.it.share = land
        self.it.first = first
        self._put(y, t)
        lit = self.lib.swift_last(self.at, self._io)
        return (*self._got(), lit)
