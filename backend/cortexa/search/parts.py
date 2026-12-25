"""What each part of an invention weighs, so that a search cannot make anything large for nothing (D-91).

A calculation of the proving ground takes a battery of any size without asking what it weighs. A search would use that at once.
Here every size that a search may change stands in a part with a mass, or is named as free with the thing that holds it back.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from math import pi
from typing import Any

from cortexa.proving.relay import WORLDS

V = dict[str, Any]
CELLS = "Energy Storage Technologies for Future Planetary Science Missions, JPL D-101146, table 3-4"
PANELS = "Solar Power Technologies for Future Planetary Science Missions, JPL D-101316, table 3-3"
RADIATORS = "Juhasz, NASA/TP-1998-207427: 6 to 7 kg/m² for a loop with a pump"
PACK = "Lobmeyer and others, ICES-2025-90, table 3"
BVAD = "Life Support Baseline Values and Assumptions Document, NASA/TP-2015-218570, Rev. 2"
SUN = 1361.0


@dataclass(frozen=True, slots=True)
class Figure:
    """One figure from which a mass follows. The owner may replace it."""
    id: str
    name: str
    unit: str
    value: float
    basis: str
    source: str
    more: bool = True  # whether a larger value makes the part heavier


@dataclass(frozen=True, slots=True)
class Part:
    id: str
    name: str
    fields: tuple[str, ...]  # the sizes on which its mass depends
    kg: Callable[[V, dict[str, float]], float]
    figures: tuple[Figure, ...] = ()
    into: str = ""  # the mass on the form that contains it


def _battery(into: str = "") -> Part:
    return Part("battery", "Battery", ("battery",), lambda v, f: v["battery"] / f["battery.energy"],
                (Figure("battery.energy", "Energy of a finished battery", "Wh/kg", 104, "published", f"{CELLS}: the battery of Curiosity. The others of that table reach 75 to 110", False),), into)


def _sheet(id: str, name: str, field: str, figure: Figure, into: str = "", times: str = "") -> Part:
    return Part(id, name, (field, times) if times else (field,), lambda v, f: v[field] * f[figure.id] * (v[times] if times else 1), (figure,), into)


def _sum(id: str, name: str, field: str, tank: Figure, into: str = "") -> Part:
    return Part(id, name, (field,), lambda v, f: v[field] * (1 + f[tank.id]), (tank,), into)


FLAT = Figure("cells.sheet", "Mass of the panels", "kg/m²", 2.25, "published", f"{PANELS}: 338 W/m² and 150 W/kg for arrays that unfold")
STIFF = Figure("cells.sheet", "Mass of the panels", "kg/m²", 4.1, "published", f"{PANELS}: 330 W/m² and 80 W/kg for stiff panels")
COLD = Figure("radiator.sheet", "Mass of the radiator", "kg/m²", 6.5, "published", RADIATORS)
ATOMIC = Figure("atomic.mass", "Mass of an atomic source", "kg/W", 0.41, "published", f"{BVAD}, table 3-16: 45 kg for the 110 W of Curiosity")
WARMER = Figure("heater.mass", "Mass of the heater", "kg/W", 0.001, "estimate", "Order of size of heating foils with their wires")
SORBENT = {
    "metox": Figure("co2.sorbent", "Mass for each kilogram of carbon dioxide", "kg/kg", 5.3, "published", "Wickham and others, ICES-2025-459: silver oxide alone, without its case"),
    "lioh": Figure("co2.sorbent", "Mass for each kilogram of carbon dioxide", "kg/kg", 3.0, "estimate", "The chemistry alone takes 1.1; the cartridge comes on top"),
    "own": Figure("co2.sorbent", "Mass for each kilogram of carbon dioxide", "kg/kg", 5.0, "estimate", "As metal oxide"),
}
DENSITY = {"foil": 60.0, "fibre": 80.0, "aerogel": 130.0, "own": 100.0}


def _suit(v: V) -> list[Part]:
    tank = "Mass of the tank for each kilogram"
    oxygen, water = Figure("oxygen.tank", f"{tank} of oxygen", "kg/kg", 2.46, "published", PACK), Figure("water.tank", f"{tank} of water", "kg/kg", 0.14, "published", PACK)
    out = [_battery("pack_kg"), _sum("oxygen", "Oxygen and its tank", "oxygen", oxygen, "pack_kg"), _sum("reserve", "Emergency oxygen and its tank", "reserve", oxygen, "pack_kg"),
           Part("cover", "Insulation", ("thickness",), lambda v, f: v["thickness"] / 1000 * v["area"] * f["cover.density"],
                (Figure("cover.density", "Density of the insulation", "kg/m³", DENSITY[v["insulation"]], "estimate", "Order of size for this kind of insulation"),), "garment_kg"),
           _sheet("heater", "Heater", "heater", WARMER, "pack_kg")]
    if v["cooler"] != "radiator":
        out.append(_sum("water", "Cooling water and its tank", "water", water, "pack_kg"))
    out.append(_sheet("radiator", "Radiator", "radiator", COLD, "pack_kg"))
    if v["scrubber"] == "swing":
        out.append(Part("co2", "Beds for carbon dioxide", (), lambda _, f: f["co2.beds"], (Figure("co2.beds", "Mass of the beds", "kg", 4.0, "published", "Papale and others, SAE 2006-01-2203: the goal for the device"),), "pack_kg"))
    else:
        out.append(_sheet("co2", "Means against carbon dioxide", "co2_capacity", SORBENT[v["scrubber"]], "pack_kg"))
    return out


def _rover(v: V) -> list[Part]:
    wheel = Figure("wheel.sheet", "Mass of a wheel for its diameter times its width", "kg/m²", 28.9, "estimate", "Worked out from the Apollo rover: 53.3 N on Earth at 0.818 by 0.23 m (Costes and others, NASA TR R-401)")
    out = [_battery("mass"), Part("wheels", "Wheels", ("wheel_d", "wheel_w", "wheels"), lambda v, f: v["wheels"] * v["wheel_d"] * v["wheel_w"] * f["wheel.sheet"], (wheel,), "mass")]
    if v["source"] == "solar":
        out.append(_sheet("cells", "Solar panels", "area", STIFF, "mass"))
    if v["source"] == "atomic":
        out.append(_sheet("atomic", "Atomic source", "atomic_w", ATOMIC, "mass"))
    return out


def _habitat(v: V) -> list[Part]:
    def wall(v: V) -> float:
        return (pi * v["across"] * v["long"] + pi / 2 * v["across"] ** 2) * v["modules"]

    mars = v["body"] == "mars"
    given = Figure("given.mass", "Mass of the power station for each watt", "kg/W", 0.087 if mars else 0.076, "published", f"{BVAD}, table 3-{'4' if mars else '3'}: usual value on the surface")
    shell = (Part("shell", "Shell", ("across", "long", "thick_mm", "modules"), lambda v, f: wall(v) * v["thick_mm"] / 1000 * f["shell.density"], (Figure("shell.density", "Density of the metal", "kg/m³", 2700, "published", "Aluminium"),))
             if v["wall"] == "metal" else Part("shell", "Shell", ("across", "long", "modules"), lambda v, _: wall(v) * v["areal"]))
    return [shell, _battery(), _sheet("heater", "Heater", "heater", WARMER),
            _sum("oxygen", "Oxygen and its tanks", "oxygen_kg", Figure("oxygen.tank", "Mass of the tank for each kilogram of oxygen", "kg/kg", 1.45, "published", f"{BVAD}, table 4-4")),
            _sum("air", "Air in store and its tanks", "spare_kg", Figure("air.tank", "Mass of the tank for each kilogram of air", "kg/kg", 1.93, "published", f"{BVAD}, table 4-4, nitrogen")),
            _sum("water", "Water and its tanks", "water_kg", Figure("water.tank", "Mass of the tank for each kilogram of water", "kg/kg", 0.14, "estimate", f"As in the pack of a suit: {PACK}")),
            Part("food", "Food", ("food_kg",), lambda v, _: v["food_kg"]),
            _sheet("co2", "Machine against carbon dioxide", "co2_kg", Figure("co2.machine", "Its mass for each kilogram a day", "kg/kg", 35, "estimate", "Order of size of the machine of the space station")),
            _sheet("radiator", "Radiator", "plate", COLD),
            Part("given", "Power station", ("day_w", "night_w"), lambda v, f: max(v["day_w"], v["night_w"]) * f["given.mass"], (given,))]


def _power(v: V) -> list[Part]:
    out = [_battery()]
    if v["source"] == "solar":
        out.append(_sheet("cells", "Solar panels", "area", FLAT, times="units"))
    elif v["source"] == "atomic":
        out.append(_sheet("atomic", "Atomic source", "atomic_w", ATOMIC, times="units"))
    elif v["source"] == "reactor":
        out.append(_sheet("reactor", "Reactor and engines", "reactor_heat", Figure("reactor.mass", "Mass of the reactor for each watt of heat", "kg/W", 0.039, "estimate", f"Worked out from {BVAD}, table 3-16: about 2,000 kg for 10 kW, less its radiator of 50 m²"), times="units"))
    if v["source"] in ("atomic", "reactor"):
        out.append(_sheet("radiator", "Radiator", "radiator", COLD, times="units"))
    return out


def _plant(v: V) -> list[Part]:
    mars = v["body"] == "mars"
    return [_sheet("given", "Power station", "given_w", Figure("given.mass", "Mass of the power station for each watt", "kg/W", 0.087 if mars else 0.076, "published", f"{BVAD}, table 3-{'4' if mars else '3'}: usual value on the surface"))]


def _relay(v: V) -> list[Part]:
    weak = WORLDS[v["body"]][5] / SUN
    def all_(v: V) -> float:
        return v["each"] * v["planes"]

    return [Part("craft", "Satellites without the parts below", ("each", "planes"), lambda v, f: all_(v) * f["craft.mass"], (Figure("craft.mass", "Mass of one satellite without them", "kg", 300, "estimate", "None; enter your own"),)),
            Part("cells", "Solar panels", ("panel_w",), lambda v, f: all_(v) * v["panel_w"] / weak / f["cells.power"], (Figure("cells.power", "Power of the panels near the Earth", "W/kg", 150, "published", f"{PANELS}, arrays that unfold", False),)),
            Part("battery", "Batteries", ("battery",), lambda v, f: all_(v) * v["battery"] / f["battery.energy"], _battery().figures),
            Part("dish", "Dishes", ("dish",), lambda v, f: all_(v) * pi / 4 * v["dish"] ** 2 * f["dish.sheet"], (Figure("dish.sheet", "Mass of the dish", "kg/m²", 5, "estimate", "Order of size for dishes of carbon fibre"),))]


MAKERS: dict[str, Callable[[V], list[Part]]] = {"suit": _suit, "rover": _rover, "habitat": _habitat, "power": _power, "plant": _plant, "relay": _relay}
WHOLE = {"suit": ("garment_kg", "pack_kg"), "rover": ("mass",)}  # the form names the mass of the whole thing: it is the sum of these fields
FREE = {  # sizes without a mass of their own, and what holds them back
    "habitat": {"cover_cm": "Soil of the place. The work of heaping it up is not judged"},
    "power": {"cold_c": "A cold engine gives more and needs a larger radiator"},
    "plant": {"pump": "A larger pump takes more electricity. Its own mass is not published", "count": "More cells take more electricity. Their mass is not published", "dig": "More soil takes more heat"},
    "relay": {"low_km": "Lower is nearer and sees less", "high_km": "Higher sees more and is farther", "tilt": "Decides which places are seen"}}
CARE = {  # what the calculations do not hold against a size, although it weighs something
    "rover": {"wheel_d": "Smaller wheels climb only smaller stones, which is not calculated", "wheel_w": "Narrow wheels wear out sooner, which is not calculated"},
    "habitat": {"thick_mm": "Launch, handling and stones from the sky may ask for a thicker wall. That is not calculated"},
    "relay": {"dish": "A larger dish must be pointed more exactly, which is not calculated"}}
APART = {("rover", "source", "none"): "Changes what it must do: it is used once or charged elsewhere"}  # choices that a search tries only when asked to
WIDER = {("plant", "given_w"): 30.0, ("plant", "dig"): 10.0, ("plant", "count"): 10.0, ("power", "atomic_w"): 30.0, ("power", "reactor_heat"): 10.0, ("power", "radiator"): 10.0, ("rover", "atomic_w"): 10.0}  # other parts need far more or less than the present ones
WHOLE_NUMBERS = ("count", "each", "planes", "units", "wheels", "modules")
CHOICES = {"suit": ("insulation", "scrubber", "cooler"), "rover": ("source",), "habitat": ("wall",), "power": ("source",), "plant": ("process",), "relay": ()}
ROOM = {("suit", "radiator"): (0.0, 1.14), ("suit", "heater"): (0.0, 300.0), ("suit", "thickness"): (1.0, 40.0), ("habitat", "night_w"): (0.0, 0.0), ("habitat", "cover_cm"): (0.0, 300.0),
        ("relay", "tilt"): (0.0, 180.0), ("relay", "each"): (1.0, 4.0), ("relay", "planes"): (1.0, 3.0), ("power", "cold_c"): (0.0, 300.0)}  # where a quarter to four times the present value makes no sense
USUAL = {"suit": ("battery", "oxygen", "reserve", "water", "co2_capacity", "thickness", "radiator", "heater"), "rover": ("battery", "area", "atomic_w", "wheel_d", "wheel_w"),
         "habitat": ("thick_mm", "oxygen_kg", "water_kg", "food_kg", "spare_kg", "co2_kg", "plate", "battery", "day_w", "heater"), "power": ("area", "battery", "atomic_w", "reactor_heat", "radiator", "cold_c"),
         "plant": ("pump", "count", "dig", "given_w"), "relay": ("low_km", "high_km", "each", "planes", "panel_w", "battery", "dish")}  # what a search changes unless the owner says otherwise


def of(kind: str, v: V, own: dict[str, float] | None = None) -> list[Part]:
    """The parts of this design. `own`: figures of the owner's, by id."""
    own = own or {}
    return [replace(p, figures=tuple(replace(f, value=own[f.id], basis="entered", source="You") if f.id in own else f for f in p.figures)) for p in MAKERS[kind](v)]


def weigh(parts: list[Part], v: V, better: dict[str, float] | None = None) -> dict[str, float]:
    """kg of each part. `better`: other values of single figures."""
    better = better or {}
    return {p.id: float(p.kg(v, {f.id: better.get(f.id, f.value) for f in p.figures})) for p in parts}
