"""How loud and how deep a rocket sounds, from its thrust, its exhaust speed and its nozzles (D-117). Nothing is recorded."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any


from cortexa.core.cases import Case
from cortexa.flight.vehicle import G0, Vehicle

SHARE = 0.0033  # of the power of the jet that becomes sound: measured on Falcon 9, SLS and Saturn V
QUIET = 1e-12  # watts
LOUDEST = 5.0 + 20 * math.log10(1.9)  # dB: more in the loudest direction than all round, and what the ground throws back
STROUHAL = 0.021  # of the loudest third of an octave: pitch times width of the jet by its speed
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
        return {"watts": w, "hz": None}
    wide, speed = sum(g["wide"] * g["watts"] for g in known) / k, sum(g["speed"] * g["watts"] for g in known) / k
    return {"watts": w, "hz": round(STROUHAL * speed / wide, 1)}


def power(watts: float) -> float:
    return 10 * math.log10(max(watts, QUIET) / QUIET)


def level(watts: float, metres: float) -> float:
    """dB in the loudest direction on the ground."""
    return power(watts) - 10 * math.log10(4 * math.pi * metres**2) + LOUDEST


def of_stage(s: Any) -> dict[str, Any] | None:
    if s.thrust_sea <= 0:
        return None
    n = max(int(s.engines), 1)
    g = group(s.thrust, s.isp * s.thrust_sea / s.thrust, s.thrust_sea, n)
    return g | {"watts": g["watts"] * s.count, "wide": g["wide"] * math.sqrt(s.count) if g["wide"] else None, "engines": n}


def fewer(g: dict[str, Any], s: Any) -> dict[str, Any]:
    """One engine has stopped: less power, and a narrower jet, which sounds higher."""
    left = s.lost[1] if s.lost else 1 - 1 / g["engines"]
    return g | {"watts": g["watts"] * left, "wide": g["wide"] * math.sqrt(left) if g["wide"] else None}


def tell(c: Any, v: Vehicle, dropped: list[dict[str, Any]]) -> dict[str, Any]:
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
    return {"climb": rows, "homes": homes, "missing": missing, "source": FROM}


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    falcon = group(9 * 914e3, 282, 7607e3, 9)
    landing = group(914e3, 282, 845e3, 1)
    boosters, core = group(2 * 16.0e6, 236, 2 * 14.6e6, 2), group(4 * 2279e3, 366, 4 * 1859e3, 4)
    sls = boosters["watts"] + core["watts"]
    saturn = group(5 * 7770e3, 263, 5 * 6770e3, 5)
    antares = group(2 * 2085e3, 311, 2 * 1922e3, 2)
    ship = group(33 * 2.39e6, 327, 33 * 2.256e6, 33)
    alpha, three = group(4 * 201e3, 270, 4 * 184e3, 4), group(3 * 201e3, 270, 3 * 184e3, 3)
    byu = "Brigham Young University"
    out = [
        Case("f9-power", "Falcon 9", "Power of its sound", 195.4, power(falcon["watts"]), "dB", 3, f"{byu}, 12208"), Case("f9-near", "Falcon 9", "285 m from the pad", 147, level(falcon["watts"], 285), "dB", 3, f"{byu}, 12208"),
        Case("f9-far", "Falcon 9", "8.45 km from the pad, mean of twelve launches", 115, level(falcon["watts"], 8450), "dB", 3, f"{byu}, 12188"), Case("f9-pitch", "Falcon 9", "Loudest pitch at the launch", 25, float(together([falcon])["hz"]), "Hz", 6.5, f"{byu}, 12208"),
        Case("f9-landing", "Falcon 9, first stage landing on one engine", "Loudest pitch", 75, float(together([landing])["hz"]), "Hz", 19, f"{byu}, 12208"),
        Case("sls-power", "SLS, Artemis I", "Power of its sound", 202.4, power(sls), "dB", 3, f"{byu}, measurements of Artemis I"),
        *(Case(f"sls-{m}", "SLS, Artemis I", f"{m / 1000:g} km from the pad", real, level(sls, m), "dB", 3, f"{byu}, measurements of Artemis I", note) for m, real, note in ((1480, 136.1, ""), (5200, 129.0, ""), (12100, 116.6, "Not met. From ten kilometres on the sound loses more than by distance alone; that is not calculated."), (49500, 80.5, "Not met. So far away the air itself bends and swallows the sound; that is not calculated."))),
        *(Case(f"saturn-{m}", "Saturn V, Apollo 8", f"{m:g} m from the pad", real, level(saturn["watts"], m), "dB", 3, "NASA, measurements of Apollo 8") for m, real in ((81.5, 163.5), (183, 155.3), (366, 152.0))),
        Case("saturn-pitch", "Saturn V, Apollo 8", "Loudest pitch", 17.5, float(together([saturn])["hz"]), "Hz", 4.5, "NASA, measurements of Apollo 8", "Not met. Five nozzles that stand far apart do not sound like one large one."),
        Case("antares-power", "Antares 230", "Power of its sound", 191.5, power(antares["watts"]), "dB", 3, f"{byu}, Antares"), Case("antares-near", "Antares 230", "100 m from the pad", 144.9, level(antares["watts"], 100), "dB", 3, f"{byu}, Antares", "Not met. So near, and to the side of a pad that leads the jet away, it is quieter than the rule says."),
        *(Case(f"starship-{m}", "Starship, flights 5 and 6", f"{m / 1000:g} km from the pad", real, level(ship["watts"], m), "dB", 3, f"{byu}, 12231") for m, real in ((1000, 145.4), (2000, 139.4), (5000, 131.4))),
        Case("alpha-near", "Firefly Alpha, first flight", "300 m from the pad", 133, level(alpha["watts"], 300), "dB", 3, f"{byu}, Firefly Alpha"),
        Case("alpha-less", "Firefly Alpha, one of four engines lost", "How much quieter it became", 0.75, power(alpha["watts"]) - power(three["watts"]), "dB", 3, f"{byu}, Firefly Alpha"),
        Case("alpha-higher", "Firefly Alpha, one of four engines lost", "How much higher the pitch became", 30, 100 * (float(together([three])["hz"]) / float(together([alpha])["hz"]) - 1), "%", 26, f"{byu}, Firefly Alpha"),
    ]
    for id, name, real, vac, sea in (("merlin", "Merlin 1D", 0.92, 914e3, 845e3), ("rs25", "RS-25", 2.304, 2279e3, 1859e3), ("f1", "F-1", 3.76, 7770e3, 6770e3)):
        out.append(Case(f"nozzle-{id}", name, "Width of its nozzle, from the difference of its two thrusts", real, float(nozzle(vac, sea) or 0), "m", 0.1 * real, "Published by the makers"))
    return out


__all__ = ["cases", "group", "level", "nozzle", "power", "tell", "together"]
