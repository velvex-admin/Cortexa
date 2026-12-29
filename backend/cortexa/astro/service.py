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
from cortexa.astro.bodies import AU, BODIES, DAY, LIGHTS, Body, children
from cortexa.core.errors import NoData, NotFound, Unavailable

T = TypeVar("T")
MAX_SAMPLES = 1500
POSITION_BOUND = 1.0  # metres of interpolation error aimed for (A3)
SPICE_ERROR = spice.exceptions.SpiceyError


class Astronomy:
    _holder: Astronomy | None = None  # the toolkit keeps one set of files per process; this is who filled it last

    def __init__(self, datasets: Path) -> None:
        self.datasets = datasets
        self._thread = ThreadPoolExecutor(1, thread_name_prefix="spice")
        self.loaded: list[str] = []
        self.broken: list[str] = []
        self.manifest = ""
        self.reload()

    # -- the one thread ------------------------------------------------------
    def run(self, f: Callable[..., T], *args: Any, **k: Any) -> T:
        return self._thread.submit(self._mine, f, *args, **k).result()

    def _mine(self, f: Callable[..., T], *args: Any, **k: Any) -> T:
        if Astronomy._holder is not self and f != self._load:
            self._load()
        return f(*args, **k)

    def reload(self) -> None:
        self.run(self._load)

    def _load(self) -> None:
        spice.kclear()
        Astronomy._holder = self
        self.loaded = []
        self.broken = kernels.set_damaged_aside(self.datasets)  # fetched again by the setup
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
        if Astronomy._holder is self:
            self.run(spice.kclear)
            Astronomy._holder = None
        self._thread.shutdown()

    def proven(self) -> str:
        """The fingerprint of the positions in use, after looking whether their files are still the ones that were checked."""
        if kernels.touched(self.datasets):
            self.reload()
            if self.broken or not self.ready:
                raise Unavailable("A file with the positions of the worlds is damaged. Open Settings, Data, and let Cortexa fetch it again.")
        return self.manifest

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

    def tdb(self, et: float) -> str:
        """The same moment in the time of the planets (TDB), for programs that read orbit files."""
        whole = self.run(spice.timout, et, "YYYY-MM-DDTHR:MN:SC.######::TDB", 40)
        return str(whole)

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
        if id == "venus":  # no world of Cortexa (D-78): only its pull on a way to Mars is used (D-129)
            return self.run(self._venus, et)
        return self.run(self._state, self.body(id), et, origin)

    @staticmethod
    def _venus(et: float) -> np.ndarray:
        try:
            return np.asarray(spice.spkezr("2", et, "J2000", "NONE", "10")[0]) * 1000.0
        except SPICE_ERROR as e:
            raise NoData("There are no positions for Venus on that date.") from e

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
        wobble = {"earth": 6, "mars": 24}.get(b.id, 0) * 3600  # the Moon swings Earth about every month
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

    def lights(self, et: float) -> list[dict[str, Any]]:
        """The other planets as points: where they are, and how bright from each world one can stand on (magnitudes)."""

        def work() -> list[dict[str, Any]]:
            seen = {b.id: self._state(b, et, "sun")[:3] for b in BODIES.values() if b.solid}
            out = []
            for name, code, full, fade in LIGHTS:
                p = np.asarray(spice.spkpos(str(code), et, "J2000", "NONE", "10")[0]) * 1000
                r = float(np.linalg.norm(p))
                bright = {}
                for id, eye in seen.items():
                    d = float(np.linalg.norm(eye - p))
                    angle = math.degrees(math.acos(max(-1.0, min(1.0, float(-p @ (eye - p)) / (r * d)))))
                    bright[id] = round(full + 5 * math.log10(r * d / AU**2) + sum(k * angle ** (i + 1) for i, k in enumerate(fade)), 2)
                out.append({"name": name, "position": [float(v) for v in p], "magnitude": bright})
            return out

        self._require()
        return self.run(work)

    # -- light on the ground -----------------------------------------------------------
    def sub_solar(self, id: str, et: float) -> tuple[float, float]:
        """Planetocentric latitude and east longitude directly under the Sun (geometric)."""

        def work() -> tuple[float, float]:
            b = self.body(id)
            s = self._matrix(b, et).T @ -self._state(b, et, "sun")[:3]
            return math.degrees(math.asin(s[2] / np.linalg.norm(s))), math.degrees(math.atan2(s[1], s[0]))

        self._require()
        return self.run(work)

    def season(self, id: str, et: float) -> float:
        """Solar longitude in degrees: 0 at the start of northern spring, 90 at the start of northern summer."""
        self._require()
        return self.run(lambda: math.degrees(spice.lspcn(self.body(id).name.upper(), et, "NONE")))

    def track(self, id: str, lat: float, lon: float, times: np.ndarray, target: str = "sun") -> tuple[np.ndarray, np.ndarray]:
        """Height above a level horizon and direction (from north, eastward) of another world's centre, in degrees, at each time."""

        def work() -> np.ndarray:
            b, la, lo = self.body(id), math.radians(lat), math.radians(lon)
            up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
            east = np.array([-math.sin(lo), math.cos(lo), 0.0])
            own = np.stack([up, east, np.cross(up, east)])
            a = float(spice.bodvrd(str(b.naif), "RADII", 3)[1][0]) * 1000
            return np.array([own @ (self._matrix(b, t).T @ -self._state(b, t, target)[:3] - up * a) for t in times])

        self._require()
        s = self.run(work)
        return np.degrees(np.arcsin(s[:, 0] / np.linalg.norm(s, axis=1))), np.degrees(np.arctan2(s[:, 1], s[:, 2])) % 360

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


def pack(header: dict[str, Any], arrays: list[np.ndarray]) -> bytes:
    """Header length, JSON header padded to 8 bytes, then 64-bit numbers."""
    text = json.dumps(header, separators=(",", ":")).encode()
    text += b" " * (-(len(text) + 4) % 8)
    body = np.concatenate(arrays).astype("<f8").tobytes() if arrays else b""
    return struct.pack("<I", len(text)) + text + body


def unpack(data: bytes) -> tuple[dict[str, Any], np.ndarray]:
    n = struct.unpack_from("<I", data)[0]
    return json.loads(data[4:4 + n]), np.frombuffer(data, "<f8", offset=4 + n)
