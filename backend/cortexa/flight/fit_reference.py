"""Real payloads with a published size, and what became of them: the calculation of `fit` is held against these (D-110).

A size is the smallest box or cylinder around the folded craft. Where its corners stick out, only the true outline can decide; the
calculation then answers “open”. It must never refuse one that has flown, and must refuse those that are too large for a stated reason.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from cortexa.core.cases import Case
from cortexa.flight.fit import Load, choose, read, spaces
from cortexa.industry.register import register

W = "https://en.wikipedia.org/wiki/"


@dataclass(frozen=True)
class Pair:
    what: str
    on: str  # a rocket of the register, or a fairing
    load: Load
    goes: bool
    source: str
    why: str = ""


def _l(name: str, kg: float, high: float, wide: float, deep: float | None = None, **k: Any) -> Load:
    return Load(name=name, kg=kg, high_m=high, wide_m=wide, deep_m=deep, exact=False, **k)


PAIRS = (
    Pair("Landsat 9 on Atlas V 401", "atlas-4m-epf", _l("Landsat 9", 2711, 4.6, 3.0, 3.0), True, W + "Landsat_9"),
    Pair("Lunar Reconnaissance Orbiter on Atlas V 401", "atlas-4m-epf", _l("LRO", 1916, 3.86, 2.74, 2.62), True, W + "Lunar_Reconnaissance_Orbiter"),
    Pair("MAVEN on Atlas V 401", "atlas-4m-epf", _l("MAVEN", 2454, 2.0, 2.3, 2.3), True, W + "MAVEN"),
    Pair("OSIRIS-REx on Atlas V 411", "atlas-4m-epf", _l("OSIRIS-REx", 2110, 3.15, 2.44, 2.44), True, W + "OSIRIS-REx"),
    Pair("Solar Orbiter on Atlas V 411", "atlas-4m-epf", _l("Solar Orbiter", 1800, 2.5, 3.1, 2.7), True, W + "Solar_Orbiter"),
    Pair("New Horizons on Atlas V 551", "atlas-5m-short", _l("New Horizons", 478, 2.2, 2.1, 2.7), True, W + "New_Horizons"),
    Pair("Mars 2020 in its shell on Atlas V 541", "atlas-5m-short", _l("Mars 2020", 4060.5, 3.0, 4.5), True, W + "Mars_2020", "36 mm to spare on each side"),
    Pair("Sentinel-6 on Falcon 9", "falcon-9", _l("Sentinel-6", 1192, 5.13, 4.17, 2.34), True, W + "Sentinel-6_Michael_Freilich"),
    Pair("Euclid on Falcon 9", "falcon-9", _l("Euclid", 2000, 4.5, 3.1), True, W + "Euclid_(spacecraft)"),
    Pair("TESS on Falcon 9", "falcon-9", _l("TESS", 362, 3.7, 1.5, 1.2), True, W + "Transiting_Exoplanet_Survey_Satellite"),
    Pair("Hera on Falcon 9", "falcon-9", _l("Hera", 1128, 1.7, 1.6, 1.6), True, W + "Hera_(space_mission)"),
    Pair("SPHEREx on Falcon 9", "falcon-9", _l("SPHEREx", 502, 2.6, 3.2), True, W + "SPHEREx"),
    Pair("The lander Nova-C (IM-1) on Falcon 9", "falcon-9", _l("Nova-C", 1908, 4.3, 1.57), True, W + "Nova-C"),
    Pair("Cygnus XL on Falcon 9", "falcon-9", _l("Cygnus XL", 10200, 8.0, 3.07), True, W + "Cygnus_(spacecraft)"),
    Pair("The two ESCAPADE craft on New Glenn", "new-glenn", _l("ESCAPADE", 535, 1.09, 1.65, 1.20, count=2), True, W + "ESCAPADE"),
    Pair("The lander Blue Moon Mark 1 on New Glenn", "new-glenn", _l("Blue Moon Mark 1", 21350, 8.05, 3.08), True, W + "Blue_Moon_(spacecraft)", "built for it"),
    Pair("Tianhe on Long March 5B", "long-march-5b", _l("Tianhe", 22500, 16.6, 4.2), True, W + "Tianhe_core_module"),
    Pair("Wentian on Long March 5B", "long-march-5b", _l("Wentian", 23200, 17.9, 4.2), True, W + "Wentian_module"),
    Pair("The station Haven-1 on Falcon 9", "falcon-9", _l("Haven-1", 14000, 10.1, 4.4), True, W + "Haven-1", "planned for 2027"),
    Pair("Skylab in the fairing of Falcon Heavy", "falcon-heavy", _l("Skylab", 76540, 25.1, 6.6), False, W + "Skylab", "6.6 m wide, 25 m long, 76.5 t"),
    Pair("Skylab in the fairing of New Glenn", "new-glenn", _l("Skylab", 76540, 25.1, 6.6), False, W + "Skylab", "6.6 m wide, 25 m long, 76.5 t"),
    Pair("Skylab in the long fairing of Vulcan", "vulcan-vc6", _l("Skylab", 76540, 25.1, 6.6), False, W + "Skylab", "6.6 m wide, 25 m long, 76.5 t"),
    Pair("The mirror of the Webb telescope in one piece on Ariane 6", "ariane-64", _l("mirror", 1000, 1.0, 6.5), False, W + "James_Webb_Space_Telescope", "“too large for existing launch vehicles”, therefore folded"),
    Pair("The mirror of the Webb telescope in one piece on Falcon Heavy", "falcon-heavy", _l("mirror", 1000, 1.0, 6.5), False, W + "James_Webb_Space_Telescope", "“too large for existing launch vehicles”, therefore folded"),
    Pair("Starlink V2, full size, lying flat as the others do, on Falcon 9", "falcon-9", _l("Starlink V2", 1250, 0.3, 7.0), False, W + "Starlink", "“too large to fit inside a Falcon 9 payload fairing”; about 7 m long"),
    Pair("A module 8 m wide for Starlab on New Glenn", "new-glenn", _l("Starlab", 30000, 10.0, 8.0), False, W + "Starlab_(space_station)", "“Starship is currently the only launch vehicle capable” of it"),
)


def _spaces(on: str) -> list[dict[str, Any]]:
    r = register()
    if on in r.entries:
        return spaces(r.get(on), r.fairings)
    return [read(f) for f in r.fairings if f["id"] == on]


@lru_cache(maxsize=1)
def answers() -> tuple[tuple[Pair, dict[str, Any] | None], ...]:
    return tuple((p, choose(_spaces(p.on), p.load)) for p in PAIRS)


def cases() -> list[Case]:
    """One line for each pair. Real: 1 if it goes there, 0 if not. Calculated: 0 only if it is refused."""
    out = []
    for p, a in answers():
        state = a["state"] if a else "open"
        words = {"fits": "It fits", "open": "It cannot be decided from the box around it", "no": "Refused"}[state]
        size = " ".join(r["text"] for r in (a["reasons"] if a else []) if r["state"] == "no" or r["check"] == "size")
        out.append(Case(f"fit-{len(out) + 1}", "Does it fit?", p.what, 1.0 if p.goes else 0.0, 0.0 if state == "no" else 1.0, "", 0.0, p.source, " ".join(x for x in (f"{words}.", size, f"In reality: {p.why}." if p.why else "") if x)))
    return out
