"""Machines that exist, rebuilt from the blocks alone, beside what was measured on them (D-126)."""

from __future__ import annotations

from functools import lru_cache
from math import sqrt

from cortexa.core.cases import Case
from cortexa.laboratory import known, machine, weight


def push(a: dict, id: str = "") -> float:
    """N of the strongest push on a moving mass."""
    return max(f for s in a["stores"] if s["kind"] == "mover" and (not id or s["id"] == id) for f in s["push"].values())


def couple(zt: float, hot: float, cold: float) -> float:
    """% of the heat that a couple turns into electricity, taken from the flows of a machine and not from the formula."""
    m = {"place": "space", "hours": 1, "stores": [known.store("hot", "body", "Hot", kg=1e6, cp=1000, t0=hot, bears=3000), known.store("cold", "body", "Cold", kg=1e6, cp=1000, t0=cold), known.store("bus", "bus", "Lines", wh=1e6)],
         "processes": [known.does("couples", "thermo", ports={"hot": "hot", "cold": "cold", "bus": "bus"}, wk=5, zt=zt)], "goals": []}
    f = {x["to"]: x["watt"] for x in machine.answer(machine.clean(m))["flows"]}
    return f["bus"] / (f["bus"] + f["cold"]) * 100


def small_sterling() -> dict:
    """The generator ASRG from the blocks: two heat modules, two small Stirling engines, a housing with fins."""
    return {"place": "space", "hours": 72, "stores": [known.store("hot", "body", "Heat source", kg=3.2, cp=700, t0=1030, bears=1200), known.store("shell", "body", "Housing", kg=5.5, cp=900, t0=350, bears=450), known.store("bus", "bus", "Lines", wh=20, start=50)],
            "processes": [known.does("decay", "nuclear", ports={"body": "hot"}, watt=500, half=87.7), known.does("engine", "engine", ports={"hot": "hot", "cold": "shell", "bus": "bus"}, wk=0.7, share=45), known.does("wall", "conduct", ports={"from": "hot", "to": "shell"}, wk=0.05),
                          known.does("fins", "radiate", ports={"body": "shell"}, m2=0.6, emits=0.88, takes=0.2, seen=0), known.does("craft", "load", ports={"bus": "bus"}, watt=135)], "goals": []}


def curiosity() -> dict:
    """The generator of Curiosity: eight heat modules, couples, and a housing whose fins give off what is left."""
    m = known.generator(2000, 3.2, 0.45, 1.5, 100)
    for s, kg in zip(m["stores"], (12.8, 7.5), strict=False):
        s["values"]["kg"] = kg  # its modules and its fins themselves: nothing else holds the warmth
    m["stores"][0]["values"]["t0"], m["stores"][1]["values"]["t0"] = 931.0, 398.0  # the warmth at which it settles
    return m


def town() -> dict:
    """Forty kilowatts on the Moon: Kilopower with everything four times as large."""
    m = known.kilopower()
    big = {("fission", "watt"): 190e3, ("engines", "wk"): 235.0, ("wall", "wk"): 20.0, ("fins", "m2"): 170.0, ("base", "watt"): 40e3, ("core", "kg"): 1000.0, ("cold", "kg"): 800.0, ("bus", "wh"): 20000.0}
    for x in (*m["stores"], *m["processes"]):
        for k in x["values"]:
            x["values"][k] = big.get((x["id"], k), x["values"][k])
    return m


def breath() -> dict:
    """The oxygen generator of the space station: 9.25 kg a day from water."""
    return {"place": "space", "hours": 24, "stores": [known.store("bus", "bus", "Lines", wh=100, start=50), known.store("w", "tank", "Water", "H2O", kg=20, room=20), known.store("o", "tank", "Oxygen", "O2", kg=0, room=1, t=293), known.store("h", "tank", "Hydrogen", "H2", kg=0, room=0.1, t=293)],
            "processes": [known.does("cells", "cells", ports={"bus": "bus"}, m2=0.01, share=30), known.does("split", "turn", equation="2 H2O -> O2 + 2 H2", ports={"energy": "bus"}, rate=9.25 / 24, share=60)], "goals": []}


def weights() -> list[Case]:
    """What the estimate says of machines that were built or drawn through to the last part."""
    def of(m: dict) -> float:
        w = machine.answer(machine.clean(m))["weight"]
        return w["whole"]
    note = "The estimate knows one figure for each kind of block; within 40 % it is as good as a first sketch can be."
    rows = (("asrg", "ASRG, a radioisotope generator with Stirling engines, 140 W", 20.84, of(small_sterling()), "NASA, Development of Advanced Stirling Radioisotope Generator (2007)", "Built. Its heat module is one of the figures behind the estimate."),
            ("mmrtg", "MMRTG, the generator of Curiosity, 110 W", 44.8, of(curiosity()), "NASA, MMRTG", ""),
            ("kilopower", "Kilopower, 10 kW on the Moon", 1545.0, of(known.kilopower()), weight.CAMP, "Drawn. Its reactor and shield are among the figures behind the estimate."),
            ("forty", "Reactor with 40 kW for the Moon", 7446.0, of(town()), "A deployable 40 kWe lunar fission surface power concept (NASA, 2022)", "Drawn, by another group than the figures behind the estimate."),
            ("ogs", "Oxygen generator of the space station", 676.0, of(breath()), "Would current ISS recycling life support systems save mass on a Mars transit? (ICES 2017)", "Not met, by far. In a cabinet of the station pumps, valves, sensors and controls weigh fifty times what makes the oxygen. For small apparatus in which people live the estimate is worthless."))
    return [Case(f"weight-{i}", "What it weighs", n, real, kg, "kg", 0.4 * real, src, f"{more} {note}".strip() if more[:7] != "Not met" else more) for i, n, real, kg, src, more in rows]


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
        *weights(),
    )


def helicopter() -> tuple[float, float]:
    """W that nature asks to hover with 1.8 kg on a rotor of 1.21 m in the air of Ingenuity's first flight, and the 210 W that it took."""
    weight = 1.8 * 3.71
    return weight**1.5 / sqrt(2 * 0.0165 * 3.14159 * 1.21**2 / 4), 210.0
