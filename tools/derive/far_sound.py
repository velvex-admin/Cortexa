"""The air over Cape Canaveral in the night of Artemis I, from the two weather balloons around the launch (D-122).

    python tools/derive/far_sound.py <USM00074794-data.txt.zip>     # writes backend/cortexa/flight/artemis_night.json

Source: Integrated Global Radiosonde Archive, NOAA National Centers for Environmental Information, free of rights. Balloons of 15 November 2022, 23:16, and
16 November, 11:15 (UTC); the launch was at 06:47. Between them it is reckoned by time.
Stations and levels: Kellison and others, Proceedings of Meetings on Acoustics 51, 040004 (2023), figure 2. Directions read from its map.
"""

from __future__ import annotations

import io
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[2] / "backend" / "cortexa" / "flight" / "artemis_night.json"
GRID = np.arange(0.0, 32001.0, 250.0)
AFTER = (6 + 47 / 60 + 44 / 60) / (11 + 15 / 60 + 44 / 60)  # share of the time between the two balloons that had passed at the launch
STATIONS = (("C2", 12100, 180, 116.6), ("C3", 17800, 265, 112.6), ("P12", 22000, 230, 106.7), ("P11", 30400, 203, 100.4), ("R1", 31900, 270, 65.0), ("R2", 49500, 270, 80.5))


def number(line: str, a: int, b: int) -> int | None:
    v = int(line[a:b].strip() or -9999)
    return None if v in (-9999, -8888) else v


def balloon(file: Path, day: int, hour: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    warm, blows, high = [], [], []
    with zipfile.ZipFile(file) as z, z.open(z.namelist()[0]) as raw:
        on = False
        for line in io.TextIOWrapper(raw, "ascii", errors="replace"):
            if line[0] == "#":
                if on:
                    break
                on = (int(line[13:17]), int(line[18:20]), int(line[21:23]), int(line[24:26])) == (2022, 11, day, hour)
            elif on:
                p, g, t, d, s = (number(line, a, b) for a, b in ((9, 15), (16, 21), (22, 27), (40, 45), (46, 51)))
                if g is not None and p:
                    high.append((math.log(p), g))
                if g is not None and t is not None:
                    warm.append((g, t / 10 + 273.15))
                if d is not None and s is not None:
                    blows.append((p, g, d, s / 10))
    high.sort()
    level = [(g if g is not None else float(np.interp(math.log(p), [a for a, _ in high], [b for _, b in high])), d, s) for p, g, d, s in blows if g is not None or p]
    level.sort()
    warm.sort()
    a = np.radians([d for _, d, _ in level])
    s = np.array([s for _, _, s in level])
    x = [z for z, _, _ in level]
    return np.interp(GRID, [z for z, _ in warm], [t for _, t in warm]), np.interp(GRID, x, -s * np.sin(a)), np.interp(GRID, x, -s * np.cos(a))


def main() -> None:
    file = Path(sys.argv[1])
    warm, east, north = (a * (1 - AFTER) + b * AFTER for a, b in zip(balloon(file, 16, 0), balloon(file, 16, 12), strict=True))
    OUT.write_text(json.dumps({"source": "NOAA, IGRA, station USM00074794, 15 and 16 November 2022", "air": {"z": GRID.tolist(), "warm": np.round(warm, 1).tolist(), "east": np.round(east, 1).tolist(), "north": np.round(north, 1).tolist()},
                               "stations": [{"id": i, "m": m, "bearing": b, "db": d} for i, m, b, d in STATIONS]}) + "\n")
    print(AFTER)


if __name__ == "__main__":
    main()
