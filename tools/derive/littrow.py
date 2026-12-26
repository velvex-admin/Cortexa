"""The ground of the valley Taurus-Littrow between the lander of Apollo 17 and two of its stops, for the comparison of `operating/drive.py`.

    PYTHONPATH=backend python tools/derive/littrow.py <folder for the map store>     # writes backend/cortexa/operating/littrow.json

Heights: LROC digital terrain model of the landing site, NASA/GSFC/Arizona State University, sampled on squares of 161 by 161 points.
Places: Haase and others, Coordinates and maps of the Apollo 17 landing site, Earth and Space Science 6 (2019), section 3.1 and tables 6 and 10.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from cortexa.data.heights import Heights
from cortexa.data.remote import Remote
from cortexa.data.tilecache import TileCache
from cortexa.operating import drive

OUT = Path(__file__).parents[2] / "backend/cortexa/operating/littrow.json"
MOON = 1737400.0
LANDER = (20.19091, 30.77168)
STOPS = {"2": (20.09916, 30.53033), "6": (20.28993, 30.79997)}

if __name__ == "__main__":
    store = Path(sys.argv[1])
    heights = Heights(store, TileCache(store / "littrow.sqlite", 10**9), Remote(store / "whole"))
    out = {}
    for name, stop in STOPS.items():
        lat, lon = (LANDER[0] + stop[0]) / 2, (LANDER[1] + stop[1]) / 2
        far = math.hypot(LANDER[0] - stop[0], (LANDER[1] - stop[1]) * math.cos(math.radians(lat))) * math.radians(1) * MOON
        wide = far * drive.ROOM
        p = heights.patch("moon", lat, lon, wide, MOON, n=drive.SIDE)
        h = np.asarray(p["height"])
        base = round(float(h.min()))
        out[name] = {"lat": lat, "lon": lon, "wide": round(wide, 2), "spacing": round(float(p["spacing_m"]), 2), "source": p["source"], "base": base, "height_dm": np.round((h - base) * 10).astype(int).tolist(), "lander": LANDER, "stop": stop}
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print(OUT, OUT.stat().st_size)
