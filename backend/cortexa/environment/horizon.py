"""The true horizon of a place, worked out from the terrain (D-82).

From the place, rays leave in 180 directions. Along each, the ground is looked up at distances that grow by 4 % a
step, from maps whose detail suits the distance, out to where the highest mountain of that world would sink below the
horizon. The highest angle met along a ray is the horizon in that direction. The curve of the world is included; the
Moon and Mars bend light too little to matter here.
"""

from __future__ import annotations

import json
import math
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.files import write_whole
from cortexa.data.heights import N, Heights

RAYS = 180
GROWTH = 1.04
EYE = 2.0  # metres above the ground: a person's eye, the middle of a panel
FAR = {"moon": 300e3, "mars": 500e3}  # beyond this no mountain of that world rises over the curve of the ground
METHOD = 3  # change when the method changes, so that kept horizons are worked out again
AZIMUTH = np.arange(RAYS) * 360 / RAYS


@dataclass(frozen=True, slots=True)
class Horizon:
    angle: np.ndarray  # degrees above level, by direction (north, then east)
    distance: np.ndarray  # metres to the ground that forms it
    detail: float  # metres between the heights nearest to the place
    complete: bool  # were the best maps used?
    source: str = "Terrain from laser altimetry, 180 directions"

    def at(self, azimuth: np.ndarray | float) -> np.ndarray:
        return np.interp(np.asarray(azimuth) % 360, np.r_[AZIMUTH, 360], np.r_[self.angle, self.angle[0]])

    def seen(self, height: np.ndarray, azimuth: np.ndarray, radius: float) -> np.ndarray:
        """Share of a disc of this angular radius that stands above the ground (degrees)."""
        x = np.clip((np.asarray(height) - self.at(azimuth)) / radius, -1, 1)
        return 0.5 + (x * np.sqrt(1 - x * x) + np.arcsin(x)) / math.pi

    def sky(self) -> float:
        """How much of the sky a level surface sees (1 on an open plain)."""
        return float(np.mean(np.cos(np.radians(np.clip(self.angle, 0, 90))) ** 2))


AGAIN = 300.0  # s before finer maps that could not be fetched are asked for again: without a connection the same question would be answered again and again
LEVEL = Horizon(np.zeros(RAYS), np.full(RAYS, math.inf), math.inf, False, "Level horizon assumed")


def destination(lat: float, lon: float, azimuth: np.ndarray, turn: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Where a great circle arrives after an angle `turn` (radians) in a direction (degrees)."""
    la, az = math.radians(lat), np.radians(azimuth)
    s = np.clip(math.sin(la) * np.cos(turn) + math.cos(la) * np.sin(turn) * np.cos(az), -1, 1)
    dl = np.arctan2(np.sin(az) * np.sin(turn) * math.cos(la), np.cos(turn) - math.sin(la) * s)
    return np.degrees(np.arcsin(s)), (lon + np.degrees(dl) + 180) % 360 - 180


class Horizons:
    def __init__(self, folder: Path, astro: Astronomy, heights: Heights) -> None:
        self.folder, self.astro, self.heights = folder, astro, heights
        self._kept: dict[tuple, Horizon] = {}
        self._tried: dict[tuple, float] = {}  # when finer maps were last asked for in vain
        self._lock = threading.Lock()

    def known(self, body: str) -> bool:
        return body in FAR and self.heights.max_level(body) >= 0

    def at(self, body: str, lat: float, lon: float, here: bool = False) -> Horizon:
        """The horizon of a place. With `here` only maps on this computer are used, which takes a moment;
        otherwise finer ones may be fetched, which can take several seconds the first time."""
        if not self.known(body):
            return LEVEL
        key = (body, round(lat, 4), round(lon, 4))
        with self._lock:
            hit = self._kept.get(key)
        if hit and (hit.complete or here or time.monotonic() - self._tried.get(key, -1e9) < AGAIN):
            return hit
        f = self.folder / f"{body}{lat:+09.4f}{lon:+010.4f}.json"
        if f.exists():
            d = json.loads(f.read_text())
            if d.get("method") == METHOD:
                hit = Horizon(np.array(d["angle"]), np.array(d["distance"]), d["detail"], True)
        if hit is None or not (hit.complete or here):
            hit = self._work(body, lat, lon, here)
            if not here:
                self._tried[key] = time.monotonic()
            if hit.complete:
                write_whole(f, json.dumps({"method": METHOD, "detail": hit.detail, "angle": np.round(hit.angle, 3).tolist(),
                                           "distance": np.round(hit.distance).tolist()}))
        with self._lock:
            if len(self._kept) > 200:
                self._kept.clear()
            self._kept[key] = hit
        return hit

    def _work(self, body: str, lat: float, lon: float, here: bool) -> Horizon:
        radius = self.astro.constants(body)["equatorial_radius"]
        degree = math.radians(1) * radius
        best = self.heights.finest(body, lat, lon)
        gap = [180 / 2**z / (N - 1) * degree for z in range(best + 1)]  # metres between heights, level by level
        far = FAR[body]
        steps = np.geomspace(1.5 * gap[best], far, int(math.log(far / (1.5 * gap[best])) / math.log(GROWTH)))
        level = np.array([next((z for z in range(best + 1) if gap[z] <= 0.025 * d), best) for d in steps])
        turn, az = np.meshgrid(steps / radius, AZIMUTH, indexing="ij")
        la, lo = destination(lat, lon, az, turn)
        h = np.full(turn.shape, np.nan)
        missed: list[int] = []
        own, detail = math.nan, math.inf
        for z in range(best, -1, -1):  # where one level is missing, the next coarser one stands in
            want = (level[:, None] >= z) & np.isnan(h)
            if math.isnan(own):
                own = float(self.heights.scattered(body, np.array([lat]), np.array([lon]), z, here)[0])
                detail = gap[z]
            if not want.any():
                continue
            h[want] = self.heights.scattered(body, la[want], lo[want], z, here, missed)
        top, base = radius + h, radius + own + EYE
        angle = np.degrees(np.arctan2(top * np.cos(turn) - base, top * np.sin(turn)))
        angle = np.where(np.isnan(angle), -90, angle)
        i = angle.argmax(0)
        return Horizon(angle.max(0), steps[i], detail, not here and not any(z > 6 for z in missed))
