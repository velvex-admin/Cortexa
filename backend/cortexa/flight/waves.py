"""Sound as waves: how much of it arrives behind hills of cold air and against the wind (D-129).

The field of a tone is carried forward step by step through the air of the day, above a ground that throws it back (parabolic equation, split step by Fourier
transform). Because the way can be walked in both directions, one calculation from the ear gives the loss for every height of the rocket. It is too slow for
each flight, so `ways.npz` holds it for every launch site and wind, made by `tools/derive/sound_ways.py`; other pitches follow from the third root, as behind a
round horizon (Fock).
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.fft import dct, idct

FILE = Path(__file__).with_name("ways.npz")
TONES = (2.5, 6.3, 16.0)  # Hz
TOP, SOFT = 72e3, 52e3  # m: end of the calculation, and where a sponge begins to swallow what goes up
STEEP = 45.0  # degrees above the horizon: from there on the way is taken as straight, and the calculation in steps is not made for it
LOUDER = 3.0  # dB: more is not believed when the air gathers the sound at one place


def carried(speeds: np.ndarray, heights: np.ndarray, hz: float, far: tuple[float, ...], high: tuple[float, ...]) -> np.ndarray:
    """dB against the same way through even air, for distances `far` and heights `high` of the rocket. `speeds` of the sound toward the ear at `heights`."""
    c0 = float(speeds[0])
    k0, long = 2 * math.pi * hz / c0, c0 / hz
    dz = min(long / 4, 60.0)
    n = int(TOP / dz)
    z = (np.arange(n) + 0.5) * dz
    bends = c0 / np.interp(z, heights, speeds) - 1
    dx = min(max(2 * long, 40.0), 150.0)
    kz = np.pi * np.arange(n) / (n * dz)
    turns = np.where(kz < k0 * math.sin(math.radians(75)), np.exp(1j * dx * (np.sqrt((k0**2 - kz**2).astype(complex)) - k0)), 0)
    sponge = np.exp(-np.clip((z - SOFT) / (TOP - SOFT), 0, 1) ** 2 * 0.0025 * dx)
    begins = np.exp(-((kz / (k0 * math.sin(math.radians(60)))) ** 8)) / np.sqrt(np.sqrt(np.maximum(k0**2 - kz**2, 1e-9)))
    steps = [max(round(x / dx), 1) for x in far]
    flat = [math.degrees(math.atan2(h, x)) for x in far for h in high]

    def walk(bend: np.ndarray) -> list[np.ndarray]:
        psi, turn, out = idct(begins, type=2).astype(complex), np.exp(1j * k0 * bend * dx) * sponge, []
        for j in range(1, max(steps) + 1):
            a = (dct(psi.real, type=2) + 1j * dct(psi.imag, type=2)) * turns
            psi = (idct(a.real, type=2) + 1j * idct(a.imag, type=2)) * turn
            if j in steps:
                out.append(np.abs(psi))
        return out
    db = []
    for p, q in zip(walk(bends), walk(np.zeros(n)), strict=True):
        w = 20 * np.log10(np.maximum(p, 1e-30) / np.maximum(q, 1e-30))
        # a rocket is no point on a grid: the mean over a few hundred metres, more the higher it is
        db.append([float(np.mean(w[np.abs(z - h) <= max(100.0, 0.05 * h)])) for h in high])
    out = np.array(db).ravel()
    return np.where(np.array(flat) > STEEP, 0.0, np.clip(out, -60.0, LOUDER)).reshape(len(far), len(high))


@lru_cache(maxsize=1)
def _kept() -> dict[str, np.ndarray]:
    if not FILE.exists():
        return {}
    with np.load(FILE) as f:
        return {k: f[k].astype(float) / 2 for k in f.files}  # kept in halves of a decibel


def known(key: str) -> np.ndarray | None:
    """dB by tone, direction or station, distance, and height; None if this air was not calculated."""
    return _kept().get(key)


def tone(kept: np.ndarray, hz: np.ndarray) -> np.ndarray:
    """dB of each pitch from those of TONES, which stand first."""
    low, high = np.log(TONES[0]), np.log(TONES[-1])
    x = np.clip(np.log(hz), low, high)
    out = np.array([np.interp(v, np.log(TONES), kept) for v in x])
    return np.where(hz > TONES[-1], np.where(out < 0, out * (hz / TONES[-1]) ** (1 / 3), out), out)
