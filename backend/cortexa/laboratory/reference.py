"""Machines that exist, rebuilt from the blocks alone, beside what was measured on them (D-126)."""

from __future__ import annotations

from functools import lru_cache
from math import sqrt

from cortexa.core.cases import Case
from cortexa.laboratory import known, machine


def push(a: dict, id: str = "") -> float:
    """N of the strongest push on a moving mass."""
    return max(f for s in a["stores"] if s["kind"] == "mover" and (not id or s["id"] == id) for f in s["push"].values())


def couple(zt: float, hot: float, cold: float) -> float:
    """% of the heat that a couple turns into electricity, taken from the flows of a machine and not from the formula."""
    m = {"place": "space", "hours": 1, "stores": [known.store("hot", "body", "Hot", kg=1e6, cp=1000, t0=hot, bears=3000), known.store("cold", "body", "Cold", kg=1e6, cp=1000, t0=cold), known.store("bus", "bus", "Lines", wh=1e6)],
         "processes": [known.does("couples", "thermo", ports={"hot": "hot", "cold": "cold", "bus": "bus"}, wk=5, zt=zt)], "goals": []}
    f = {x["to"]: x["watt"] for x in machine.answer(machine.clean(m))["flows"]}
    return f["bus"] / (f["bus"] + f["cold"]) * 100


@lru_cache(maxsize=1)
def cases() -> tuple[Case, ...]:
    engine = push(machine.answer(machine.clean(known.nerva())))
    burns = {w: next(f["kg"] for f in machine.answer(machine.clean(known.shuttle(v, w)))["flows"] if f.get("kg") and f["from"] == "o2") / 24 for v, w in ((29.8, 7000.0), (28.5, 12000.0))}
    ion = push(machine.answer(machine.clean(known.ion())))
    flow = 91 * known.KG_LB
    volts = "The voltage of 32 cells in a row is read from the manual's curve; the oxygen follows from the books of matter and energy."
    return (
        Case("nerva-thrust", "Nuclear rocket", "Thrust of NERVA from the power of its reactor and its flow of hydrogen", 75000 * known.LB / 1000, engine / 1000, "kN", 12.0, known.NERVA, "Taken: 1,575 MW and 91 lb/s. The temperature is not entered; it follows. The nozzle reaches 98 % of what nature allows, a usual value."),
        Case("nerva-isp", "Nuclear rocket", "Its specific impulse", 825.0, engine / flow / 9.80665, "s", 25.0, known.NERVA),
        Case("couple-flown", "Generator", "Couples of silicon and germanium between 1,275 and 475 K", 8.5, couple(0.53, 1275, 475), "%", 1.0, known.JPF, "Resistance and heat at the joints of the couple are not calculated; so it comes out too good."),
        Case("couple-new", "Generator", "Couples of new materials between 1,275 and 475 K", 14.5, couple(1.2, 1275, 475), "%", 2.0, known.JPF, "Published: 14 to 15 % with ZT 1.15 to 1.25."),
        Case("shuttle-7", "Fuel cell", "Oxygen used by a fuel cell of the Space Shuttle at 7 kW", 5.026 * known.KG_LB, burns[7000.0], "kg/h", 0.07, known.SHUTTLE, volts),
        Case("shuttle-12", "Fuel cell", "The same at 12 kW", 9.072 * known.KG_LB, burns[12000.0], "kg/h", 0.13, known.SHUTTLE, volts),
        Case("next", "Ion engine", "Thrust of the ion engine NEXT at 6.86 kW", 0.237, ion, "N", 0.005, known.NEXT, "Taken: speed of the exhaust and efficiency, both measured on the same engine."),
    )


def helicopter() -> tuple[float, float]:
    """W that nature asks to hover with 1.8 kg on a rotor of 1.21 m in the air of Ingenuity's first flight, and the 210 W that it took."""
    weight = 1.8 * 3.71
    return weight**1.5 / sqrt(2 * 0.0165 * 3.14159 * 1.21**2 / 4), 210.0
