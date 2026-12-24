"""Cuts a small table of the air of Mars out of the OpenMARS reanalysis (decision D-85).

    python tools/derive/mars_climate.py <working folder>

OpenMARS (Holmes and others 2020, CC BY 4.0, https://doi.org/10.21954/ou.rd.24573205) joins the
measurements of the Mars Climate Sounder with a climate model: every two hours, every 5 degrees,
35 heights, eight Mars years, 73 GB. Kept from it: Mars year 30, which had no global dust storm, and the
storm of Mars year 34. Every file covers 30 sols; their average is taken for each of the
12 times of day. Needs netCDF4, which Cortexa itself does not use. Downloads about 11 GB, 1 GB at a time.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import netCDF4
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from cortexa.environment import packed  # noqa: E402

LIST = "https://api.figshare.com/v2/articles/24573205/files?page_size=1000"
OUT = Path(__file__).resolve().parents[2] / "backend/cortexa/environment/tables/mars-climate.xz"
LEVELS = [0, 6, 9, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34]


def reduce(path: Path) -> dict[str, np.ndarray]:
    with netCDF4.Dataset(path) as d:
        d.set_auto_mask(False)
        ls, t = d["Ls"][:].astype("f8"), d["time"][:].astype("f8")
        slot = np.rint((t % 1) * 12).astype(int) % 12  # time of day at longitude 0
        def by_time(v: np.ndarray) -> np.ndarray:
            return np.stack([v[slot == k].mean(0) for k in range(12)])
        u, v = d["u"][:, 0], d["v"][:, 0]
        out = {
            "ls": np.array(np.rad2deg(np.angle(np.exp(1j * np.deg2rad(ls)).mean())) % 360),
            "pressure": by_time(d["ps"][:]), "ground": by_time(d["tsurf"][:]), "air": by_time(d["temp"][:, 0]),
            "east": by_time(u), "north": by_time(v), "wind": by_time(np.hypot(u, v)), "gust": np.percentile(np.hypot(u, v), 98, axis=0),
            "dust": d["dustcol"][:].mean(0), "ice": d["co2ice"][:].mean(0),
            "sigma": d["lev"][:][LEVELS].astype("f8"),
        }
        for name, key in (("high_t", "temp"), ("high_u", "u"), ("high_v", "v")):
            a = d[key][:][:, LEVELS]
            out[name] = np.stack([a[(slot // 3) == q].mean(0) for q in range(4)])
    return out


def main(work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    files = json.load(urllib.request.urlopen(LIST))
    wanted = [f for f in files if (m := re.match(r"openmars_my(\d+)_ls(\d+)_", f["name"]))
              and (m[1] == "30" or (m[1] == "34" and 180 <= int(m[2]) < 262))]

    def one(f: dict) -> tuple[str, dict[str, np.ndarray], str]:
        kept = work / (f["name"] + ".npz")
        if not kept.exists():
            raw = work / f["name"]
            urllib.request.urlretrieve(f["download_url"], raw)
            if hashlib.md5(raw.read_bytes()).hexdigest() != f["supplied_md5"]:
                raise RuntimeError(f"{f['name']} arrived damaged")
            np.savez(kept, **reduce(raw))
            raw.unlink()
            print(f["name"], flush=True)
        return f["name"], dict(np.load(kept)), f["supplied_md5"]

    with ThreadPoolExecutor(3) as pool:
        got = list(pool.map(one, sorted(wanted, key=lambda f: f["name"])))
    table: dict[str, np.ndarray] = {}
    for tag, year in (("", "my30"), ("storm_", "my34")):
        rows = sorted((r for name, r, _ in got if f"openmars_{year}" in name), key=lambda r: float(r["ls"]))
        stack = {k: np.stack([r[k] for r in rows]) for k in rows[0]}
        mean = stack["pressure"].mean(1)
        table |= {
            f"{tag}ls": stack["ls"].astype("f4"), f"{tag}pressure": np.rint(mean * 10).astype("u2"),
            f"{tag}tide": np.rint((stack["pressure"] - mean[:, None]) * 2).clip(-127, 127).astype("i1"),
            f"{tag}ground": np.rint((stack["ground"] - 130) / 0.8).clip(0, 255).astype("u1"),
            f"{tag}air": np.rint((stack["air"] - 130) / 0.8).clip(0, 255).astype("u1"),
            f"{tag}east": np.rint(stack["east"] * 4).clip(-127, 127).astype("i1"),
            f"{tag}north": np.rint(stack["north"] * 4).clip(-127, 127).astype("i1"),
            f"{tag}wind": np.rint(stack["wind"] * 6).clip(0, 255).astype("u1"),
            f"{tag}gust": np.rint(stack["gust"] * 5).clip(0, 255).astype("u1"),
            f"{tag}dust": np.rint(stack["dust"] * 40).clip(0, 255).astype("u1"),
            f"{tag}high_t": np.rint((stack["high_t"] - 90)).clip(0, 255).astype("u1"),
            f"{tag}high_u": np.rint(stack["high_u"] / 1.5).clip(-127, 127).astype("i1"),
            f"{tag}high_v": np.rint(stack["high_v"] / 1.5).clip(-127, 127).astype("i1"),
        }
        table["sigma"] = stack["sigma"][0].astype("f8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    packed.save(OUT, table)
    print(OUT, OUT.stat().st_size, hashlib.sha256(OUT.read_bytes()).hexdigest(), len(got), "files")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
