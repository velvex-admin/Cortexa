"""Cuts two small tables out of public archives (decision D-85).

    python tools/derive/ground.py <working folder>

mars-ground.npz   Thermal inertia and brightness of the ground of Mars, from the Thermal Emission
                  Spectrometer (Putzig and Mellon 2007, https://se.psi.edu/inertia/2007), a quarter of a degree.
moon-shadow.npz   Permanently shadowed ground at both lunar poles, 240 m (Mazarico and others 2011,
                  https://pgda.gsfc.nasa.gov/products/69).
                  Also the average height of each 5 degree field of the climate table, from the laser altimeter MOLA.
Needs tifffile, which Cortexa itself does not use.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

import numpy as np
import tifffile

OUT = Path(__file__).resolve().parents[2] / "backend/cortexa/environment/tables"
MARS = "https://se.psi.edu/inertia/2007/"
MOLA = "https://pds-geosciences.wustl.edu/mgs/mgs-m-mola-5-megdr-l3-v1/mgsl_300x/meg004/megt90n000cb.img"
MOON = "https://pgda.gsfc.nasa.gov/data/MoonIllumination/LPSR_65{}_240M_201608.TIF"


def fetch(url: str, work: Path) -> bytes:
    f = work / url.rsplit("/", 1)[1]
    if not f.exists():
        urllib.request.urlretrieve(url, f)
    return f.read_bytes()


def mars(work: Path) -> dict[str, np.ndarray]:
    def quarter(name: str) -> np.ndarray:
        a = np.frombuffer(fetch(MARS + name, work), ">i2", 7200 * 3600, 14400).reshape(3600, 7200)
        a = np.where(a > 0, a, np.nan)[::-1, ::-1]  # the file runs from the south pole and to the west
        a = np.roll(a, 3600, axis=1)  # and from the prime meridian; now from 180 degrees west
        blocks = a.reshape(720, 5, 1440, 5).transpose(0, 2, 1, 3).reshape(720, 1440, 25)
        out = np.full((720, 1440), np.nan)
        good = np.isfinite(blocks).any(2)
        out[good] = np.nanmedian(blocks[good], axis=1)
        rows = np.where(good.all(1))[0]
        return out[np.clip(np.arange(720), rows[0], rows[-1])]

    high = np.frombuffer(fetch(MOLA, work), ">i2").reshape(720, 1440).astype(float)
    high = np.roll(high, 720, axis=1)  # from the prime meridian; now from 180 degrees west
    # a field of the climate table reaches 2.5 degrees to each side of its middle, and the middles start at 180 degrees west
    relief = np.roll(high, 10, axis=1).reshape(36, 20, 72, 20).mean((1, 3))
    inertia, bright = quarter("NBmap2007.bin"), quarter("AlbMY24map.bin") / 1e4
    return {"inertia": np.rint(np.log(inertia / 5) / np.log(1000) * 255).astype("u1"), "albedo": np.rint(bright * 600).clip(0, 255).astype("u1"),
            "relief": np.rint(relief).astype("<i2")}


def moon(work: Path) -> dict[str, np.ndarray]:
    out = {}
    for pole in "SN":
        url = MOON.format(pole)
        fetch(url, work)
        out[pole] = np.packbits(tifffile.imread(work / url.rsplit("/", 1)[1]) > 0)
    return out


def main(work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, make in (("mars-ground", mars), ("moon-shadow", moon)):
        f = OUT / f"{name}.npz"
        np.savez_compressed(f, **make(work))
        print(f.name, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest())


if __name__ == "__main__":
    main(Path(sys.argv[1]))
