"""Published cases that the calculations must reproduce before they may judge anything (D-84).

Each case gives what was measured or published, where that was read, what Cortexa calculates, and how far the two may differ.
The same list is run by the tests and shown on the screen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from cortexa.proving import physics as ph
from cortexa.proving.shell import Skin, pass_through
from cortexa.proving.surroundings import Course, steady

A15, A16, A17 = "Apollo 15 Mission Report, tables 8-I", "Apollo 16 Mission Report, table 8-I", "Apollo 17 Mission Report, table 8-I"

# excursion, W of heat the body gave (from kcal/h, NASA SP-368 table), minutes, oxygen lb, water lb, battery Ah at 16.8 V, oxygen leak lb/h, heat leak Btu/h
EXCURSIONS: tuple[tuple[str, float, float, float, float, float | None, float, float | None, str], ...] = (
    ("Apollo 15, first, commander", 277, 392, 1.42, 9.27, 18.6, 0.029, 8, A15), ("Apollo 15, first, pilot", 247, 392, 1.35, 9.40, 18.7, 0.0155, 8, A15),
    ("Apollo 15, second, commander", 252, 433, 1.36, 10.05, 20.7, 0.031, 142, A15), ("Apollo 15, second, pilot", 204, 433, 1.12, 8.61, 20.5, 0.021, 142, A15),
    ("Apollo 15, third, commander", 260, 290, 1.02, 7.64, 14.2, 0.031, 176, A15), ("Apollo 15, third, pilot", 204, 290, 0.77, 6.39, 13.9, 0.021, 176, A15),
    ("Apollo 16, first, commander", 219, 431, 1.24, 9.08, 20.7, 0.019, 135, A16), ("Apollo 16, first, pilot", 255, 431, 1.51, 11.62, 21.0, 0.013, 135, A16),
    ("Apollo 16, second, commander", 197, 444, 1.22, 9.48, 21.4, 0.021, 220, A16), ("Apollo 16, second, pilot", 209, 444, 1.26, 10.28, 21.0, 0.021, 220, A16),
    ("Apollo 16, third, commander", 204, 341, 1.04, 8.21, 16.7, 0.020, 290, A16), ("Apollo 16, third, pilot", 207, 341, 1.02, 8.38, 16.4, 0.021, 290, A16),
    ("Apollo 17, first, commander", 275, 432, 1.55, 11.23, 18.4, 0.0217, None, A17), ("Apollo 17, first, pilot", 272, 432, 1.57, 10.86, 20.2, 0.0217, None, A17),
    ("Apollo 17, second, commander", 207, 457, 1.33, 10.20, 19.0, 0.0217, None, A17), ("Apollo 17, second, pilot", 209, 457, 1.36, 10.10, 21.3, 0.0217, None, A17),
    ("Apollo 17, third, commander", 234, 435, 1.33, 11.36, 18.0, 0.0217, None, A17), ("Apollo 17, third, pilot", 237, 435, 1.43, 11.52, 20.3, 0.0217, None, A17),
)
VOLTS = 16.8
# mission, place, moment the first, second and third excursion began (UTC), minutes, W that leaked in by NASA's calculation after the flight
WALKS = (("Apollo 15", 26.1322, 3.6339, (("1971-07-31T13:13:17", 392, 8), ("1971-08-01T11:48:48", 433, 142), ("1971-08-02T08:52:14", 290, 176))),
         ("Apollo 16", -8.9730, 15.5002, (("1972-04-21T16:47:38", 431, 135), ("1972-04-22T16:33:35", 444, 220), ("1972-04-23T15:25:28", 341, 290))))
SUIT_ON_THE_MOON = Skin(3.6, {"vacuum": 0.0016, "mars": 0.014, "air": 0.026}, 0.0035, 0.36, 0.84)


@dataclass(frozen=True, slots=True)
class Case:
    id: str
    subject: str
    name: str
    real: float
    calculated: float
    unit: str
    allowed: float  # largest difference, in the unit
    source: str
    note: str = ""

    @property
    def agrees(self) -> bool:
        return abs(self.calculated - self.real) <= self.allowed

    def as_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in ("id", "subject", "name", "unit", "source", "note", "agrees")} | {
            "real": round(self.real, 3), "calculated": round(self.calculated, 3), "allowed": round(self.allowed, 3)}


def consumed() -> list[tuple[str, float, float, float, float]]:
    """For each excursion: oxygen measured and calculated, water measured and calculated, in kilograms."""
    out = []
    for name, kcal, minutes, oxygen, water, _, leak, heat, _ in EXCURSIONS:
        work, seconds = kcal * ph.KCAL / 3600, minutes * 60
        o2 = float(ph.oxygen_rate(work)) * seconds + leak * ph.LB * minutes / 60
        # the heat leak of Apollo 17 was not found in its report; the average of the six known excursions is used
        warmth = (work + 48 + (heat if heat is not None else 162) * ph.BTU_H) * seconds + float(ph.co2_rate(work)) * seconds * 2.03e6
        out.append((name, oxygen * ph.LB, o2, water * ph.LB, warmth / ph.evaporation(273.15)))
    return out


def cases() -> list[Case]:
    rows = consumed()
    o_real, o_calc = sum(r[1] for r in rows) / len(rows), sum(r[2] for r in rows) / len(rows)
    w_real, w_calc = sum(r[3] for r in rows) / len(rows), sum(r[4] for r in rows) / len(rows)
    battery = [ah * VOLTS / (m / 60) for _, _, m, _, _, ah, _, _, _ in EXCURSIONS if ah]
    foil, bare = {"vacuum": 0.0016, "mars": 0.0140, "air": 0.026}, 0.005
    area = 1.0
    cold = steady("cold plate", pressure=0.0, ground=212.0, sky=139.8, sun=0.0, gravity=3.71)
    mars = steady("Mars, nominal case", gas="co2", pressure=855.0, air=212.0, wind=10.05, ground=212.0, sky=139.8, beam=0.0, sun=0.0, gravity=3.71)
    unit = Skin(area, foil, bare, 0.2, 0.84)
    loss = [-float(pass_through(unit, c).heat.mean()) / area for c in (cold, mars)]
    five_inch = ph.fabric_tension(8 * 6894.757, 5 * 0.0254) * 0.0254 / ph.LBF
    pipe = float(ph.cooling_by_air("air", 101325.0, 299.35, 401.55, 10.0, 0.0127, 0.0))
    return [
        Case("oxygen", "Oxygen", "Oxygen used on 18 excursions of Apollo 15 to 17, average", o_real, o_calc, "kg", 0.15 * o_real, f"{A15}; {A16}; {A17}; body heat from NASA SP-368",
             "The body heat was itself partly worked out from the oxygen used, so this case is not fully independent. The calculation gives less in almost every case; the test of a suit should keep a margin of a fifth."),
        Case("water", "Cooling water", "Water evaporated on the same excursions, average", w_real, w_calc, "kg", 0.12 * w_real, f"{A15}; {A16}; {A17}",
             "Uses the heat that NASA calculated to have leaked into the suit."),
        Case("xemu", "Oxygen", "Hours that the oxygen of NASA's xEMU lasts at its design work of 352 W", 8.0, 0.77 / (float(ph.oxygen_rate(352.0)) * 3600 + 0.0098), "h", 0.6,
             "0.77 kg of usable oxygen (xEMU pack description), 8 hours (ICES-2026-126); leak as measured on Apollo"),
        Case("emu", "Oxygen", "Hours that the oxygen of the station suit lasts at 293 W", 7.0, 0.552 / (float(ph.oxygen_rate(293.0)) * 3600 + 0.0039), "h", 0.6,
             "EMU data book: 1.217 lb usable, seven hours at 1,000 Btu per hour"),
        Case("battery", "Power", "Power of the Apollo pack, average", 48.0, float(np.mean(battery)), "W", 5.0, f"{A15}; {A16}; {A17}", "Ampere-hours used times 16.8 V, over the time of use."),
        Case("mass", "Load", "Heaviest suit for the smallest wearer on Mars", 104.0, ph.greatest_suit_mass(49.0, 36.0, 0.38 * ph.EARTH_GRAVITY, carried=22.68), "kg", 3.0,
             "ICES-2026-127, equation 5: 229 lb for a wearer of 108 lb with 36 ml/min/kg"),
        Case("tension", "Strength", "Pull in a sleeve of 5 inches at 8 psi", 20.0, five_inch, "lbf/in", 0.05, "NASA 19810020212, elbow joint study: 20 lbf/in, and 80 lbf/in with a factor of four"),
        Case("vacuum", "Insulation", "Heat lost through foil layers in a vacuum", 0.0, loss[0], "W/m²", 40.0, "ICES-2026-126: under 1 W/m² for perfect layers",
             "Here the layers are taken as a suit wears them, a few millimetres thick, so more passes than through a perfect sample."),
        Case("thin-air", "Insulation", "Heat lost through the same layers in the air of Mars, per cent of 100 W/m²", 100.0, min(loss[1], 100.0), "%", 5.0, "ICES-2026-126: more than 100 W/m²", f"Calculated: {loss[1]:.0f} W/m²"),
        Case("wind", "Wind", "Air of 10 m/s across a hot rod of 12.7 mm", 96.0, pipe, "W/(m² K)", 10.0, "Incropera and others, Fundamentals of Heat and Mass Transfer, example 7.4: 96 by this relation, 102 measured"),
    ]


def moon_heat(course_of: Any) -> list[tuple[str, float, float]]:
    """Heat that entered the suit on six excursions: NASA's figure after the flight, and Cortexa's. `course_of(lat, lon, utc)` gives the conditions."""
    out = []
    for mission, lat, lon, walks in WALKS:
        for i, (utc, minutes, leak) in enumerate(walks):
            c: Course = course_of(lat, lon, utc)
            now = c.at(np.linspace(0, minutes * 60, 60))
            out.append((f"{mission}, excursion {i + 1}", leak * ph.BTU_H, float(pass_through(SUIT_ON_THE_MOON, now).heat.mean())))
    return out


def spread(rows: list[tuple[str, float, float]]) -> tuple[float, float]:
    """Mean difference and scatter around it."""
    d = [c - r for _, r, c in rows]
    m = sum(d) / len(d)
    return m, math.sqrt(sum((x - m) ** 2 for x in d) / len(d))
