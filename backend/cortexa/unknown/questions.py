"""The open questions of NASA's list that enter a calculation of Cortexa, and the tools that answer them (D-124).

`low` and `high` hold what has been measured or published, nineteen times in twenty; `mid` is the usual value. The true value of a place may lie outside:
one place in ten does. NASA's list: Human Exploration Architecture, data gaps, 17 December 2026 (HSMD-400).
"""

from __future__ import annotations

from dataclasses import dataclass

GAPS = "https://www.nasa.gov/wp-content/uploads/2026/10/hsmd-400-12172026-data-gaps.xlsx"
MARS_SOIL = ("NASA/TM-20200003046, Mars simulants, table 1: soils of Viking, Pathfinder, Spirit and Opportunity", "https://ntrs.nasa.gov/api/citations/20200003046/downloads/20200003046.pdf")
DSNE = ("NASA SLS-SPEC-159, design specification for natural environments, revision I, table 3.4.2.3-1", "https://ntrs.nasa.gov/citations/20210024522")
STEPS = ("NASA SLS-SPEC-159, table 3.4.2.4.5-1: how deep the boots of Apollo sank", "https://ntrs.nasa.gov/citations/20210024522")
BVAD = ("NASA/TP-2015-218570 Rev 2, Life Support Baseline Values, chapter on local resources", "https://ntrs.nasa.gov/citations/20210024855")
OWN = ("Comparisons of Cortexa with measured places", "")


@dataclass(frozen=True, slots=True)
class Question:
    id: str
    world: str
    gap: str  # number in NASA's list
    name: str
    unit: str
    low: float
    mid: float
    high: float
    says: str  # what hangs on it
    source: tuple[str, str]
    kinds: tuple[str, ...]  # inventions that it touches
    log: bool = False
    floor: float = 0.0
    ceiling: float = 1e9
    wide: bool = False  # the same over tens of kilometres, as the air is


ROLL = "NASA TR R-401 (1974): wheels of the Apollo rover on two simulated soils"
QUESTIONS: tuple[Question, ...] = (
    Question("friction", "mars", "DN-020 M", "Inner friction of the soil", "°", 16, 32, 40, "How steep a slope a wheel climbs, and whether a drill finds hold.", MARS_SOIL, ("rover",), floor=8, ceiling=48),
    Question("friction", "moon", "DN-008 L", "Inner friction of the soil", "°", 30, 38, 50, "How steep a slope a wheel climbs.", DSNE, ("rover",), floor=20, ceiling=55),
    Question("cohesion", "mars", "DN-020 M", "How strongly the soil sticks together", "kPa", 0.1, 1.0, 10.6, "The hold of a soft wheel, and whether a hole stays open. It stopped the probe of InSight.", MARS_SOIL, ("rover",), log=True, ceiling=25),
    Question("cohesion", "moon", "DN-008 L", "How strongly the soil sticks together", "kPa", 0.1, 0.3, 1.0, "The hold of a soft wheel, and whether a wall of soil stands.", DSNE, ("rover",), log=True, ceiling=3),
    Question("stiffness", "mars", "DN-020 M", "What the ground bears", "kPa", 5, 32, 200, "How deep wheels sink in.", MARS_SOIL, ("rover",), log=True, floor=1, ceiling=1000),
    Question("stiffness", "moon", "DN-008 L", "How firmly the ground resists sinking", "kPa/cm", 2.3, 9, 32, "How deep wheels sink in.", STEPS, ("rover",), log=True, floor=0.5, ceiling=128),
    Question("rolling", "mars", "DN-020 M", "Share of its load that a wheel needs to roll", "%", 3.5, 6, 12, "The electricity of every drive, and the slope that is climbed.", (ROLL, ""), ("rover",), log=True, floor=2, ceiling=30),
    Question("rolling", "moon", "DN-008 L", "Share of its load that a wheel needs to roll", "%", 3.5, 6, 12, "The electricity of every drive, and the slope that is climbed.", (ROLL, ""), ("rover",), log=True, floor=2, ceiling=30),
    Question("water", "mars", "DN-021 M", "Water in the soil", "%", 0.5, 1.3, 8, "How much soil a plant must heat for each kilogram.", BVAD, ("plant",), log=True, floor=0.05, ceiling=40),
    Question("water", "moon", "DN-007 L", "Ice in the soil, where the Sun never shines", "%", 0.5, 3, 8.5, "How much soil a plant must heat for each kilogram. A crash probe of 2009 found 5.6 ± 2.9 %; from orbit it looks like about 1 %.", BVAD, ("plant",), log=True, floor=0.02, ceiling=30),
    Question("yield", "moon", "DN-010 L", "Oxygen that the soil gives up", "times the usual", 0.4, 1.0, 1.5, "It hangs on the minerals: soil rich in iron gives up to twice as much as that of the highlands.", ("Cortexa's own estimate from the yields of hydrogen, 1 to 5 %, and carbon, 10 to 20 %", ""), ("plant",), log=True, floor=0.2, ceiling=2.2),
    Question("density", "moon", "DN-036 L", "Density of the loose soil", "g/cm³", 1.3, 1.5, 1.74, "How well a heap of soil shields people.", DSNE, ("habitat",), floor=0.9, ceiling=2.1),
    Question("density", "mars", "DN-020 M", "Density of the loose soil", "g/cm³", 1.0, 1.4, 2.0, "How well a heap of soil shields people.", MARS_SOIL, ("habitat",), floor=0.8, ceiling=2.4),
    Question("dust", "mars", "DN-053 M", "Light that dust takes from solar cells each day", "%", 0.018, 0.28, 2.2, "How long solar cells feed a machine. The wind that cleans them is in it.", ("NASA's list of data gaps, DN-052: Pathfinder 0.28 % a day; Landis and Jenkins 0.018 to 2.2 %", GAPS), ("power", "rover"), log=True, floor=0.005, ceiling=4, wide=True),
    Question("warmth", "mars", "DN-022 M", "Difference of the air and the ground from the climate table", "°C", -8, 0, 8, "Heating, and what survives the night.", OWN, ("rover", "habitat", "power", "plant", "suit"), floor=-25, ceiling=25),
    Question("warmth", "moon", "DN-035 L", "Difference of the ground from the calculated warmth", "°C", -8, 0, 8, "Heating, and what survives the night.", OWN, ("rover", "habitat", "power", "plant", "suit"), floor=-25, ceiling=25),
    Question("light", "mars", "DN-022 M", "Sunlight compared with the climate table", "%", 92, 100, 108, "What solar cells give.", OWN, ("rover", "power"), floor=70, ceiling=125, wide=True),
    Question("wind", "mars", "DN-022 M", "Wind compared with the climate table", "%", 50, 100, 150, "Cooling. The table is an average over 300 km; hills and craters make their own wind.", OWN, ("rover", "habitat", "power", "suit"), floor=10, ceiling=300),
)
BY = {(q.world, q.id): q for q in QUESTIONS}


