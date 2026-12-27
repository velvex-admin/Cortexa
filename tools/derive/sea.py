"""How often the December sea would let a crew capsule come down: from the hourly measurements of the buoys of NOAA (D-121).

    python tools/derive/sea.py <folder for the downloads>     # writes backend/cortexa/safety/sea.json

Limits: NASA fact sheet "Space Station Departure and Splashdown Criteria" for the Demo-2 flight, 2020: wind at most 15 ft/s, waves no steeper than 7 degrees.
The steepness follows from height and period in deep water: length = g T² / 2π, slope = atan(π H / length).
"""

from __future__ import annotations

import gzip
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# positions as NOAA gives them on the page of each station
BUOYS = {"41009": (28.508, -80.185, "Canaveral, 20 nautical miles east"), "41010": (28.86, -78.478, "Canaveral, 120 nautical miles east"), "41002": (31.743, -74.955, "South of Cape Hatteras"),
         "41001": (34.738, -72.503, "East of Cape Hatteras"), "44008": (40.5, -69.254, "Off Nantucket"), "44011": (41.088, -66.546, "Georges Bank"),
         "41047": (27.557, -71.48, "North-east of the Bahamas"), "42001": (25.922, -89.638, "Middle of the Gulf"), "42002": (25.95, -93.78, "Western Gulf"), "46011": (34.937, -120.999, "Off Santa Maria"), "46069": (33.657, -120.227, "South of Santa Rosa Island")}
YEARS = range(2014, 2025)
WIND, SLOPE = 15 * 0.3048, 7.0


def fetch(job: tuple[str, int, Path]) -> Path | None:
    id, year, folder = job
    f = folder / f"{id}h{year}.txt.gz"
    if not f.exists() or f.stat().st_size < 1000:
        subprocess.run(["curl", "-s", "-m", "90", "-o", str(f), f"https://www.ndbc.noaa.gov/data/historical/stdmet/{id}h{year}.txt.gz"], check=False)
    return f if f.exists() and f.read_bytes()[:2] == b"\x1f\x8b" else None


def december(f: Path) -> list[tuple[float, float, float]]:
    """Wind (m/s), height of the waves (m), their period (s), for every hour of December that has all three."""
    out, last = [], None
    with gzip.open(f, "rt", errors="replace") as h:
        for line in h:
            c = line.split()
            if line.startswith("#") or len(c) < 11 or c[1] != "12":
                continue
            wind, height, period = float(c[6]), float(c[8]), float(c[9])
            hour = (c[2], c[3])
            if wind >= 99 or height >= 99 or period >= 99 or period <= 0 or hour == last:
                continue
            last = hour
            out.append((wind, height, period))
    return out


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(12) as pool:
        files = [f for f in pool.map(fetch, [(b, y, folder) for b in BUOYS for y in YEARS]) if f]
    rows = []
    for id, (lat, lon, name) in BUOYS.items():
        mine = [f for f in files if f.name.startswith(id)]
        x = [q for f in mine for q in december(f)]
        if len(x) < 1500:
            print(f"{id}: only {len(x)} hours, left out")
            continue
        calm = [w <= WIND for w, _, _ in x]
        flat = [math.degrees(math.atan(math.pi * h / (9.81 * t * t / (2 * math.pi)))) <= SLOPE for _, h, t in x]
        rows.append({"id": id, "name": name, "lat": lat, "lon": lon, "hours": len(x), "years": len(mine), "wave_m": round(sum(h for _, h, _ in x) / len(x), 2), "wind_ms": round(sum(w for w, _, _ in x) / len(x), 1),
                     "wind_ok": round(sum(calm) / len(x), 3), "wave_ok": round(sum(flat) / len(x), 3), "ok": round(sum(a and b for a, b in zip(calm, flat, strict=True)) / len(x), 3)})
        print(rows[-1])
    out = Path(__file__).resolve().parents[2] / "backend/cortexa/safety/sea.json"
    out.write_text(json.dumps({"source": "NOAA National Data Buoy Center, historical standard meteorological data, Decembers of 2014 to 2024 (public domain)", "url": "https://www.ndbc.noaa.gov/historical_data.shtml",
                               "limits": "NASA, Demo-2: wind at most 15 ft/s, waves no steeper than 7 degrees", "limits_url": "https://www.nasa.gov/wp-content/uploads/2020/07/ccp_splashdown.pdf", "wind_ms": round(WIND, 2), "slope_deg": SLOPE, "buoys": rows}, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
