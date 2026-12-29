"""How far a calculation can be trusted, by the eleven factors of NASA-STD-7009B, appendix E (D-90).

Each factor has a level from 0 to 4. The standard asks that they are not combined into one figure, and Cortexa does not do so.
The levels are given by Cortexa itself, on the strict side: where two levels are possible, the lower one stands. No agency has seen them.
"""

from __future__ import annotations

from typing import Any

SOURCE = "NASA-STD-7009B, appendix E, tables 5 to 20"
FACTORS: dict[str, tuple[str, str, str]] = {  # id: name, group, the question
    "data": ("Data of the method", "method", "Where do the constants and tables inside the calculation come from?"),
    "verification": ("Verification", "method", "Is the calculation programmed correctly?"),
    "validation": ("Validation", "method", "Does it agree with measurements on real things?"),
    "review": ("Review of the method", "method", "Has anyone else examined how it was made?"),
    "management": ("Management of the method", "method", "Is it controlled how the calculation changes?"),
    "use": ("Fitness for this use", "result", "Is the calculation used for what it was made for?"),
    "inputs": ("Entered values", "result", "Where do the values come from, and how sure are they?"),
    "uncertainty": ("Uncertainty", "result", "Is it known how much the result can be off?"),
    "robustness": ("Sensitivity", "result", "Is it known which values the result hangs on?"),
    "seen": ("Review of the result", "result", "Has anyone else examined this result?"),
    "kept": ("Management of the result", "result", "Is it recorded how the result came about?"),
}
WORDS = ("insufficient evidence", "low", "fair", "good", "very good")

# What the published cases cover, for each calculation and world. Two: real hardware measured in such conditions, for some of what matters.
VALIDATION: dict[tuple[str, str], tuple[int, str]] = {
    ("suit", "moon"): (2, "Compared with 18 excursions of Apollo on the Moon: oxygen, cooling water and electricity."),
    ("suit", "mars"): (1, "Nobody has worn a suit on Mars. Its insulation in thin gas is compared with laboratory figures of NASA, the whole suit only with Apollo on the Moon."),
    ("rover", "moon"): (2, "Compared with the rover of Apollo 15 and 17: electricity for each drive, and the slope that its wheels climb."),
    ("rover", "mars"): (2, "Pull and slip are compared with the test rovers of Spirit, Opportunity and Curiosity in sand on Earth. The electricity of a drive is compared only with Apollo on the Moon."),
    ("habitat", "moon"): (1, "No house has stood on the Moon. The wall is compared with a burst test on Earth, the breath with human figures, the radiation with a calculation of NASA."),
    ("habitat", "mars"): (1, "No house has stood on Mars. The wall is compared with a burst test on Earth, the breath with human figures, the radiation with a calculation of NASA."),
    ("power", "moon"): (1, "The reactor is compared with a test in a vacuum chamber on Earth. No power station on the Moon has been compared."),
    ("power", "mars"): (2, "Compared with the solar panels of InSight and the radioisotope source of Curiosity on Mars."),
    ("plant", "moon"): (1, "No plant has worked on the Moon. The electric part follows laws that MOXIE confirmed on Mars; the yield of the soil is entered."),
    ("plant", "mars"): (2, "Compared with MOXIE, which made oxygen on Mars, at a hundredth of the size that people need."),
    ("relay", "moon"): (1, "The laws are the same as at Mars; no relay at the Moon has been compared."),
    ("relay", "mars"): (2, "Compared with Mars Reconnaissance Orbiter and the data that it carried for Curiosity."),
    ("operation", "moon"): (1, "The warmth of the batteries of two Apollo rovers under dusty radiators comes out within 6 °C, the spares of a station for 1,200 days a quarter below NASA's own figure. No base has run on the Moon."),
    ("operation", "mars"): (2, "Compared with years of machines on Mars: energy of the cells, dust, the storms of 2007 and 2018, pauses of commands and contact. No base has run on Mars."),
    ("laboratory", ""): (2, "Four machines that exist, rebuilt from blocks alone, come out as measured: the nuclear engine NERVA, the fuel cell of the Space Shuttle, the ion engine NEXT, thermoelectric couples. What a machine weighs is an estimate: four power stations agree within 40 percent, a small apparatus of the space station not at all. A new combination of blocks is compared with nothing."),
    ("expedition", "mars"): (1, "The landing is compared with six machines that landed there and with NASA's studies for 20 t; the ways with three figures of NASA; the ascent vehicle with one. All 26 agree. The dose rests on a forecast of the Sun. No crewed journey to Mars exists to compare with."),
    ("unknown", ""): (1, "Three real surprises come out with the cause that was found later, and are missed with what was known before: the probe of InSight, the touch of Bennu, the dust on Opportunity. What lies hidden in Cortexa itself is an invention within published bounds."),
    ("faults", ""): (1, "What a fault does to a flight is compared with Apollo 13, with the place where Falcon 9 CRS-7 was lost, with the Proton of 2010, and after the climb with Luna 25, Schiaparelli, Mars Polar Lander and Genesis. That causes are found in the readings has been tried only on faults of Cortexa itself."),
    ("walls", ""): (2, "Buckling is compared with a tank that NASA crushed in 2009, bursting with a test tank of Starship. The loads of a whole flight on a whole rocket are compared with nothing."),
    ("sound", ""): (2, "Compared with 40 measurements of seven rockets; 35 agree within 3 dB or the stated width, five do not: SLS at 32 and 50 km, close beside the pad of Antares, and the pitch of Antares and of the Saturn V. How much of its jet a rocket turns into sound differs from one to the next by a factor of two, and nobody can say it beforehand. What a laptop plays is an illustration of it."),
    ("orbit", ""): (2, "The model of the break-ups is NASA's own. How long the clouds stay agrees with four real ones within a fifth, how far they spread with one. The manoeuvres of a Starlink satellite set the one free number; those of the station come out half as many again as in reality."),
    ("safety", ""): (1, "Four real directions are judged as in reality, the falling point is exact without air, and the blast agrees with the one real explosion whose reach is known. The number of casualties itself has no comparison."),
    ("campaign", ""): (1, "The rule that scores objectives gives the published outcome of all 24 objectives of flights 12 to 16. The number of tankers lies inside a very wide published range, which proves little."),
    ("ground", ""): (2, "Compared with the passes of Landsat, with Svalbard, and with the relay satellites of NASA. The share that a satellite serves has no comparison; only its parts have."),
    ("fleet", ""): (2, "Compared with all 135 launches of Falcon in 2026. The steps were sized on its shortest turns, so only the whole is supported, not the single steps."),
    ("fit", ""): (2, "Compared with 19 real payloads and the rockets they went or are to go on, none of which is refused, and with seven that are too large for a published reason, all of which are."),
    ("flight", ""): (2, "Compared with the measured path of Artemis II, with Apollo 11, a Saturn V, the landing of Perseverance and first stages of Falcon 9 that came back."),
}


