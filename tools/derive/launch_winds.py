"""The winds of December over the launch sites, from real weather balloons (D-99).

Source: Integrated Global Radiosonde Archive, version 2.2, NOAA National Centers for Environmental Information, free of rights.
Usage: python tools/derive/launch_winds.py <folder with the *-data.txt.zip files of the stations>

For every launch site the nearest station with enough soundings is taken. From thirty Decembers the average wind is made (east and north
separately), and three real soundings are picked out: they are ranked by how far their wind departs from the average between 6 and 14 km,
where the air presses hardest on a climbing rocket. The one in the middle, the one that is exceeded on one day in twenty, and the one that
is exceeded on one day in a hundred are kept as they were measured.
"""

from __future__ import annotations

import io
import json
import math
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "backend" / "cortexa" / "flight" / "winds.json"
GRID = np.arange(0.0, 30001.0, 250.0)  # metres above the sea
STATIONS = {  # site in the register: station, first year, last year
    "ksc": ("USM00074794", 1996, 2025), "ccsfs": ("USM00074794", 1996, 2025), "starbase": ("USM00072250", 1996, 2025), "vandenberg": ("USM00072393", 1996, 2025), "wallops": ("USM00072402", 1996, 2025),
    "kourou": ("FGM00081405", 1996, 2025), "andoya": ("NOM00001010", 2014, 2025), "saxavord": ("UKM00003005", 1996, 2025), "baikonur": ("KZM00038064", 2011, 2025), "vostochny": ("RSM00031510", 1996, 2025),
    "plesetsk": ("RSM00022845", 1996, 2025), "jiuquan": ("CHM00052267", 1996, 2025), "xichang": ("CHM00056571", 1996, 2025), "taiyuan": ("CHM00053772", 1996, 2025), "wenchang": ("CHM00059758", 1981, 2010),
    "wenchang-commercial": ("CHM00059758", 1981, 2010), "tanegashima": ("JAM00047827", 1996, 2025), "uchinoura": ("JAM00047827", 1996, 2025), "sriharikota": ("INM00043279", 1981, 2010), "mahia": ("NZM00093417", 1996, 2025),
    "naro": ("KSM00047158", 1996, 2025), "kii": ("JAM00047778", 1996, 2025), "kodiak": ("USM00070350", 1996, 2025), "kulasekarapattinam": ("INM00043371", 1996, 2025), "alcantara": ("BRM00082281", 1992, 2021)}


def soundings(file: Path, first: int, last: int, month: int = 12):
    """Every sounding of the month: date and rows of height, wind towards the east, wind towards the north."""
    with zipfile.ZipFile(file) as z, z.open(z.namelist()[0]) as raw:
        head, rows = None, []
        for line in io.TextIOWrapper(raw, "ascii", errors="replace"):
            if line[0] == "#":
                if head and rows:
                    yield head, rows
                year, m = int(line[13:17]), int(line[18:20])
                head = (year, m, int(line[21:23]), int(line[24:26])) if m == month and first <= year <= last else None
                rows = []
            elif head:
                p, z_, d, s = int(line[9:15]), int(line[16:21]), int(line[40:45]), int(line[46:51])
                rows.append((p, z_, d, s))
        if head and rows:
            yield head, rows


def profile(rows: list[tuple[int, int, int, int]]) -> tuple[np.ndarray, np.ndarray, float] | None:
    """The wind on the grid, or None where the sounding has gaps. Levels with wind but no height get it from their pressure."""
    known = sorted({(p, z) for p, z, _, _ in rows if p > 0 and z > -500})
    if len(known) < 6:
        return None
    lp, lz = np.log([k[0] for k in known]), np.array([k[1] for k in known], float)
    got: dict[float, tuple[float, float]] = {}
    for p, z, d, s in rows:
        if s < 0 or s > 1500 or d < 0 and s > 0:
            continue
        if z <= -500:
            if p <= 0 or not lp[0] <= math.log(p) <= lp[-1]:
                continue
            z = float(np.interp(math.log(p), lp, lz))
        a = math.radians(d if d >= 0 else 0)
        got[float(z)] = (-s / 10 * math.sin(a), -s / 10 * math.cos(a))  # the direction is where it comes from
    h = np.array(sorted(got))
    if len(h) < 12 or h[0] > 2600 or h[-1] < 20000 or np.diff(h[h < 20000]).max() > 2600:
        return None
    u, v = (np.array([got[z][i] for z in h]) for i in (0, 1))
    return np.interp(GRID, h, u), np.interp(GRID, h, v), float(h[-1])


