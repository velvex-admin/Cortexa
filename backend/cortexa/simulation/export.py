"""A flight for other programs: a plain table, and the orbit file (CCSDS 502.0, OEM) which professional flight programs read."""

from __future__ import annotations

import math
from collections.abc import Iterator
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError
from cortexa.flight.ascent import SHAPE, SPIN

CENTRE = {"earth": "EARTH", "moon": "MOON", "mars": "MARS"}
WHY = ("Cortexa always shows 31 December 2026; the worlds are held as they stand on 23 November 2028.",
       "The times in this file are therefore those of 2028, for which the positions of Earth, Moon and Mars are true.")


def _pieces(astro: Astronomy, f: dict[str, Any]) -> Iterator[tuple[dict[str, Any], np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Every piece of the way: seconds after lift-off, position and velocity against the stars, position on the turning world."""
    start = float(f["lift_off_et"])
    for s in f["stretches"]:
        t, path = np.asarray(s["t"], float), np.asarray(s["path"], float)
        keep = np.concatenate([[True], np.diff(t) > 1e-6])
        t, path = t[keep], path[keep]
        turn = np.array([astro.rotation(s["world"], start + x) for x in t])
        if s["frame"] == "stars":
            fixed = np.einsum("nji,nj->ni", turn, path)
            v = np.asarray(s["v"], float)[keep] if "v" in s else np.gradient(path, t, axis=0, edge_order=1)
            yield s, t, path, v, fixed
        else:
            stars = np.einsum("nij,nj->ni", turn, path)
            if "v" in s:
                spin = SPIN[s["world"]]
                v = np.einsum("nij,nj->ni", turn, np.asarray(s["v"], float)[keep] + np.stack([-spin * path[:, 1], spin * path[:, 0], 0 * t], 1))
            else:
                v = np.gradient(stars, t, axis=0, edge_order=2 if len(t) > 2 else 1)
            yield s, t, stars, v, path


def _place(world: str, p: np.ndarray) -> tuple[float, float, float]:
    """Latitude (geodetic on the Earth and on Mars' own globe by D-61), longitude and height above the reference surface."""
    a, b = SHAPE[world][:2]
    x, y, z = map(float, p)
    flat = math.hypot(x, y)
    lon = math.degrees(math.atan2(y, x))
    if world != "earth":
        lat = math.atan2(z, flat)
        r = a * b / math.hypot(b * math.cos(lat), a * math.sin(lat))
        return math.degrees(lat), lon, math.sqrt(flat * flat + z * z) - r
    e2 = 1 - (b / a) ** 2
    lat = math.atan2(z, flat * (1 - e2))
    for _ in range(6):
        n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        lat = math.atan2(z + e2 * n * math.sin(lat), flat)
    n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    c = math.cos(lat)
    return math.degrees(lat), lon, flat / c - n if c > 0.1 else abs(z) / abs(math.sin(lat)) - n * (1 - e2)


def _stamp(astro: Astronomy, et: float) -> str:
    """The moment in the time in which the positions of the worlds are given (TDB)."""
    return astro.tdb(et)


def table(astro: Astronomy, title: str, f: dict[str, Any]) -> str:
    """One line for every calculated moment. Commas between the columns, a point before the decimals."""
    out = ["seconds_after_lift_off,time_tdb,piece,world,x_km,y_km,z_km,vx_km_s,vy_km_s,vz_km_s,latitude_deg,longitude_deg,height_km,mass_kg,felt_g"]
    start = float(f["lift_off_et"])
    for s, t, r, v, fixed in _pieces(astro, f):
        name = '"' + str(s["name"]).replace('"', "'") + '"'
        n = len(s["t"])
        keep = np.concatenate([[True], np.diff(np.asarray(s["t"], float)) > 1e-6])
        mass = np.broadcast_to(np.asarray(s.get("mass", np.nan), float), (n,))[keep]
        felt = np.broadcast_to(np.asarray(s.get("g", 0.0 if s["kind"] in ("coast", "wait") else np.nan), float), (n,))[keep]
        for k in range(len(t)):
            lat, lon, high = _place(s["world"], fixed[k])
            out.append(",".join([f"{t[k]:.3f}", _stamp(astro, start + float(t[k])), name, s["world"], *(f"{x / 1000:.6f}" for x in r[k]), *(f"{x / 1000:.9f}" for x in v[k]),
                                 f"{lat:.6f}", f"{lon:.6f}", f"{high / 1000:.6f}", "" if math.isnan(mass[k]) else f"{mass[k]:.1f}", "" if math.isnan(felt[k]) else f"{felt[k]:.4f}"]))
    return "\r\n".join(out) + "\r\n"


def oem(astro: Astronomy, id: str, title: str, f: dict[str, Any], written: str) -> str:
    """The orbit ephemeris message, version 2.0, as key and value lines."""
    start = float(f["lift_off_et"])
    clean = "".join(c if c.isascii() and c.isprintable() else "-" for c in title)[:70]
    out = ["CCSDS_OEM_VERS = 2.0", *(f"COMMENT {w}" for w in WHY),
           "COMMENT Calculated by Cortexa. A plan, not a measured path. Not for judging real hardware.",
           f"CREATION_DATE = {written.replace('Z', '')[:19]}", "ORIGINATOR = CORTEXA", ""]
    for s, t, r, v, _ in _pieces(astro, f):
        if s["kind"] in ("wait", "ground") or len(t) < 2:
            continue
        first, last = _stamp(astro, start + float(t[0])), _stamp(astro, start + float(t[-1]))
        out += ["META_START", f"COMMENT {s['name']}", f"OBJECT_NAME = {clean}", f"OBJECT_ID = {id[:13]}", f"CENTER_NAME = {CENTRE[s['world']]}", "REF_FRAME = ICRF", "TIME_SYSTEM = TDB",
                f"START_TIME = {first}", f"STOP_TIME = {last}", "INTERPOLATION = HERMITE", f"INTERPOLATION_DEGREE = {3 if len(t) < 4 else 7 if len(t) > 7 else 3}", "META_STOP"]
        if "v" not in s:
            out.append("COMMENT In this piece the velocity is worked out from the positions.")
        out += [" ".join([_stamp(astro, start + float(t[k])), *(f"{x / 1000:.6f}" for x in r[k]), *(f"{x / 1000:.9f}" for x in v[k])]) for k in range(len(t))]
        out.append("")
    return "\n".join(out) + "\n"


def write(astro: Astronomy, kind: str, id: str, title: str, f: dict[str, Any], written: str) -> tuple[str, str, str]:
    """Name, content and type of the file."""
    if f.get("version") != 2:
        raise CortexaError("This flight was calculated with the old method. Fly it again, then it can be exported.")
    name = "".join(c if c.isalnum() else "-" for c in title.lower()).strip("-")[:50] or "flight"
    if kind == "table":
        return f"{name}.csv", table(astro, title, f), "text/csv"
    if kind == "orbit":
        return f"{name}.oem", oem(astro, id, title, f, written), "text/plain"
    raise CortexaError("A flight can be exported as a table or as an orbit file.")
