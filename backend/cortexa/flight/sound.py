"""How loud and how deep a rocket sounds, from its thrust, its exhaust speed and its nozzles (D-117, D-122). Nothing is recorded."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.flight import hearing, wind
from cortexa.flight.vehicle import G0, Vehicle

SHARE = 0.003  # of the power of the jet that becomes sound. Measured: 0.2 % on SLS, 0.3 on Falcon 9 and Atlas V, 0.4 on Starship and Saturn V; nobody can say it beforehand
QUIET = 1e-12  # watts
LOUDEST = 5.0 + 20 * math.log10(2.0) - 20 * math.log10(math.sin(math.radians(65)))  # dB: more in the loudest direction than all round, and what hard ground throws
# back: twice the pressure. The 5 dB are published for the distance from the pad; the way itself is longer, because the loudest sound comes down from the rocket at 65 degrees to its jet
STROUHAL = 0.030  # of the loudest third of an octave: pitch times width of the jet by its speed. Set with the launch of Falcon 9
# thrust of a booster of SLS in space against its greatest, by its share of the burn: motor DM-3 on the test stand (NASA, 2012, NTRS 20120014501, figure 4)
BOOSTER = ((0.0, 0.18, 0.27, 0.36, 0.41, 0.56, 0.66, 0.75, 0.79, 0.87, 0.91, 0.94, 0.97, 1.0), (1.0, 0.99, 0.88, 0.80, 0.79, 0.875, 0.93, 0.885, 0.82, 0.76, 0.57, 0.33, 0.10, 0.01))
APART = 1.25  # so much wider than one of them sounds a group of bodies that stand side by side, such as boosters: their jets join only in part (BYU on Delta IV Heavy, AIAA 2026-3594)
AIR = 101325.0
SPEED = 340.0  # m/s
FROM = "Brigham Young University, measurements of launches (publications 12109, 12188, 12208, 12209, 12231); NASA SP-8072"


def nozzle(vacuum_n: float, sea_n: float) -> float | None:
    """The width of a nozzle's mouth: the air presses on it at sea level and not in space, and that is the whole difference of the two thrusts."""
    d = vacuum_n - sea_n
    return math.sqrt(4 * d / (math.pi * AIR)) if sea_n > 0 and d > 0.01 * vacuum_n else None


def group(thrust: float, isp: float, sea: float, engines: int) -> dict[str, Any]:
    """One kind of engine at sea level: watts of sound, width of the jet as one, speed of the jet. `isp` belongs to `sea`."""
    speed = isp * G0
    one = nozzle(thrust / engines, sea / engines)
    return {"watts": SHARE * 0.5 * sea * speed, "speed": speed, "wide": one * math.sqrt(engines) if one else None, "nozzle": one}


def together(groups: list[dict[str, Any]]) -> dict[str, Any]:
    """Several kinds that burn side by side: the powers add; the pitch is that of the mean, weighed by power."""
    w = sum(g["watts"] for g in groups)
    known = [g for g in groups if g["wide"]]
    k = sum(g["watts"] for g in known)
    if not w or not known:
        return {"watts": w, "hz": None, "jet": round(sum(g["speed"] * g["watts"] for g in groups) / w) if w else None}
    wide, speed = sum(g["wide"] * g["watts"] for g in known) / k, sum(g["speed"] * g["watts"] for g in known) / k
    return {"watts": w, "hz": round(STROUHAL * speed / wide, 1), "jet": round(speed)}


def power(watts: float) -> float:
    return 10 * math.log10(max(watts, QUIET) / QUIET)


def level(watts: float, metres: float) -> float:
    """dB in the loudest direction, so far from the jet, without what the air does to it."""
    return power(watts) - 10 * math.log10(4 * math.pi * metres**2) + LOUDEST


def of_stage(s: Any) -> dict[str, Any] | None:
    if s.thrust_sea <= 0:
        return None
    n = max(int(s.engines), 1)
    g = group(s.thrust, s.isp * s.thrust_sea / s.thrust, s.thrust_sea, n)
    return g | {"watts": g["watts"] * s.count, "wide": g["wide"] * (APART if s.count > 1 else 1.0) if g["wide"] else None, "engines": n}


def fewer(g: dict[str, Any], s: Any) -> dict[str, Any]:
    """One engine has stopped: less power, and a narrower jet, which sounds higher."""
    left = s.lost[1] if s.lost else 1 - 1 / g["engines"]
    return g | {"watts": g["watts"] * left, "wide": g["wide"] * math.sqrt(left) if g["wide"] else None}


