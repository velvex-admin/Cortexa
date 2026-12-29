"""Published measurements that the operation must reproduce before it may judge a plan (D-84, D-89)."""

from __future__ import annotations

from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.cases import Case
from cortexa.environment.martian import SOL, MarsClimate
from cortexa.operating import drive, links, upkeep
from cortexa.proving import habitat

SKYLAB = "NASA, Skylab: A Chronology (SP-4011), appendix 2"
PAUSE19 = "JPL, What's Mars Solar Conjunction, and Why Does It Matter? (2019)"
PAUSE23 = "JPL, NASA's Mars Fleet Will Still Conduct Science While Lying Low (2023)"
HORIZONS = "JPL Horizons, read on 24 December 2026"
OPPORTUNITY = "NASA, weekly reports of the rover Opportunity, 2011 to 2013"
# day, energy (Wh), optical depth of the dust in the air, share of the light that passed the dust on the cells
ENERGY = (
    ("2011-07-27", 413, 1.01, 0.587), ("2011-11-29", 292, 0.770, 0.488), ("2012-02-08", 283, 0.648, 0.478), ("2012-04-17", 342, 0.504, 0.525), ("2012-05-23", 395, 0.387, 0.559),
    ("2012-08-07", 531, 0.715, 0.707), ("2012-10-17", 579, 0.604, 0.624), ("2012-12-11", 524, 0.923, 0.590), ("2013-02-04", 554, 0.926, 0.643), ("2013-02-26", 510, 0.817, 0.594),
    ("2013-05-08", 385, 1.45, 0.584), ("2013-08-13", 376, 0.695, 0.532), ("2013-10-30", 299, 0.510, 0.488),
)
# the storm that ended the rover's work: day, energy (Wh), optical depth
STORM = (("2018-06-02", 645, 0.6), ("2018-06-03", 468, 1.5), ("2018-06-04", 345, 2.1), ("2018-06-10", 22, 10.8))
LAST = "Planetary Society, Mars Exploration Rovers Update of June 2018, with the figures of the rover's team"
PERSEVERANCE_VALLEY = (-2.33, -5.35, -1500.0)
HEIGHTS = {"mars": (14, 59.357911), "moon": (2, 40.686078)}  # hour of universal time on 23 November 2028, degrees over Goldstone
CAPE_YORK = (-2.25, -5.35, -1440.0)  # where Opportunity was in those years


def quiet_days(astro: Astronomy, first: str, days: int) -> float:
    """How long Mars stands within the limit from the Sun, seen from the Earth, in days."""
    t = astro.et(first) + np.arange(days * 24) * 3600.0
    mars, sun = (np.array([astro.state(b, x, "earth")[:3] for x in t]) for b in ("mars", "sun"))
    apart = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", mars, sun) / np.linalg.norm(mars, axis=1) / np.linalg.norm(sun, axis=1), -1, 1)))
    return float((apart < links.QUIET).sum()) / 24


def energies(astro: Astronomy, climate: MarsClimate) -> list[tuple[str, float, float]]:
    """Day, real and calculated energy of Opportunity. One number, the area of the cells times their efficiency, is fitted to all days together."""
    light = []
    for day, _, tau, clean in ENERGY:
        s = climate.sol(*CAPE_YORK, astro.season("mars", astro.et(f"{day}T12:00:00")), dust=tau)
        light.append(float(np.mean(s.useful)) * SOL / 3600 * clean)
    real = np.array([e for _, e, _, _ in ENERGY], float)
    x = np.array(light)
    fit = float((real / x).mean())
    return [(d, float(r), float(fit * y)) for (d, *_), r, y in zip(ENERGY, real, x, strict=True)]


def storm(astro: Astronomy, climate: MarsClimate) -> list[tuple[str, float, float]]:
    """The same for the storm of June 2018. The dust on the cells is not known, but it cannot have changed much in eight days: one factor is fitted to the first three."""
    light = np.array([np.mean(climate.sol(*PERSEVERANCE_VALLEY, astro.season("mars", astro.et(f"{day}T12:00:00")), dust=tau).useful) for day, _, tau in STORM])
    real = np.array([e for _, e, _ in STORM], float)
    fit = float(np.exp(np.log(real[:3] / light[:3]).mean()))
    return [(d, float(r), float(fit * x)) for (d, *_), r, x in zip(STORM, real, light, strict=True)]


HAASE = "Haase and others, Coordinates and maps of the Apollo 17 landing site, Earth and Space Science 6 (2019), tables 4 and 6"


CREEL = "Creel, Coping with Dust for Extraterrestrial Exploration (2017), figures 9 and 10"
OWENS = "Owens and others, NASA, Benefits of ISS operational experience for the spares of life support (2020), NTRS 20200002558"


def cools(fahrenheit: float, hours: float, takes: float, sun: float, stores: float = 759763.0) -> float:
    """°C of a battery of the Apollo rover after some hours under the open radiator. `takes`: share of sunlight that the radiator takes in; `sun`: degrees above
    level; `stores`: J for each K and m² of radiator, set so that the curve planned for the first rest of Apollo 16 comes out (111 to 60 °F in 18 hours)."""
    t = (fahrenheit - 32) / 1.8 + 273.15
    for _ in range(int(hours * 60)):
        t -= (0.8 * 5.670374e-8 * t**4 - takes * 1361 * np.sin(np.radians(sun))) / stores * 60
    return float(t - 273.15)