def of(what: str, world: str = "", *, agree: tuple[int, int] = (0, 0), values: list[str] | None = None, ranges: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """The eleven factors for one result. `agree`: published cases that agree, and all of them. `values`: the basis of each uncertain value.
    `ranges`: the outcome of the ranges that belong to it, if they were calculated."""
    level, why = VALIDATION.get((what, world)) or VALIDATION.get((what, "")) or (0, "There is no comparison with reality for this calculation.")
    good, all_ = agree
    if all_ and good < all_:
        level, why = 0, f"{all_ - good} of {all_} published cases do not agree on this computer."
    bases = values or []
    known = sum(1 for b in bases if b in ("published", "measured"))
    share = known / len(bases) if bases else 0.0
    count = f"{known} of {len(bases)} uncertain values are published or measured." if bases else "The values that went in are recorded."
    if ranges:
        inputs, spread, hangs = (2 if share > 0.5 else 1 if known else 0), 2, 2
    else:
        inputs, spread, hangs = (1 if known or not bases else 0), 1, 0
    n = (ranges or {}).get("combinations", 0)
    rows: dict[str, tuple[int, str, str]] = {
        "data": (1, "The constants name their sources, most of them documents of NASA. For many of them no uncertainty is stated.", "An uncertainty for every constant inside the calculation."),
        "verification": (1, "Automatic tests run before every version, against textbook cases and energy balances. They do not cover every combination, and the error of the numbers is not estimated everywhere.", "A written plan of tests for every part, with the numerical error of each."),
        "validation": (level, why, "Measurements on the real thing in the real place."),
        "review": (0, "Nobody outside this project has examined the method.", "A review by an engineer of the field."),
        "management": (1, "Every change is recorded with its reason and every version is numbered. The process is informal: one owner and one builder.", "A formally approved process with separate roles."),
        "use": (1, "The calculation is made for this use and states what it leaves out. It has not been used before in a real project.", "Use in real projects of the same kind."),
        "inputs": (inputs, count + (" Their ranges are estimated." if ranges else " Their ranges have not been calculated for this version."), "Measured values, each with its own uncertainty, instead of estimates." if ranges else "Calculate the ranges, and replace estimates by measured values."),
        "uncertainty": (spread, f"The uncertainty of the values was carried through {n} combinations. The error of the method itself is not in it." if ranges else "The sources of uncertainty are named in words only.", "The error of the method carried along, and published distributions for the values." if ranges else "Calculate the ranges."),
        "robustness": (hangs, "It is calculated how the result changes with each value alone. How two values act together is not listed." if ranges else "It has not been calculated which values the result hangs on.", "The influence of pairs of values." if ranges else "Calculate the ranges."),
        "seen": (0, "Nobody else has examined this result.", "Give the exported file to an engineer and ask for a written answer."),
        "kept": (1, "Kept with the result: every value, the conditions, the version of the program and fingerprints of the data. The process is informal.", "A formally approved process."),
    }
    return [{"id": id, "name": name, "group": group, "asks": asks, "level": rows[id][0], "word": WORDS[rows[id][0]], "why": rows[id][1], "raise": rows[id][2]} for id, (name, group, asks) in FACTORS.items()]