def tell(c: Any, v: Vehicle, dropped: list[dict[str, Any]], blows: Any = None) -> dict[str, Any]:
    """What the player needs: watts and pitch over the time of the climb, the burns of stages that come back, and their booms."""
    lit = {e["stage"]: e["t"] for e in c.table.events if e["kind"] == "lit"}
    out = {e["stage"]: e["t"] for e in c.table.events if e["kind"] in ("burnt out", "boosters off")}
    weak = {e["stage"]: e["t"] for e in c.table.events if e["kind"] == "engine out"}
    groups = [of_stage(s) for s in v.stages]
    edges = sorted({0.0, *lit.values(), *out.values(), *weak.values(), c.end})
    rows = []
    for a, b in zip(edges[:-1], edges[1:], strict=True):
        if b - a < 0.05 or a >= c.end:
            continue
        on = [fewer(g, v.stages[i]) if weak.get(i, math.inf) <= a + 1e-6 else g for i, g in enumerate(groups) if g and i in lit and lit[i] <= a + 1e-6 and out.get(i, math.inf) > a + 0.05]
        if on:
            rows.append({"from": round(a, 2), "to": round(min(b, c.end), 2)} | together(on))
    homes = []
    for d in dropped:
        h = d.get("home")
        if not h or not h.get("burns"):
            continue
        g = groups[d["part"]] if d["part"] < len(groups) else None
        if not g:
            continue
        s, burns = v.stages[d["part"]], []
        for b in h["burns"]:
            n = max(int(b["engines"]), 1)
            one = group(s.thrust / g["engines"], s.isp * s.thrust_sea / s.thrust, s.thrust_sea / g["engines"], 1)
            burns.append({"from": b["from"], "to": b["to"]} | together([one | {"watts": one["watts"] * n, "wide": one["wide"] * math.sqrt(n) if one["wide"] else None}]))
        homes.append({"part": d["part"], "which": d.get("which", 0), "t0": d["t0"], "burns": burns, "boom": True})
    missing = [s.name for s, g in zip(v.stages, groups, strict=True) if g and not g["wide"]]
    pitch = next((x["hz"] for x in rows if x["hz"]), None) or 20.0  # a rocket whose nozzles are not known is taken as one of the usual
    return {"climb": rows, "homes": homes, "missing": missing, "source": FROM, "far": hearing.tables(pitch, blows)}


@lru_cache(maxsize=1)
def artemis() -> dict[str, Any]:
    """SLS as it flew in the night of Artemis I, until its boosters burn out: places in metres east, north and above the pad."""
    from cortexa.flight.ascent import SPIN, Goal, Pad, Problem, refine, tell as path
    from cortexa.flight.vehicle import from_register
    from cortexa.industry.register import register
    v = from_register(register().get("sls-block-1"), {e["id"]: e for e in register().entries.values() if e["kind"] == "engine"}, 27000.0)
    p = Problem(v, Pad("earth", 28.6272, -80.6208, 10.0), Goal(200e3, 28.7), again=False)
    s = path(p, refine(p, p.begin())[0], 0).series
    t = np.asarray(s["t"], float)
    keep = np.flatnonzero((t > 1) & (t < 126))[::3]
    a = -SPIN["earth"] * t[keep]
    r, nose = np.asarray(s["r"], float), np.asarray(s["nose"], float)

    def fixed(x: np.ndarray) -> np.ndarray:
        return np.stack([x[:, 0] * np.cos(a) - x[:, 1] * np.sin(a), x[:, 0] * np.sin(a) + x[:, 1] * np.cos(a), x[:, 2]], 1)

    up = r[0] / np.linalg.norm(r[0])
    east = np.array([-up[1], up[0], 0.0]) / math.hypot(up[0], up[1])
    axes = np.stack([east, np.cross(up, east), up], 1)
    at = (fixed(r[keep]) - r[0]) @ axes
    at[:, 2] = np.asarray(s["height"], float)[keep]
    share = 0.3 + 0.7 * np.interp(t[keep] / 127.0, *BOOSTER)  # the boosters make seven tenths of its noise; the four engines of the core burn on evenly
    return {"t": t[keep], "at": at, "nose": fixed(nose[keep]) @ axes, "speed": np.asarray(s["air_speed"], float)[keep], "share": share}