def upkeep_cases() -> list[Case]:
    """Dust on radiators and the wear of life support (D-125)."""
    kg, _ = upkeep.spares(1200, 0.995)
    clean = cools(111, 16.5, 0.07, 42)
    return [
        Case("dust-a17", "Dust", "Battery of the rover of Apollo 17 after its first rest under a dusty radiator", 37.8, cools(127, 15.5, 0.35, 21), "°C", 7.0, CREEL,
             "With a clean radiator 21 °C would come out; 25 °C had been planned. The share of sunlight that the dusty radiator took in, 0.35, is the paper's."),
        Case("dust-a16", "Dust", "Battery of the rover of Apollo 16 after its second rest: it did not cool", 48.3, cools(123, 16.5, 0.45, 42), "°C", 7.0, CREEL,
             f"With a clean radiator {clean:.0f} °C would come out. The share that the dusty radiator took in, 0.45, is that of Apollo 15 on the same kind of rest. The mean height of the Sun was taken from the hours of the walks."),
        Case("spares", "Wear", "Spare parts for the life support of the space station through 1,200 days, enough in 995 of 1,000 cases", 9748.0, kg, "kg", 3000.0, OWENS,
             "Calculated from the time between failures of 50 units, published in 2025. It comes out a quarter lower, because the paper also counts how uncertain these times are. The 50 units of the paper weigh 1,377 kg, those of the table 1,533."),
    ]


def cases(astro: Astronomy, climate: MarsClimate) -> list[Case]:
    v: dict[str, Any] = habitat.KIND.begin()
    crew = 3 * (28 + 59 + 84)
    sky = {b: float(links.elevation(astro, b, 35.426667, -116.89, 0.0, np.array([astro.et(f"2028-11-23T{hour:02d}:00:00")]))[0]) for b, (hour, _) in HEIGHTS.items()}
    power, dark = energies(astro, climate), storm(astro, climate)
    worst = max(power, key=lambda x: abs(x[2] / x[1] - 1))
    best, least = max(power, key=lambda x: x[1]), min(power, key=lambda x: x[1])
    note = "The dust in the air and on the cells is what the rover measured. One number for the size and efficiency of the cells is fitted to all 13 days; the course through the year is not."
    drives = drive.littrow()
    mapped = "Mapped are the tracks that the crew left. They went round by a gap in a scarp and to chosen stops, which the way with the least energy does not know."
    return [
        Case("drive-station-2", "Driving", "Apollo 17, from the lander to station 2", 8.224, drives["2"]["way_m"] / 1000, "km", 0.9, HAASE, mapped),
        Case("drive-station-6", "Driving", "Apollo 17, from the lander to station 6", 3.476, drives["6"]["way_m"] / 1000, "km", 0.5, HAASE, mapped),
        Case("drive-rise-2", "Driving", "Height of station 2 above the lander", 178.8, drives["2"]["rises"], "m", 15, HAASE, "The points of the map that is searched lie 79 m apart, on a slope of 16°."),
        Case("operating-pause-2019", "Contact", "Pause in the commands to Mars, 28 August to 7 September 2019", 10, quiet_days(astro, "2019-08-20T00:00:00", 30), "days", 1.0, PAUSE19,
             "The agency gives the dates, not the angle. One angle, 2°, was chosen for both this pause and that of 2023."),
        Case("operating-pause-2023", "Contact", "Pause in the commands to Mars, 11 to 25 November 2023", 14, quiet_days(astro, "2023-11-01T00:00:00", 40), "days", 1.0, PAUSE23),
        Case("operating-sky-mars", "Contact", "Height of Mars over Goldstone on 23 November 2028, 14 h universal time", HEIGHTS["mars"][1], sky["mars"], "°", 0.05, HORIZONS, "24 such values for four stations agree to 0.005°."),
        Case("operating-sky-moon", "Contact", "Height of the Moon over Goldstone on 23 November 2028, 2 h universal time", HEIGHTS["moon"][1], sky["moon"], "°", 0.05, HORIZONS),
        Case("operating-water", "Stores", "Water used on Skylab by three crews of three in 171 days", 1946, crew * v["water_day"], "kg", 400, SKYLAB, "Nothing was won back on Skylab. NASA's value for an early base is somewhat higher than what was used there."),
        Case("operating-food", "Stores", "Food for one person and day, as delivered to the space station from 2017 to 2020", 2.77, v["food_day"], "kg", 0.5, "NASA, International Space Station logistics (NTRS 20210000437)", "The delivered food contains reserves and is not all eaten."),
        Case("operating-energy-worst", "Energy through the year", f"Opportunity on {worst[0]}, the day of 13 that agrees least", worst[1], worst[2], "Wh", 0.12 * worst[1], OPPORTUNITY, note + " In the winter of 2012 the rover stood tilted towards the Sun, which is not in the calculation."),
        Case("operating-energy-most", "Energy through the year", f"Opportunity on {best[0]}, the day with most energy", best[1], best[2], "Wh", 0.12 * best[1], OPPORTUNITY, note),
        Case("operating-energy-least", "Energy through the year", f"Opportunity on {least[0]}, the day with least energy", least[1], least[2], "Wh", 0.12 * least[1], OPPORTUNITY, note),
        Case("operating-storm-first", "Energy in a storm", "Opportunity on 4 June 2018, when half of the light was gone", dark[2][1], dark[2][2], "Wh", 0.2 * dark[2][1], LAST,
             "Dust on the cells is not published for these days. One factor is fitted to 2, 3 and 4 June together."),
        Case("operating-storm-last", "Energy in a storm", "Opportunity on 10 June 2018, its last day, optical depth 10.8", dark[3][1], dark[3][2], "Wh", 0.3 * dark[3][1], LAST,
             "Set: how dark the dust is for solar cells was chosen with this very value, so it proves nothing by itself. On 30 July 2007, in the storm of that year, the rover had 133 Wh at an optical depth of 4.68; "
             "the calculation gives about 190 if no dust settled on the cells. In a storm the true energy can therefore lie a third below the calculated one."),
        *upkeep_cases(),
    ]
