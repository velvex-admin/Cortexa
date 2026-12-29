"""How the noise of a rocket travels: weaker to the side of its loudest direction, weaker the faster the rocket flies, and bent by the air (D-122).

The air grows colder with height, and a wind that grows with height blows against the sound on one side: both bend it upward. Then the rocket stands
behind a horizon of sound, as a ship stands behind that of the Earth, until it has climbed high enough. What still reaches the ground before that is
worked out with the formula for waves behind a round horizon (Fock 1945; the same that is used for radio), with a ground that throws all sound back.
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from scipy.special import airy

from cortexa.environment import atmosphere
from cortexa.flight import waves

SPEED = 340.0  # m/s
# dB against the loudest direction, by the angle from the jet: SLS, mean of four stations 1.4 to 1.8 km away (Kellison and Gee, AIAA 2024-3033, figure 8).
# Below 20 and above 90 degrees nothing was measured there; the curve is drawn on.
AWAY = ((0, 10, 20, 30, 40, 50, 60, 65, 70, 80, 90, 100, 120, 150, 180), (-15.0, -13.0, -10.4, -6.8, -3.4, -1.2, -0.2, 0.0, -0.2, -1.9, -5.7, -8.0, -12.0, -15.0, -17.0))
THIN = 7200.0  # m in which the air falls to a third: a jet in thin air gives off less sound. An assumption of Cortexa; five far stations of Artemis I agree with it
FLIGHT = 3.0  # the sound falls with this power of the speed of the jet against the air: the law for jets much faster than sound (Ffowcs Williams 1963)
DIRS, KM = tuple(range(0, 360, 45)), (0.0, 2.0, 4.0, 7.0, 10.0, 14.0, 19.0, 25.0, 33.0, 43.0, 55.0)
HIGH = (0.0, 100.0, 300.0, 700.0, 1500.0, 3000.0, 5000.0, 8000.0, 12000.0, 17000.0, 24000.0, 35000.0, 50000.0)  # m
NIGHT_HIGH = tuple(float(x) for x in np.r_[np.arange(0.0, 6000.0, 250.0), np.arange(6000.0, 42001.0, 1000.0)])  # m, for the stations of Artemis I
FLOOR = -60.0  # dB: less is as good as nothing
STEP = 50.0
Z = np.arange(0.0, 60000.0 + STEP, STEP)
_ZEROS = np.array([1.01879297, 3.24819758, 4.82009921, 6.16330736, 7.37217726, 8.48848673, 9.53544905, 10.52766040, 11.47505663, 12.38478837, 13.26221896]) * np.exp(1j * math.pi / 3)  # where the slope of Airy's function vanishes
_TURN = np.exp(2j * math.pi / 3)
BANDS = 10 ** np.arange(0.0, 3.01, 0.1)  # Hz: thirds of an octave from 1 to 1,000


def away(angle: float | np.ndarray) -> Any:
    """dB against the loudest direction, `angle` in degrees from the jet."""
    return np.interp(angle, *AWAY)


def moving(speed: float, jet: float) -> float:
    """dB that a rocket is quieter because it flies this fast through the air."""
    return 10 * FLIGHT * math.log10(max(1 - speed / jet, 0.05))


def thin(height: float) -> float:
    return -10 / math.log(10) * max(height, 0.0) / THIN


def deeper(height: float) -> float:
    """By how much the pitch falls while the rocket climbs: in thin air the jet spreads wider before it has the pressure around it (gas of an exponent of 1.2), and a wider jet sounds deeper."""
    return float(max(atmosphere.earth(max(float(height), 0.0)).pressure / 101325.0, 1e-5) ** (1 / 2.4))


def spectrum(hz: float) -> np.ndarray:
    """dB of each third of an octave against the whole: rising with the square of the pitch below the loudest, falling with the pitch above it, as measured on SLS."""
    x = BANDS / hz
    s = -10 * np.log10(0.5 * x**-2 + 0.5 * x)
    return np.asarray(s - 10 * np.log10(np.sum(10 ** (s / 10))))


def swallowed(hz: np.ndarray, warm: float = 288.15, wet: float = 70.0) -> np.ndarray:
    """dB lost to the air itself on each kilometre near the ground (ISO 9613-1)."""
    ratio, sat = warm / 293.15, 10 ** (-6.8346 * (273.16 / warm) ** 1.261 + 4.6151)
    h = wet * sat
    oxygen = 24 + 4.04e4 * h * (0.02 + h) / (0.391 + h)
    nitrogen = ratio**-0.5 * (9 + 280 * h * math.exp(-4.170 * (ratio ** (-1 / 3) - 1)))
    f2 = hz**2
    a = 8.686 * f2 * (1.84e-11 * ratio**0.5 + ratio**-2.5 * (0.01275 * math.exp(-2239.1 / warm) / (oxygen + f2 / oxygen) + 0.1068 * math.exp(-3352.0 / warm) / (nitrogen + f2 / nitrogen)))
    return np.asarray(a * 1000)


def horizon(sound: np.ndarray) -> np.ndarray:
    """How far away, in metres, something can just be heard straight, by its height on the grid `Z`. `sound`: speed of the sound toward the ear, wind included."""
    smooth = np.convolve(np.pad(sound, 3, "edge"), np.ones(7) / 7, "valid")
    flat = np.minimum(smooth / smooth[: int(1000 / STEP)].max(), 1 - 1e-6)  # a ray that leaves the ground flat
    return np.concatenate([[0.0], np.cumsum(flat[1:] / np.sqrt(1 - flat[1:] ** 2) * STEP)])


def behind(hz: np.ndarray, metres: float, height: float, far: float) -> np.ndarray:
    """dB lost behind the horizon of sound, for each pitch. `far`: the distance at which the horizon lies for something so high."""
    if metres < 0.98 * far:
        return np.zeros(len(hz))
    h = max(height, 30.0)
    r = max(far**2 / (2 * h), 2000.0)  # the roundness of the ground that would hide it just so
    k = 2 * np.pi * hz / SPEED
    x, y = ((k * r / 2) ** (1 / 3) * metres / r)[:, None], (k * h * (2 / (k * r)) ** (1 / 3))[:, None]
    with np.errstate(all="ignore"):
        terms = np.exp(1j * x * _ZEROS) / _ZEROS * airy((_ZEROS - y) * _TURN)[0] / airy(_ZEROS * _TURN)[0]
        v = np.abs(np.sqrt(np.pi * x[:, 0]) * np.sum(terms, axis=1))
    return np.clip(20 * np.log10(np.nan_to_num(v, nan=0.0, posinf=1.0) + 1e-12), 2 * FLOOR, 0.0)


def lost(hz: float, metres: float, height: float, far: float, kept: np.ndarray | None = None) -> float:
    """dB that the whole noise loses on its way beside what distance alone takes. `kept`: what the calculation in waves gives for its tones; without it the formula is used."""
    s = spectrum(hz)
    way = waves.tone(kept, BANDS) if kept is not None else behind(BANDS, metres, height, far)
    return float(10 * np.log10(np.sum(10 ** ((s + way - swallowed(BANDS) * math.hypot(metres, height) / 1000) / 10))))


def toward(bearing: float, warm: np.ndarray, east: np.ndarray, north: np.ndarray) -> np.ndarray:
    """Speed of sound toward this direction, with the wind that blows there."""
    b = math.radians(bearing)
    return np.asarray(np.sqrt(1.4 * atmosphere.R_AIR * warm) + east * math.sin(b) + north * math.cos(b))


def tables(hz: float, wind: Any = None) -> dict[str, Any]:
    """What the player needs for the air of this day: the losses by direction, distance and height, the horizon, and the direction of the noise."""
    warm = np.array([atmosphere.earth(float(z)).temperature for z in Z])
    east, north = wind.at(Z) if wind is not None else (np.zeros(len(Z)), np.zeros(len(Z)))
    loss, far = [], []
    kept = waves.known(wind.key if wind is not None and wind.key else "still") if wind is None or wind.key else None
    for i, d in enumerate(DIRS):
        x = horizon(toward(d, warm, east, north))
        reach = [float(np.interp(h, Z, x)) for h in HIGH]
        far.append([round(q) for q in reach])
        loss.append([[round(max(lost(hz * deeper(h), 1000 * km, h, q, kept[:, i, j - 1, k] if kept is not None else None), FLOOR), 1) if km else 0.0 for k, (h, q) in enumerate(zip(HIGH, reach, strict=True))] for j, km in enumerate(KM)])
    return {"dirs": list(DIRS), "km": list(KM), "high": list(HIGH), "loss": loss, "horizon": far, "angles": list(AWAY[0]), "away": list(AWAY[1]), "power": FLIGHT, "thin": THIN, "deeper": [round(deeper(h), 3) for h in HIGH]}


# -- the night of Artemis I ------------------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def night() -> dict[str, Any]:
    """Air and stations of 16 November 2022, made by `tools/derive/far_sound.py`."""
    return dict(json.loads(Path(__file__).with_name("artemis_night.json").read_text()))


# four stations near the pad and one near the Saturn V hall: Kellison and Gee, AIAA 2024-3033; Gee and others, JASA Express Letters 3, 023601
NEAR = ({"id": "P05", "m": 1430, "bearing": 115.4, "db": 137.5}, {"id": "P06", "m": 1450, "bearing": 292.7, "db": 138.8}, {"id": "P07", "m": 1480, "bearing": 180.3, "db": 136.2}, {"id": "P09", "m": 1770, "bearing": 350.4, "db": 134.5},
        {"id": "S4", "m": 5150, "bearing": 241.0, "db": 128.0})


def stations() -> list[dict[str, Any]]:
    return [*NEAR, *night()["stations"]]


@lru_cache(maxsize=64)
def far_side(bearing: float, wind: Any = None) -> np.ndarray:
    """The horizon of sound in this direction."""
    if wind is None:
        n = night()["air"]
        return horizon(toward(bearing, *(np.interp(Z, n["z"], n[k]) for k in ("warm", "east", "north"))))
    return horizon(toward(bearing, np.array([atmosphere.earth(float(z)).temperature for z in Z]), *wind.at(Z)))


def loudest(watts: float, hz: float, jet: float, more: float, track: dict[str, np.ndarray], bearing: float, metres: float, wind: Any = None) -> tuple[float, float, float, float]:
    """The greatest level at a station on the ground, dB, when it was heard, the height of the rocket then, and the loudest pitch there. `track`: t, east, north, up (m), speed, the way the nose
    points, and `share`: how much of `watts` its engines give at that time.
    `wind`: the air of another day; None: that of the night of Artemis I."""
    x = far_side(bearing, wind)
    kept = _table(bearing, metres, wind)
    b = math.radians(bearing)
    ear = np.array([metres * math.sin(b), metres * math.cos(b), 0.0])
    best = (-math.inf, 0.0, 0.0, 0.0)
    for t, p, nose, fast, some in zip(track["t"], track["at"], track["nose"], track["speed"], track.get("share", np.ones(len(track["t"]))), strict=True):
        way = ear - p
        flat, r = float(np.hypot(way[0], way[1])), float(np.linalg.norm(way))
        angle = math.degrees(math.acos(max(-1.0, min(1.0, float(-nose @ way) / r))))
        pitch, far = hz * deeper(p[2]), float(np.interp(p[2], Z, x))
        db = 10 * math.log10(watts * some / 1e-12) - 10 * math.log10(4 * math.pi * r * r) + more + float(away(angle)) + moving(float(fast), jet) + thin(float(p[2])) + lost(pitch, flat, float(p[2]), far, kept(float(p[2])) if kept else None)
        if db > best[0]:
            best = (db, float(t) + r / SPEED, float(p[2]), pitch)
    return best


def _table(bearing: float, metres: float, wind: Any) -> Any:
    """What the calculation in waves kept for this direction and distance: a function of the height; None if there is nothing."""
    if wind is None:
        table = waves.known("artemis")
        i = next((i for i, s in enumerate(stations()) if s["m"] == metres and s["bearing"] == bearing), None)
        if table is None or i is None:
            return None
        high = np.array(NIGHT_HIGH)
        return lambda h: np.array([np.interp(h, high, t[i]) for t in table])
    table = waves.known(wind.key) if wind.key else None
    if table is None or bearing % 45:
        return None
    d, km = int(bearing % 360) // 45, metres / 1000
    grid = np.array(KM[1:])
    return lambda h: np.array([np.interp(h, HIGH, [np.interp(km, grid, t[d, :, k], left=t[d, 0, k]) for k in range(len(HIGH))]) for t in table])