@dataclass(frozen=True, slots=True)
class Tool:
    id: str
    name: str
    about: str
    tells: dict[str, float]  # question -> error, as a share of the distance from the usual to the farthest value
    days: float
    real: str
    worlds: tuple[str, ...] = ("mars", "moon")


# The days and the errors are assumptions of Cortexa, unless `real` names a figure.
TOOLS: tuple[Tool, ...] = (
    Tool("cone", "Cone and vane", "A cone is pressed into the soil and a small vane turned in it.", {"stiffness": 0.10, "cohesion": 0.15, "friction": 0.15}, 1, "Lunokhod 1 and 2 did this hundreds of times on their way"),
    Tool("wheel", "Single wheel on trial", "A driven wheel is loaded and turned until it slips.", {"rolling": 0.08, "friction": 0.10, "stiffness": 0.20}, 2, "Spirit and Opportunity dug trenches with one wheel"),
    Tool("drill", "Drill with oven", "Soil from a metre down is heated, and what escapes is weighed.", {"water": 0.10, "density": 0.15}, 5, "TRIDENT on PRIME-1, and the drill of ESA's PROSPECT"),
    Tool("neutrons", "Neutron counter", "Counts neutrons that hydrogen in the ground has slowed. Fast and rough.", {"water": 0.35}, 1, "DAN on Curiosity; NSS for VIPER"),
    Tool("minerals", "Mineral analysis", "Rays show which minerals the soil is made of.", {"yield": 0.12, "density": 0.25}, 2, "CheMin on Curiosity", ("moon",)),
    Tool("weather", "Weather mast", "Warmth, wind and light through ten days.", {"warmth": 0.12, "wind": 0.15, "light": 0.10}, 10, "MEDA on Perseverance", ("mars",)),
    Tool("thermometer", "Thermometer in the ground", "The warmth of the ground through a whole day and night there.", {"warmth": 0.10}, 30, "ChaSTE on Chandrayaan-3", ("moon",)),
    Tool("cell", "Solar cell that is left to the dust", "One cell stays uncovered, one is covered, for two months.", {"dust": 0.15, "light": 0.15}, 60, "The dust cell of Pathfinder's rover measured 0.28 % a day", ("mars",)),
)
TOOL = {t.id: t for t in TOOLS}


def of(world: str, kind: str | None = None) -> list[Question]:
    return [q for q in QUESTIONS if q.world == world and (kind is None or kind in q.kinds)]
