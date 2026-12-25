"""When a place on the Moon or on Mars can speak with the Earth: the two horizons, the stations, the time of the signal, and the Sun."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import spiceypy as spice

from cortexa.astro.service import Astronomy
from cortexa.environment.horizon import LEVEL, Horizon

LIGHT = 299792458.0
QUIET = 2.0  # degrees from the Sun. With it the pauses of 28 August to 7 September 2019 and 11 to 25 November 2023 come out within a day
LOWEST = 10.0  # degrees above the horizon at which a large antenna begins to work
NETWORKS: dict[str, tuple[str, tuple[str, ...]]] = {
    "dsn": ("Deep Space Network of NASA", ("dsn-goldstone", "dsn-canberra", "dsn-madrid")),
    "estrack": ("Deep-space antennas of ESA", ("new-norcia", "cebreros", "malargue")),
    "china": ("Deep-space antennas of China", ("jiamusi", "kashgar", "neuquen")),
    "all": ("All of these together", ("dsn-goldstone", "dsn-canberra", "dsn-madrid", "new-norcia", "cebreros", "malargue", "jiamusi", "kashgar", "neuquen")),
}


@dataclass(frozen=True, slots=True)
class Links:
    t: np.ndarray  # s since the beginning, by the clock of the place
    stations: tuple[str, ...]
    up: np.ndarray  # [station, time]: can this station hear the place?
    apart: np.ndarray  # degrees between the place and the Sun, seen from the Earth
    delay: np.ndarray  # s that a signal takes one way
    height: np.ndarray  # degrees of the Earth above the level horizon of the place

    @property
    def direct(self) -> np.ndarray:
        return self.up.any(axis=0)

    @property
    def quiet(self) -> np.ndarray:
        """Too close to the Sun for commands."""
        return self.apart < QUIET


def _point(lat: float, lon: float, a: float, c: float, height: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """A place on an ellipsoid (m) and the direction that is up there, both turning with the world."""
    la, lo = np.radians(lat), np.radians(lon)
    up = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    n = a * a / np.sqrt((a * np.cos(la)) ** 2 + (c * np.sin(la)) ** 2)
    return np.array([(n + height) * up[0], (n + height) * up[1], (n * c * c / (a * a) + height) * up[2]]), up


def of(astro: Astronomy, body: str, lat: float, lon: float, et: float, seconds: float, stations: dict[str, dict[str, Any]], *, horizon: Horizon = LEVEL, step: float = 600.0) -> Links:
    t = np.arange(0, seconds + step, step)
    slow = np.arange(0, seconds + 4 * 3600, 3600.0)  # the worlds move so evenly that an hour between two places is enough

    def work() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict[str, tuple[float, float]]]:
        b, e = astro.body(body), astro.body("earth")
        radii = {id: tuple(float(r) * 1000 for r in spice.bodvrd(str(w.naif), "RADII", 3)[1][[0, 2]]) for id, w in (("body", b), ("earth", e))}
        place = np.array([astro._state(b, et + x, "earth")[:3] for x in slow])
        sun = np.array([astro._state(astro.body("sun"), et + x, "earth")[:3] for x in slow])
        return place, sun, np.array([astro._matrix(b, et + x) for x in t]), np.array([astro._matrix(e, et + x) for x in t]), radii

    astro._require()
    place, sun, turn, spin, radii = astro.run(work)

    def even(y: np.ndarray, x: np.ndarray) -> np.ndarray:
        return np.stack([np.interp(x, slow, y[:, k]) for k in range(3)], axis=1)

    far = even(place, t)
    away = np.linalg.norm(far, axis=1)
    delay = away / LIGHT
    s = even(sun, t)
    apart = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", far, s) / away / np.linalg.norm(s, axis=1), -1, 1)))

    # the Earth in the sky of the place
    here, up = _point(lat, lon, *(radii["body"][:1] * 2 if body == "moon" else radii["body"]))
    to = np.einsum("tji,tj->ti", turn, -far) - here
    to /= np.linalg.norm(to, axis=1)[:, None]
    lo = np.radians(lon)
    east = np.array([-np.sin(lo), np.cos(lo), 0.0])
    north = np.cross(up, east)
    height = np.degrees(np.arcsin(np.clip(to @ up, -1, 1)))
    way = np.degrees(np.arctan2(to @ east, to @ north)) % 360
    seen = horizon.seen(height, way, float(max(0.05, np.degrees(6.371e6 / away.mean())))) > 0.5

    # the place in the sky of each station: what a station receives at a time left the place `delay` earlier
    rows = []
    old = even(place, np.maximum(t - delay, 0.0)) if body != "moon" else far
    for e in stations.values():
        spot, top = _point(e["lat"], e["lon"], *radii["earth"], e.get("height_m") or 0.0)
        line = np.einsum("tji,tj->ti", spin, old) - spot
        high = np.degrees(np.arcsin(line @ top / np.linalg.norm(line, axis=1)))
        rows.append(seen & (np.interp(t + delay, t, high) >= LOWEST))
    return Links(t, tuple(stations), np.array(rows), apart, delay, height)


def spells(on: np.ndarray) -> list[tuple[int, int]]:
    """The stretches in which something holds, as first index and the index after the last."""
    edge = np.diff(np.r_[0, on.astype(int), 0])
    return list(zip(np.nonzero(edge == 1)[0].tolist(), np.nonzero(edge == -1)[0].tolist(), strict=True))


def elevation(astro: Astronomy, body: str, lat: float, lon: float, height: float, ets: np.ndarray) -> np.ndarray:
    """Degrees of a world's centre above the level horizon of a station on the Earth, without the air."""
    def work() -> np.ndarray:
        e, b = astro.body("earth"), astro.body(body)
        a, c = (float(r) * 1000 for r in spice.bodvrd(str(e.naif), "RADII", 3)[1][[0, 2]])
        spot, top = _point(lat, lon, a, c, height)
        out = []
        for et in ets:
            old = astro._state(b, et, "earth")[:3]
            old = astro._state(b, et - np.linalg.norm(old) / LIGHT, "sun")[:3] - astro._state(e, et, "sun")[:3]
            line = astro._matrix(e, et).T @ old - spot
            out.append(np.degrees(np.arcsin(line @ top / np.linalg.norm(line))))
        return np.array(out)

    astro._require()
    return astro.run(work)