RISES = 4.5  # m/s²: how fast heavy rockets leave their pads on the average of the first half minute; near the pad it hardly matters


def heard(g: dict[str, Any], metres: float, site: str) -> float:
    """The greatest level on the ground so far from the pad, by the rule of the program itself: the mean of eight directions, in the usual wind of December over that site."""
    t = np.arange(1.0, 60.0, 1.0)
    z = np.zeros(len(t))
    track, blows = {"t": t, "at": np.stack([z, z, RISES * t**2 / 2], 1), "nose": np.stack([z, z, z + 1], 1), "speed": RISES * t}, wind.usual(site)
    hz = g.get("hz") or together([g])["hz"]
    return float(np.mean([hearing.loudest(g["watts"], hz, g.get("jet") or g["speed"], LOUDEST, track, float(b), metres, blows)[0] for b in hearing.DIRS]))


PITCH = {"C2": 18.0, "C3": 16.0, "P12": 10.0, "P11": 6.0, "R2": 3.0}  # Hz of the loudest third of an octave


def far(sls: dict[str, Any]) -> list[Case]:
    """Eleven stations around the pad of Artemis I, 1.4 to 50 km away, in the air of that night."""
    note = {"C3": "West of the pad.", "R1": "Not met. Straight west the launch could hardly be heard, though 18 km further on it could. A full calculation of the waves in the air of that night says the same as the simple one: it should have been heard. The authors of the measurement have no explanation either; "
                                            "what would decide it is a sounding of the air over the land between, and none was made.",
            "R2": "Not met, by less than one decibel beyond the 3 dB. The microphone stood 1.5 m above the ground behind trees."}
    papers = "Kellison and others, Proceedings of Meetings on Acoustics 51, 040004; air: NOAA, two weather balloons of that night"
    out = []
    for s in hearing.stations():
        db, when, high, hz = hearing.loudest(sls["watts"], sls["hz"], sls["jet"], LOUDEST, artemis(), s["bearing"], s["m"])
        id = s["id"]
        out.append(Case(f"sls-{s['m']}", "SLS, Artemis I", f"{s['m'] / 1000:g} km from the pad" + (", less than" if id == "R1" else ""), s["db"], db, "dB", 3, papers if s["m"] > 6000 else "Kellison and Gee, AIAA 2024-3033, figures 3 and 4" if s["m"] < 5000 else "Gee and others, JASA Express Letters 3, 023601",
                        f"{note.get(id, '')} By this calculation it was loudest {when:.0f} s after the launch, from {high / 1000:.1f} km up.".strip()))
        if id in PITCH:
            out.append(Case(f"sls-pitch-{s['m']}", "SLS, Artemis I", f"Loudest pitch {s['m'] / 1000:g} km from the pad", PITCH[id], hz, "Hz", 0.5 * PITCH[id], papers, "It falls because the jet spreads wider in thin air; nothing was set with these."))
    return out


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    falcon = group(9 * 914e3, 282, 7607e3, 9)
    landing = group(914e3, 282, 845e3, 1)
    booster, core = group(16.0e6, 236, 14.6e6, 1), group(4 * 2279e3, 366, 4 * 1859e3, 4)
    both = together([booster | {"watts": 2 * booster["watts"], "wide": APART * booster["wide"]}, core])
    sls = both["watts"]
    saturn = group(5 * 7770e3, 263, 5 * 6770e3, 5)
    antares = group(2 * 2085e3, 311, 2 * 1922e3, 2)
    ship = group(33 * 2.39e6, 327, 33 * 2.256e6, 33)
    alpha, three = group(4 * 201e3, 270, 4 * 184e3, 4), group(3 * 201e3, 270, 3 * 184e3, 3)
    byu = "Brigham Young University"
    out = [
        Case("f9-power", "Falcon 9", "Power of its sound", 195.4, power(falcon["watts"]), "dB", 3, f"{byu}, 12208"), Case("f9-near", "Falcon 9", "285 m from the pad", 147, heard(falcon, 285, "vandenberg"), "dB", 3, f"{byu}, 12208"),
        Case("f9-far", "Falcon 9", "8.45 km from the pad, mean of twelve launches", 115, heard(falcon, 8450, "vandenberg"), "dB", 3, f"{byu}, 12188"), Case("f9-pitch", "Falcon 9", "Loudest pitch at the launch", 30, float(together([falcon])["hz"]), "Hz", 7.5, f"{byu}, 12208", "Set: the one number of the pitch was chosen with this. Up to release 3.4 it stood on 25 Hz, the middle of another kind of spectrum."),
        Case("f9-landing", "Falcon 9, first stage landing on one engine", "Loudest pitch", 75, float(together([landing])["hz"]), "Hz", 19, f"{byu}, 12208"),
        Case("sls-power", "SLS, Artemis I", "Power of its sound", 200.4, power(sls), "dB", 3, "Anderson, Gee and Hart, Proceedings of Meetings on Acoustics 52, 040017 (2026)", "The same group had first published 202.4 dB; it has corrected what the ground adds."),
        *far(both),
        Case("sls-pitch", "SLS, Artemis I", "Loudest pitch", 17, float(both["hz"]), "Hz", 4.5, "Kellison and Gee, AIAA 2024-3033", "Measured between 10 and 20 Hz, 17 on the average. The two boosters stand apart and join only in part."),
        Case("delta-pitch", "Delta IV Heavy", "Loudest pitch", 30, STROUHAL * 3500 / (APART * 2.44), "Hz", 7.5, "BYU, AIAA 2026-3594", "Set in part: how far its three jets join was found on this rocket."),
        *(Case(f"saturn-{m}", "Saturn V, Apollo 8", f"{m:g} m from the pad", real, heard(saturn, m, "ksc"), "dB", 3, "NASA, measurements of Apollo 8") for m, real in ((81.5, 163.5), (183, 155.3), (366, 152.0))),
        Case("saturn-pitch", "Saturn V, Apollo 8", "Loudest octave, by its middle", 16, float(together([saturn])["hz"]), "Hz", 4.5, "Gee and others, Saturn-V sound levels, 2022, figure 3", "Not met. Measured in whole octaves: that of 16 Hz is 0 to 3 dB louder than that of 8 Hz. The calculation takes the five nozzles as one large one. Pitch times width by speed, one number for all rockets here, was found between 0.02 (Antares) and 0.05 (Saturn V): so far no rule tells it beforehand."),
        Case("antares-power", "Antares 230", "Power of its sound", 191.5, power(antares["watts"]), "dB", 3, f"{byu}, Antares"), Case("antares-near", "Antares 230", "100 m from the pad", 144.9, heard(antares, 100, "wallops"), "dB", 3, f"{byu}, Antares", "Not met. All five stations within 200 m were 4 to 8 dB quieter than the rule. The authors name the jet that is led away along the ground: so near, it is no single point from which the sound comes. Water on the pad takes sound away too; how much flowed is not published."),
        Case("antares-pitch", "Antares 230", "Loudest pitch", 30, float(together([antares])["hz"]), "Hz", 7.5, "Shepherd and others, NG-19 (2026)", "Not met. See the pitch of the Saturn V."),
        *(Case(f"starship-{m}", "Starship, flights 5 and 6", f"{m / 1000:g} km from the pad", real, heard(ship, m, "starbase"), "dB", 3, f"{byu}, 12231") for m, real in ((1000, 145.4), (2000, 139.4), (5000, 131.4))),
        Case("alpha-near", "Firefly Alpha, first flight", "300 m from the pad", 133, heard(alpha, 300, "vandenberg"), "dB", 3, f"{byu}, Firefly Alpha"),
        Case("alpha-less", "Firefly Alpha, one of four engines lost", "How much quieter it became", 0.75, power(alpha["watts"]) - power(three["watts"]), "dB", 3, f"{byu}, Firefly Alpha"),
        Case("alpha-higher", "Firefly Alpha, one of four engines lost", "How much higher the pitch became", 30, 100 * (float(together([three])["hz"]) / float(together([alpha])["hz"]) - 1), "%", 26, f"{byu}, Firefly Alpha"),
    ]
    for id, name, real, vac, sea in (("merlin", "Merlin 1D", 0.92, 914e3, 845e3), ("rs25", "RS-25", 2.304, 2279e3, 1859e3), ("f1", "F-1", 3.76, 7770e3, 6770e3)):
        out.append(Case(f"nozzle-{id}", name, "Width of its nozzle, from the difference of its two thrusts", real, float(nozzle(vac, sea) or 0), "m", 0.1 * real, "Published by the makers"))
    return out


__all__ = ["cases", "group", "level", "nozzle", "power", "tell", "together"]
