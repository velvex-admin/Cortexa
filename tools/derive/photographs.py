"""Works out, for every photograph of the ground from a low orbit, the light it was taken in (decisions D-85 and D-94).

    PYTHONPATH=backend python tools/derive/photographs.py <working folder> [part of an id ...]

backend/cortexa/data/tones.json   for every 600 m of each photograph: how much brighter the ground was for each unit of slope towards the
                                  east and the north, and its mean brightness with that light divided out.

The photograph and the survey of the same ground are read on a grid of 8 m from the archives named in `catalogue/`: about 4 GB, in half an
hour to an hour. What has been worked out is kept in the working folder, so that a broken run can be started again.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy import ndimage

from cortexa.data import catalogue, rowfile
from cortexa.data.remote import Remote

OUT = Path(__file__).resolve().parents[2] / "backend/cortexa/data/tones.json"
GRID, CELL = 8.0, 600.0  # metres
BLUR, AROUND = 120.0, 350.0  # metres: slopes and brightness are compared within the first, the light is taken as the same within the second
LITTLE = 1.5e-4  # variance of the slopes below which the light of the whole photograph counts for more than that of the place


def read(remote: Remote, s: dict[str, Any], lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    parts = []
    for i in range(0, len(lat), 200):
        a = rowfile.sample(remote, s, lat[i:i + 200], lon, most=int(len(lat[i:i + 200]) * 1.6))
        parts.append(np.full((len(lat[i:i + 200]), len(lon)), np.nan, "f4") if a is None else a.astype("f4"))
    return np.concatenate(parts)


def work(remote: Remote, e: dict[str, Any]) -> dict[str, Any]:
    south, west, north, east = e["areas"][0]
    radius, wide = e["source"]["radius"], (east - west) % 360
    high, across = np.radians(north - south) * radius, np.radians(wide) * radius * np.cos(np.radians((south + north) / 2))
    nr, nc = int(high / GRID), int(across / GRID)
    lat, lon = north - (np.arange(nr) + 0.5) * (north - south) / nr, west + (np.arange(nc) + 0.5) * wide / nc
    grey, height = read(remote, e["source"], lat, lon), read(remote, catalogue.entry(e["relief"])["source"], lat, lon)
    down, p = np.gradient(height, high / nr, across / nc)
    q = -down
    ok = np.isfinite(grey) & np.isfinite(p) & np.isfinite(q)
    grey, p, q = (np.where(ok, a, 0).astype("f4") for a in (grey, p, q))
    cover = np.maximum(ndimage.gaussian_filter(ok.astype("f4"), BLUR / GRID), 1e-3)

    def mean(a: np.ndarray) -> np.ndarray:
        return ndimage.gaussian_filter(a, BLUR / GRID) / cover

    base = mean(grey)
    x, pp, qq = (np.where(ok, a, 0) for a in (grey / np.maximum(base, 1) - 1, p - mean(p), q - mean(q)))
    use = ok & (np.abs(x) < 0.8) & (np.hypot(p, q) < 0.6) & (grey > 3)
    products = [np.where(use, a, 0).astype("f4") for a in (pp * pp, pp * qq, qq * qq, pp * x, qq * x)]
    t = [float(a.sum()) for a in products]
    first = np.linalg.solve([[t[0], t[1]], [t[1], t[2]]], t[3:])  # one direction of light for all of it
    many = np.maximum(ndimage.gaussian_filter(use.astype("f4"), AROUND / GRID), 1e-3)
    a, b, c, u, v = (ndimage.gaussian_filter(m, AROUND / GRID) / many for m in products)  # and one for each place
    a, c, u, v = a + LITTLE, c + LITTLE, u + LITTLE * first[0], v + LITTLE * first[1]
    to_east, to_north = (c * u - b * v) / (a * c - b * b), (a * v - b * u) / (a * c - b * b)
    told = [1 - float((x - pp * k - qq * m)[use].var() / x[use].var()) for k, m in (first, (to_east, to_north))]
    lit = (1 + p * to_east + q * to_north) / np.sqrt(1 + p**2 + q**2)
    good = ok & (lit > 0.5) & (lit < 2) & (grey > 0.22 * base)
    rows, cols = max(1, round(high / CELL)), max(2, round(across / CELL))
    where = (np.minimum(np.arange(nr) * rows // nr, rows - 1)[:, None] * cols + np.minimum(np.arange(nc) * cols // nc, cols - 1)[None, :]).ravel()
    n = rows * cols
    have = np.bincount(where, good.ravel(), n) > 0.12 * np.bincount(where, None, n)
    near = ndimage.distance_transform_edt(~have.reshape(rows, cols), return_distances=False, return_indices=True) if have.any() else None

    def cells(a: np.ndarray, take: np.ndarray) -> list[float]:
        m = (np.bincount(where, np.where(take, a, 0).ravel(), n) / np.maximum(np.bincount(where, take.ravel(), n), 1)).reshape(rows, cols)
        return [float(w) for w in (m if near is None else m[tuple(near)]).ravel()]

    print(f"{e['id']}: brightness for each unit of slope {first[0]:.2f} to the east, {first[1]:.2f} to the north; explains {told[0]:.0%} of the contrast, place by place {told[1]:.0%}", flush=True)
    return {"rows": rows, "cols": cols, "values": [round(max(8.0, w)) for w in cells(grey / np.maximum(lit, 0.5), good)],
            "east": [round(w, 1) for w in cells(to_east, use)], "north": [round(w, 1) for w in cells(to_north, use)]}


def main(folder: Path, only: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    kept = folder / "tones.json"
    done = json.loads(kept.read_text()) if kept.exists() else {}
    remote = Remote(folder)
    for e in catalogue.of_kind("imagery"):
        if "relief" not in e or e["id"] in done or (only and not any(o in e["id"] for o in only)):
            continue
        for again in range(4):
            try:
                done[e["id"]] = work(remote, e)
                break
            except Exception as x:  # the archives rest now and then
                print(e["id"], x, flush=True)
                time.sleep(15 * (again + 1))
        kept.write_text(json.dumps(done))
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    OUT.write_text(json.dumps(dict(sorted((old | done).items())), separators=(",", ":")))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
