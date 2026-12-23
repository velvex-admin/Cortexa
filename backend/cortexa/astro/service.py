"""The single source of astronomical truth (D-16, D-17).

CSPICE keeps global state and is not thread-safe, so one thread owns it and everything
is queued to that thread. Internal time is TDB seconds past J2000 ("et"). Lengths are metres.
"""

from __future__ import annotations

import json
import math
import struct
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any, TypeVar

import numpy as np
import spiceypy as spice

from cortexa.astro import kernels
from cortexa.astro.bodies import BODIES, DAY, Body, children
from cortexa.core.errors import NoData, NotFound, Unavailable

T = TypeVar("T")
MAX_SAMPLES = 1500
POSITION_BOUND = 1.0  # metres of interpolation error aimed for (A3)
SPICE_ERROR = spice.exceptions.SpiceyError


class Astronomy:
    def __init__(self, datasets: Path) -> None:
        self.datasets = datasets
        self._thread = ThreadPoolExecutor(1, thread_name_prefix="spice")
        self.loaded: list[str] = []
        self.manifest = ""
        self.reload()

    # -- the one thread ------------------------------------------------------
    def run(self, f: Callable[..., T], *args: Any, **k: Any) -> T:
        return self._thread.submit(f, *args, **k).result()

    def reload(self) -> None:
        self.run(self._load)

    def _load(self) -> None:
        spice.kclear()
        self.loaded = []
        for p in kernels.present(self.datasets):
            try:
                if p.suffix in (".bsp", ".bpc"):
                    with p.open("rb") as f:
                        if f.read(4) != b"DAF/":  # the toolkit would take it for an empty text file and say nothing
                            raise spice.exceptions.SpiceyError("not a kernel")
                spice.furnsh(str(p))
            except spice.exceptions.SpiceyError:  # damaged: put it aside, and it will be fetched again
                spice.reset()
                p.replace(p.with_name(p.name + ".broken"))
                continue
            self.loaded.append(p.name)
        self.manifest = kernels.manifest_hash(self.datasets)
        self._cover.cache_clear()
        self.orbit_path.cache_clear()

    def close(self) -> None:
        self.run(spice.kclear)
        self._thread.shutdown()

    @property
    def ready(self) -> bool:
        return not kernels.missing_core(self.datasets)

    def _require(self) -> None:
        if not self.ready:
            raise Unavailable("The planet positions have not been downloaded yet.")

    # -- time ------------------------------------------------------------------
    def et(self, utc: str) -> float:
        self._require()
        return self.run(spice.str2et, utc.replace("Z", ""))

    def utc(self, et: float) -> str:
        self._require()
        return self.run(spice.et2utc, et, "ISOC", 3) + "Z"

    # -- which body, how ---------------------------------------------------------
    @staticmethod
    def body(id: str) -> Body:
        try:
            return BODIES[id]
        except KeyError:
            raise NotFound(f"There is no world called “{id}” in Cortexa.") from None

    def _code(self, b: Body) -> int:
        """The planet's own centre where a kernel has it, else its system's centre of mass."""
        if b.naif % 100 == 99 and self._cover(b.naif) is None:
            return b.naif // 100
        return b.naif

    @lru_cache(maxsize=128)
    def _cover(self, naif: int) -> tuple[float, float] | None:
        lows, highs = [], []
        for p in kernels.present(self.datasets):
            if p.suffix == ".bsp" and naif in set(spice.spkobj(str(p))):
                w = spice.spkcov(str(p), naif)
                lows.append(w[0])
                highs.append(w[-1])
        return (min(lows), max(highs)) if lows else None

    def _span(self, b: Body) -> tuple[float, float] | None:
        own = self._cover(self._code(b))
        if b.parent and b.parent != "sun":
            p = self._cover(self._code(BODIES[b.parent]))
            if own and p:
                own = (max(own[0], p[0]), min(own[1], p[1]))
        return (own[0] + 1, own[1] - 1) if own else None

    def known_until(self, id: str) -> float:
        """The last moment at which this world's position is known."""
        self._require()
        span = self.run(self._span, self.body(id))
        return span[1] if span else -math.inf

    def _frame(self, b: Body, et: float) -> str:
        if b.id == "earth":
            # measured orientation where it exists (1962–2126); the simple IAU model outside it
            return "ITRF93" if -1.19e9 < et < 3.97e9 else "IAU_EARTH"
        return b.frame

    def _state(self, b: Body, et: float, parent: str | None = None) -> np.ndarray:
        origin = BODIES[parent or b.parent or "sun"]
        try:
            s, _ = spice.spkezr(str(self._code(b)), et, "J2000", "NONE", str(self._code(origin)))
        except SPICE_ERROR as e:
            raise NoData(f"There are no positions for {b.name} on that date.") from e
        return np.asarray(s) * 1000.0

    def state(self, id: str, et: float, origin: str = "sun") -> np.ndarray:
        """Position and velocity (m, m/s, J2000 axes) of one world relative to another."""
        self._require()
        return self.run(self._state, self.body(id), et, origin)

    def _matrix(self, b: Body, et: float) -> np.ndarray:
        try:
            return np.asarray(spice.pxform(self._frame(b, et), "J2000", et))
        except SPICE_ERROR as e:
            raise NoData(f"The rotation of {b.name} is not known on that date.") from e

    def rotation(self, id: str, et: float) -> np.ndarray:
        """Body-fixed to J2000."""
        self._require()
        return self.run(self._matrix, self.body(id), et)

    # -- the catalogue of worlds -------------------------------------------------
    def catalogue(self) -> list[dict[str, Any]]:
        self._require()
        return self.run(self._catalogue)

    def _catalogue(self) -> list[dict[str, Any]]:
        out = []
        for b in BODIES.values():
            radii = [float(r) * 1000 for r in spice.bodvrd(str(b.naif), "RADII", 3)[1]]
            try:
                gm = float(spice.bodvrd(str(b.naif), "GM", 1)[1][0]) * 1e9
            except SPICE_ERROR:
                gm = None
            span = self._span(b)
            out.append({
                "id": b.id, "name": b.name, "parent": b.parent, "class": b.cls, "radii": radii, "gm": gm,
                "solid": b.solid, "atmosphere": b.atmosphere, "orbit_period": b.period, "orbit_radius": b.orbit,
                "day": b.spin, "available": span is not None,
                "coverage": [spice.et2utc(span[0], "ISOC", 0) + "Z", spice.et2utc(span[1], "ISOC", 0) + "Z"] if span else None,
                "coverage_et": list(span) if span else None,
                "source": b.kernel, "moons": [c.id for c in children(b.id)],
            })
        return out

    @lru_cache(maxsize=64)
    def constants(self, id: str) -> dict[str, Any]:
        """Size, gravity and spin of one world."""
        b = self.body(id)

        def work() -> dict[str, Any]:
            a, _, c = (float(r) * 1000 for r in spice.bodvrd(str(b.naif), "RADII", 3)[1])
            gm = float(spice.bodvrd(str(b.naif), "GM", 1)[1][0]) * 1e9
            t0 = 8.2e8  # late 2025: inside every kernel's span
            r1, r2 = self._matrix(b, t0), self._matrix(b, t0 + 60)
            d = r2 @ r1.T
            angle = math.atan2(np.linalg.norm([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / 2,
                               (np.trace(d) - 1) / 2)
            axis = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]])
            sign = 1.0 if axis @ r1[:, 2] >= 0 else -1.0
            return {"equatorial_radius": a, "polar_radius": c, "gm": gm, "spin_rate": sign * angle / 60}

        self._require()
        return self.run(work)

    # -- ephemeris windows for the engine ------------------------------------------
    @staticmethod
    def _step(b: Body, span: float = 0.0) -> float:
        """Sample spacing that keeps cubic Hermite error near the bound: h⁴·R·ω⁴/384."""
        w = 2 * math.pi / b.period
        h = (384 * POSITION_BOUND / b.orbit) ** 0.25 / w
        # moons swing their planet about: Earth monthly, Pluto by 2,100 km every 6 days
        wobble = {"earth": 6, "mars": 24, "jupiter": 5, "saturn": 8, "uranus": 8, "neptune": 8, "pluto": 4}.get(b.id, 0) * 3600
        if wobble and span / wobble < MAX_SAMPLES / 2:  # when years pass in seconds it cannot be seen
            h = min(h, wobble)
        return min(h, 5 * DAY)

    def window(self, start: float, end: float, ids: list[str] | None = None) -> bytes:
        self._require()
        return self.run(self._window, start, end, ids)

    def limits(self) -> tuple[float, float]:
        """The dates between which every world's position is known."""
        self._require()
        spans = [s for s in self.run(lambda: [self._span(b) for b in BODIES.values() if b.parent]) if s]
        return max(s[0] for s in spans), min(s[1] for s in spans)

    def _window(self, start: float, end: float, ids: list[str] | None) -> bytes:
        # a window that reaches past the known dates is cut there, so that the worlds stay until the very last day
        spans = [s for b in BODIES.values() if b.parent and (s := self._span(b))]
        lo, hi = max(s[0] for s in spans), min(s[1] for s in spans)
        if start < hi - 60 and end > lo + 60:
            start, end = max(start, lo), min(end, hi)
        header: dict[str, Any] = {
            "start": start, "end": end, "frame": "J2000", "time": "TDB seconds past J2000",
            "correction": "NONE", "manifest": self.manifest, "bodies": [],
        }
        arrays: list[np.ndarray] = []
        cursor = 0
        for b in BODIES.values():
            if ids and b.id not in ids:
                continue
            info: dict[str, Any] = {"id": b.id, "parent": b.parent}
            header["bodies"].append(info)
            span = self._span(b) if b.parent else (-math.inf, math.inf)
            if span is None or start < span[0] or end > span[1]:
                info["status"] = "no_data"
                continue
            if b.parent:
                n = max(2, math.ceil((end - start) / self._step(b, end - start)) + 1)
                if n > MAX_SAMPLES:
                    # years pass in seconds: a coarser path is still good to a few thousandths of the orbit,
                    # but a moon that goes round many times a second cannot be drawn at all
                    if (end - start) / (MAX_SAMPLES - 1) > b.period / 16:
                        info["status"] = "too_fast"
                        continue
                    n = MAX_SAMPLES
                times = np.linspace(start, end, n)
                pos = np.array([self._state(b, t) for t in times])
                info["position"] = {"count": n, "offset": cursor}
                cursor += pos.size
                arrays.append(pos.ravel())
            # turn at most a sixth of a revolution between samples so shortest-way blending is right
            m = max(2, math.ceil((end - start) / min(b.spin / 6, 5 * DAY)) + 1)
            if m > MAX_SAMPLES:
                info["spin"] = "too_fast"
                m = 0
            if m:
                quats = np.array([spice.m2q(self._matrix(b, t)) for t in np.linspace(start, end, m)])[:, [1, 2, 3, 0]]
                info["rotation"] = {"count": m, "offset": cursor}
                cursor += quats.size
                arrays.append(quats.ravel())
            info["status"] = "ok"
        return pack(header, arrays)

    @lru_cache(maxsize=256)
    def orbit_path(self, id: str, bucket: int) -> bytes:
        """One full turn sampled from the ephemeris around a moment; `bucket` counts twentieths of a turn."""
        b = self.body(id)

        def work() -> bytes:
            span = self._span(b)
            if span is None or not b.parent:
                raise NoData(f"There is no path for {b.name}.")
            mid = bucket * b.period / 20
            n = 361 if b.parent == "sun" else 241
            t = np.linspace(mid - b.period / 2, mid + b.period / 2, n)
            inside = (t >= span[0]) & (t <= span[1])
            if inside.sum() < 2:
                raise NoData(f"There is no path for {b.name} on that date.")
            t = t[inside]
            p = np.array([self._state(b, x)[:3] for x in t])
            return pack({"id": id, "start": t[0], "end": t[-1], "count": len(t), "whole": bool(inside.all())},
                        [p.ravel()])

        self._require()
        return self.run(work)

    def path(self, id: str, et: float) -> bytes:
        b = self.body(id)
        if not b.parent:
            raise NoData("The Sun has no path to draw.")
        return self.orbit_path(id, round(et / b.period * 20))

    # -- light on the ground -----------------------------------------------------------
    def sub_solar(self, id: str, et: float) -> tuple[float, float]:
        """Planetocentric latitude and east longitude directly under the Sun (geometric)."""

        def work() -> tuple[float, float]:
            b = self.body(id)
            s = self._matrix(b, et).T @ -self._state(b, et, "sun")[:3]
            return math.degrees(math.asin(s[2] / np.linalg.norm(s))), math.degrees(math.atan2(s[1], s[0]))

        self._require()
        return self.run(work)

    def sun_elevation(self, id: str, lat: float, lon: float, times: np.ndarray) -> np.ndarray:
        """Height of the Sun's centre above a level horizon, in degrees, at each time."""

        def work() -> np.ndarray:
            b, la, lo = self.body(id), math.radians(lat), math.radians(lon)
            up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
            a, _, _ = (float(r) * 1000 for r in spice.bodvrd(str(b.naif), "RADII", 3)[1])
            out = np.empty(len(times))
            for i, t in enumerate(times):
                sun = self._matrix(b, t).T @ -self._state(b, t, "sun")[:3] - up * a
                out[i] = math.degrees(math.asin(up @ sun / np.linalg.norm(sun)))
            return out

        self._require()
        return self.run(work)

    def distance_to_sun(self, id: str, et: float) -> float:
        return float(np.linalg.norm(self.state(id, et, "sun")[:3]))

    # -- eclipses ------------------------------------------------------------------------
    def eclipses(self, start: float, days: float, kind: str = "solar") -> list[dict[str, Any]]:
        self._require()
        return self.run(self._eclipses, start, days, kind)

    def _eclipses(self, start: float, days: float, kind: str) -> list[dict[str, Any]]:
        """Searches new (or full) moons for the shadow axis passing close enough.

        Uses the same geometric positions as the scene, so what is listed is what is seen.
        """
        earth, moon, sun = BODIES["earth"], BODIES["moon"], BODIES["sun"]
        re, rm, rs = 6378137.0, 1737400.0, 695700e3

        def axis(t: float) -> tuple[float, np.ndarray, np.ndarray, np.ndarray]:
            m, s = self._state(moon, t, "earth")[:3], self._state(sun, t, "earth")[:3]
            if kind == "solar":  # the Moon's shadow axis, seen from Earth's centre
                d = (m - s) / np.linalg.norm(m - s)
                along = -m @ d
                return float(np.linalg.norm(m + along * d)) if along > 0 else math.inf, m, s, d
            d = -s / np.linalg.norm(s)  # Earth's shadow axis, seen from the Moon
            along = m @ d
            return float(np.linalg.norm(m - along * d)) if along > 0 else math.inf, m, s, d

        out: list[dict[str, Any]] = []
        step = DAY / 4
        t, end = start, start + days * DAY
        prev, here = axis(t - step)[0], axis(t)[0]
        while t < end and len(out) < 12:
            nxt = axis(t + step)[0]
            if here < prev and here <= nxt and here < 5e7:
                lo, hi = t - step, t + step
                for _ in range(60):
                    a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
                    lo, hi = (lo, b) if axis(a)[0] < axis(b)[0] else (a, hi)
                best = (lo + hi) / 2
                miss, m, s, d = axis(best)
                ms, mm = np.linalg.norm(s - m), np.linalg.norm(m)
                if kind == "solar":
                    pen = rm + mm * (rs + rm) / ms
                    if miss < re + pen:
                        e = {"et": best, "utc": spice.et2utc(best, "ISOC", 0) + "Z", "kind": "partial"}
                        hit = self._axis_hit(earth, best, m, d)
                        if hit is not None:
                            umbra = rm - np.linalg.norm(hit[2] - m) * (rs - rm) / ms
                            e |= {"kind": "total" if umbra > 0 else "annular", "latitude": hit[0], "longitude": hit[1],
                                  "width_m": abs(2 * umbra)}
                        out.append(e)
                else:
                    es = np.linalg.norm(s)
                    umbra = re - mm * (rs - re) / es
                    if miss < umbra + rm:
                        out.append({"et": best, "utc": spice.et2utc(best, "ISOC", 0) + "Z",
                                    "kind": "total" if miss + rm < umbra else "partial"})
            prev, here, t = here, nxt, t + step
        return [e for e in out if e["et"] >= start]

    def _axis_hit(self, b: Body, t: float, p: np.ndarray, d: np.ndarray) -> tuple[float, float, np.ndarray] | None:
        r = self._matrix(b, t)
        k = np.array([1, 1, 6378137.0 / 6356752.3])
        q, v = (r.T @ p) * k, (r.T @ d) * k
        a, h, c = v @ v, q @ v, q @ q - 6378137.0**2
        disc = h * h - a * c
        if disc < 0:
            return None
        x = r.T @ (p + (-h - math.sqrt(disc)) / a * d)
        return math.degrees(math.atan2(x[2] / 0.99330562, math.hypot(x[0], x[1]))), math.degrees(math.atan2(x[1], x[0])), r @ x


def pack(header: dict[str, Any], arrays: list[np.ndarray]) -> bytes:
    """Header length, JSON header padded to 8 bytes, then 64-bit numbers."""
    text = json.dumps(header, separators=(",", ":")).encode()
    text += b" " * (-(len(text) + 4) % 8)
    body = np.concatenate(arrays).astype("<f8").tobytes() if arrays else b""
    return struct.pack("<I", len(text)) + text + body


def unpack(data: bytes) -> tuple[dict[str, Any], np.ndarray]:
    n = struct.unpack_from("<I", data)[0]
    return json.loads(data[4:4 + n]), np.frombuffer(data, "<f8", offset=4 + n)