def table(file: Path, first: int, last: int, month: int = 12) -> dict | None:
    dates, us, vs, tops = [], [], [], []
    for date, rows in soundings(file, first, last, month):
        got = profile(rows)
        if got:
            dates.append(date)
            us.append(got[0])
            vs.append(got[1])
            tops.append(got[2])
    if len(dates) < 100:
        return None
    u, v, top = np.array(us), np.array(vs), np.array(tops)
    seen = GRID[None, :] <= top[:, None] + 1
    n = np.maximum(seen.sum(0), 1)
    mu, mv = (u * seen).sum(0) / n, (v * seen).sum(0) / n
    low = np.flatnonzero(seen.sum(0) < 30)
    if len(low):
        mu[low[0]:], mv[low[0]:] = mu[low[0] - 1], mv[low[0] - 1]
    part = (GRID >= 6000) & (GRID <= 14000)
    off = np.hypot(u - mu, v - mv)[:, part].max(1)
    order = np.argsort(off)
    days = {}
    for name, share in (("middling", 0.5), ("strong", 0.95), ("strongest", 0.99)):
        i = int(order[min(round(share * (len(order) - 1)), len(order) - 1)])
        fast = int(np.argmax(np.hypot(u[i], v[i])[GRID <= 18000]))
        days[name] = {"date": "{:04d}-{:02d}-{:02d}".format(*dates[i][:3]), "hour": dates[i][3] if dates[i][3] < 24 else None, "top": round(float(min(top[i], GRID[-1]))), "off": round(float(off[i]), 1),
                      "fastest": round(float(np.hypot(u[i], v[i])[fast]), 1), "at": float(GRID[fast]), "u": np.round(u[i], 1).tolist(), "v": np.round(v[i], 1).tolist()}
    return {"soundings": len(dates), "from": min(d[0] for d in dates), "to": max(d[0] for d in dates), "u": np.round(mu, 1).tolist(), "v": np.round(mv, 1).tolist(), "days": days}


def main() -> None:
    folder = Path(sys.argv[1])
    places = {line[:11]: (float(line[12:20]), float(line[21:30]), " ".join(line[41:71].split())) for line in (folder.parent / "stations.txt").read_text().splitlines() if line[12:20].strip()}
    register = {e["id"]: e for e in json.loads((ROOT / "register" / "places-earth.json").read_text())["entries"]}
    stations, sites = {}, {}
    wanted = sorted(set(STATIONS.values()))
    with ProcessPoolExecutor(4) as many:
        made = dict(zip((w[0] for w in wanted), many.map(table, [folder / f"{w[0]}.zip" for w in wanted], [w[1] for w in wanted], [w[2] for w in wanted]), strict=True))
    for site, (id, _first, _last) in STATIONS.items():
        if id not in stations:
            t = made[id]
            if t is None:
                print(site, id, "too few soundings")
                continue
            lat, lon, name = places[id]
            stations[id] = {"name": name.title(), "latitude": lat, "longitude": lon} | t
        s, e = stations[id], register[site]
        a, b, c = math.radians(e["lat"]), math.radians(s["latitude"]), math.radians(s["longitude"] - e["lon"])
        sites[site] = {"station": id, "km": round(6371 * math.acos(min(1.0, math.sin(a) * math.sin(b) + math.cos(a) * math.cos(b) * math.cos(c))))}
        d = s["days"]
        jet = int(np.argmax(np.hypot(s["u"], s["v"])[GRID <= 18000]))
        print(f"{site:20s} {s['name'][:22]:22s} {sites[site]['km']:4d} km {s['soundings']:5d}  mean jet {math.hypot(s['u'][jet], s['v'][jet]):5.1f} at {GRID[jet] / 1000:.1f} km  " + "  ".join(f"{k} {x['date']} {x['fastest']:.0f} m/s, off {x['off']:.0f}" for k, x in d.items()))
    OUT.write_text(json.dumps({"source": "Integrated Global Radiosonde Archive 2.2, NOAA National Centers for Environmental Information", "url": "https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive",
                               "month": 12, "step": 250, "sites": sites, "stations": stations}, separators=(",", ":")))
    print(OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
