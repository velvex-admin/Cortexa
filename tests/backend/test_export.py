"""A flight handed to other programs: read back as a stranger would, with the positions of the worlds and nothing else (errors E5 and E6)."""

from __future__ import annotations

import csv
import io

import numpy as np
import pytest
from conftest import needs_data

from cortexa.astro import frozen
from cortexa.core.errors import CortexaError
from cortexa.flight import plan as flight_plan
from cortexa.flight.ways import ways
from cortexa.industry.register import register
from cortexa.simulation import export

pytestmark = needs_data


@pytest.fixture(scope="module")
def moon(shared):
    r = register()
    rocket = {"entry": r.get("falcon-heavy"), "engines": {s["engine"]: r.get(s["engine"]) for s in r.get("falcon-heavy")["stages"]}}
    f = flight_plan.fly(shared.astro, shared.astro.et(frozen.ARRANGEMENT), {"rocket": rocket, "pad": {"world": "earth", "latitude": 28.608, "longitude": -80.604, "height": 3}, "payload_kg": 5000,
                                                                          "steps": [{"do": "leave", "world": "moon", "days": 3.5, "height_km": 500, "pass": True}]})
    assert f["ok"], f["why"]
    return f


def segments(text: str) -> list[dict]:
    """A reader of the standard's key and value form, written from the standard and not from the writer."""
    out: list[dict] = []
    inside = False
    for line in text.splitlines():
        if line == "META_START":
            out.append({"rows": []})
            inside = True
        elif line == "META_STOP":
            inside = False
        elif line.startswith("COMMENT") or not line.strip():
            continue
        elif inside:
            k, v = line.split(" = ", 1)
            out[-1][k] = v
        elif out:
            t, *n = line.split()
            assert len(n) == 6
            out[-1]["rows"].append((t, *map(float, n)))
    return out


def test_the_orbit_file_agrees_with_the_positions_of_the_worlds(shared, moon):
    text = export.oem(shared.astro, "01a2a9a8-d154-7840", "To the Moon", moon, "2026-12-24T20:00:00Z")
    assert text.startswith("CCSDS_OEM_VERS = 2.0\n") and "31 December 2026" in text
    parts = segments(text)
    assert {p["CENTER_NAME"] for p in parts} == {"EARTH", "MOON"} and all(p["REF_FRAME"] == "ICRF" and p["TIME_SYSTEM"] == "TDB" for p in parts)

    def et(s: str) -> float:
        return shared.astro.et(s.replace("T", " ") + " TDB")

    for p in parts:
        assert p["START_TIME"] == p["rows"][0][0] and p["STOP_TIME"] == p["rows"][-1][0]
        times = [r[0] for r in p["rows"]]
        assert times == sorted(times) and len(set(times)) == len(times)
    # where the count changes from the Earth to the Moon the craft must be at one and the same place
    k = next(i for i, p in enumerate(parts) if p["CENTER_NAME"] == "MOON")
    a, b = parts[k - 1]["rows"][-1], parts[k]["rows"][0]
    assert abs(et(a[0]) - et(b[0])) < 1e-3
    m = shared.astro.state("moon", et(b[0]), "earth") / 1000
    assert np.linalg.norm(np.array(a[1:4]) - np.array(b[1:4]) - m[:3]) < 0.01  # km
    assert np.linalg.norm(np.array(a[4:]) - np.array(b[4:]) - m[3:]) < 1e-5  # km/s
    # the climb ends in the stars where the coast begins
    climb, coast = parts[0]["rows"][-1], parts[1]["rows"][0]
    assert np.linalg.norm(np.array(climb[1:4]) - np.array(coast[1:4])) < 0.1 and np.linalg.norm(np.array(climb[4:]) - np.array(coast[4:])) < 0.01


def test_the_table_begins_at_the_pad(shared, moon):
    rows = list(csv.DictReader(io.StringIO(export.table(shared.astro, "To the Moon", moon))))
    first, top = rows[0], [r for r in rows if r["world"] == "moon"]
    assert abs(float(first["latitude_deg"]) - 28.608) < 1e-4 and abs(float(first["longitude_deg"]) + 80.604) < 1e-4 and float(first["height_km"]) < 0.05
    assert len(rows) > 400 and min(float(r["height_km"]) for r in top) == pytest.approx(500, abs=15)


def test_an_old_flight_is_refused(shared):
    with pytest.raises(CortexaError, match="old method"):
        export.write(shared.astro, "orbit", "x", "x", {"version": 1}, "2026-12-24T20:00:00Z")


@pytest.mark.parametrize("world", ["moon", "mars"])
def test_the_length_of_the_way_against_flown_missions(shared, world):
    w = ways(shared.astro, world, shared.astro.et(frozen.ARRANGEMENT))
    at = {d: i for i, d in enumerate(w["days"])}
    if world == "moon":
        # Apollo 11 left with 35,545.6 ft/s at 180.6 nautical miles, the energy of 3,159 m/s more than a 200 km orbit has, was 3.04 days
        # on the way and braked by 2,917.5 and 158.8 ft/s (Apollo by the Numbers, NASA SP-4029)
        assert abs(w["leave"][at[3.0]] - 3159) < 20 and abs(w["brake"][at[3.0]] - 938) < 25
    else:
        # 20 November 2028 to 18 September 2029, 302 days: C3 9.315 km²/s², arriving with 2.966 km/s (NASA/TM-2010-216764, table 3)
        g, r = 398600.4418, 6578.137
        i = at[300.0]
        energy = (w["leave"][i] / 1000 + (g / r) ** 0.5) ** 2 - 2 * g / r
        arrive = ((w["arrive"][i] / 1000) ** 2 - 2 * 42828.37 / (3396.19 + 125)) ** 0.5
        assert abs(energy - 9.315) < 0.4 and abs(arrive - 2.966) < 0.05 and 290 <= w["least"] <= 315
