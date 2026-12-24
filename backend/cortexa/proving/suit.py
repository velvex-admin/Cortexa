"""A working day in a suit, minute by minute: does the wearer breathe, keep warm and cool, have power, and is the wall strong enough?

Every law used here is first shown to reproduce a published case (`reference.py`). What is not modelled is listed in LIMITS.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from cortexa.proving import physics as ph
from cortexa.proving.kinds import SUIT
from cortexa.proving.shell import Skin, pass_through
from cortexa.proving.surroundings import Course

MINUTE = 60.0
INSIDE = 294.3  # K, inner wall (ICES-2026-158)
FACTOR, PROOF = 4.0, 1.2  # soft structures that carry life (NASA-STD-5001B)
STORED = (-1900.0, 3000.0)  # J per kilogram of the wearer (NASA-STD-3001 volume 2)
FLUSH = 5.6 * ph.LB / 3600  # kg/s of oxygen when the suit is flushed openly in an emergency (ICES-2026-158)
LIOH_HEAT = 2.03e6  # J for each kilogram of carbon dioxide taken up
PUMP = 75.0  # W, vacuum pump of an evaporator on Mars (ICES-2026-158)
MEMBRANE_WATER = 286.0  # K, mean temperature of the water in the membranes
RADIATOR = 288.0  # K, radiator surface with cooling water inside
PACE = 0.6  # m/s, slow walking with stops, which adds to the wind
HARD = 530.0  # W

INSULATIONS = {  # W/(m K)
    "foil": {"vacuum": 0.0016, "mars": 0.0140, "air": 0.026},
    "fibre": {"vacuum": 0.0050, "mars": 0.0180, "air": 0.035},
    "aerogel": {"vacuum": 0.0080, "mars": 0.0080, "air": 0.017},
}

LIMITS = [
    "Not modelled: stiffness of joints and gloves, comfort, tearing and wear, sweat and damp inside, mixing of the breath in the helmet, decompression sickness, and heat through single thin spots such as knees and boots.",
    "The suit is treated as one upright cylinder with a lid. Parts that touch cold ground or lie in the wearer's own shadow are colder than calculated.",
    "On the Moon the calculated heat that enters is about 50 W less than the figure NASA used for Apollo 15 and 16. The cause is not known. In strong sun, count on more cooling than calculated.",
    "Insulation is interpolated between three points. For foil on Mars the point is an estimate from the heat that thin carbon dioxide carries; for fibre in a vacuum and in air it is an estimate too.",
    "This is a calculation. It shows which ideas fail. It cannot show that a real suit works.",
]
ASSUMPTIONS = [
    "The inside stays at 21 °C. All power used in the suit turns into heat inside it.",
    "Heat of the body is carried to the cooler without loss, as a water-cooled undergarment does.",
    "The cooling water is evaporated completely.",
]


def amount(x: float) -> str:
    return f"{x:,.0f}" if x >= 100 else f"{x:.2f}"


@dataclass(frozen=True, slots=True)
class Check:
    id: str
    name: str
    passes: bool | None  # None: cannot be answered
    text: str
    margin: float | None = None  # 0.1 means a tenth more than needed
    hours: float | None = None
    rule: str = ""  # entry of the rule book


@dataclass(frozen=True, slots=True)
class Day:
    checks: list[Check]
    outcome: str
    summary: str
    hours: float  # until the first thing runs out
    first: str
    series: dict[str, Any] = field(default_factory=dict)
    figures: dict[str, Any] = field(default_factory=dict)

    @property
    def holds(self) -> bool:
        return self.outcome == "within_limits"

    def as_dict(self) -> dict[str, Any]:
        return {"checks": [{k: getattr(c, k) for k in ("id", "name", "passes", "text", "margin", "hours", "rule")} for c in self.checks],
                "outcome": self.outcome, "summary": self.summary, "hours": self.hours, "first": self.first, "series": self.series, "figures": self.figures}


def insulation(v: dict[str, Any]) -> dict[str, float]:
    if v["insulation"] != "own":
        return INSULATIONS[v["insulation"]]
    a, b = v["k_vacuum"] / 1000, v["k_mars"] / 1000
    return {"vacuum": a, "mars": b, "air": max(a, b, 0.026)}  # nothing full of air at rest insulates better than the air itself, except what is finer than aerogel


def skin(v: dict[str, Any], dusty: bool = False) -> Skin:
    return Skin(v["area"], insulation(v), v["thickness"] / 1000, max(v["absorbs"], v["absorbs_dusty"]) if dusty else v["absorbs"], v["emits"], v.get("joints", 0.0))


def workload(v: dict[str, Any], t: np.ndarray) -> np.ndarray:
    """W of heat that the body produces, at times in seconds from the beginning."""
    if v["work"] == "own":
        return np.full_like(t, v["work_w"])
    if v["work"] == "apollo":
        return np.full_like(t, 272.0)
    return np.where((t / 3600) % 1 >= 0.75, HARD, 293.0)  # 352 W on average


def words(hours: float) -> str:
    if hours >= 48:
        return "more than two days"
    h, m = int(hours), int(round(hours % 1 * 60))
    h, m = (h + 1, 0) if m == 60 else (h, m)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def day(v: dict[str, Any], course: Course, *, dusty: bool = False, harder: float = 1.0, leave: tuple[str, ...] = ()) -> Day:
    """Runs until everything that can run out has run out, at most twice the planned time and at least a day.

    `harder`: multiplies the work of the wearer, for tests with a margin. `leave`: checks that this test does not make."""
    lacking = SUIT.missing(v)
    if lacking:
        return Day([], "insufficient_data", "Not enough is known: " + "; ".join(f.name.lower() for f in lacking) + ".", 0.0, "")
    goal = v["hours"]
    end = max(24.0, 2 * goal)
    t = np.arange(0, end * 3600 + 1, MINUTE)
    c = course.at(np.minimum(t, course.t[-1]))
    plan = t <= goal * 3600
    work = workload(v, t) * harder
    through = pass_through(skin(v, dusty), c, PACE, INSIDE)
    outside = float(c.pressure.max())
    checks: list[Check] = []

    def ends(used: np.ndarray, have: float) -> float:
        i = np.nonzero(used > have)[0]
        return float(t[i[0]] / 3600) if len(i) else np.inf

    def lasts(id: str, name: str, used: np.ndarray, have: float, unit: str, rule: str = "", extra: str = "") -> float:
        need, h = float(used[plan][-1]), ends(used, have)
        text = f"Lasts {words(h) if np.isfinite(h) else f'more than {end:.0f} h'}. {amount(need)} of {amount(have)} {unit} are used in {goal:g} h." + (f" {extra}" if extra else "")
        checks.append(Check(id, name, h >= goal, text, have / need - 1 if need > 0 else None, min(h, end), rule))
        return h

    # -- breath -------------------------------------------------------------------------------------------------------
    breath, waste = ph.oxygen_rate(work), ph.co2_rate(work)
    made, maker_power, waste_left = np.zeros_like(t), 0.0, waste
    if v["maker"] != "none":
        rate, maker_power = v["maker_rate"] / 3.6e6, v["maker_power"]
        least = rate * ph.SPLITTING["carbon" if v["maker"] == "lithium" else "carbon monoxide"]
        share = 1.0 if v["maker"] == "lithium" else 0.5
        made = np.full_like(t, rate) if c.gas == "co2" else np.minimum(rate, waste * 32 / 44 * share)
        if maker_power < least:
            checks.append(Check("maker", "Oxygen maker", False, f"Impossible. Splitting enough gas for {v['maker_rate']:g} g/h takes at least {least:.0f} W; {maker_power:g} W are given.",
                                maker_power / least - 1))
        else:
            checks.append(Check("maker", "Oxygen maker", True, f"{v['maker_rate']:g} g/h needs at least {least:.0f} W by the laws of nature; {maker_power:g} W are given"
                                + (", an efficiency of " + f"{least / maker_power * 100:.0f} %." if maker_power else "."), maker_power / least - 1))
        if c.gas != "co2":
            waste_left = np.maximum(waste - made * 44 / 32 / share, 0)
    used = np.cumsum((breath + v["leak"] / 3.6e6 - made) * MINUTE)
    used = np.maximum.accumulate(np.maximum(used, 0))
    lasts("oxygen", "Oxygen", used, v["oxygen"], "kg", extra=f"The body takes {breath[plan].mean() * 3.6e6:.0f} g an hour.")
    flush = v["reserve"] / FLUSH / 60
    checks.append(Check("reserve", "Emergency oxygen", flush >= v["return_min"], f"Lasts {flush:.0f} min with the suit flushed openly at 2.5 kg an hour; {v['return_min']:g} min are needed.",
                        flush / v["return_min"] - 1, None, "suit-rescue"))

    taken = np.cumsum(waste_left * MINUTE)
    co2_power = v.get("co2_power", 0.0)
    if v["scrubber"] == "swing":
        fine = outside < 10 or co2_power > 0
        checks.append(Check("co2", "Carbon dioxide", fine, "Vacuum clears the beds without end." if outside < 10 else
                            f"The beds are cleared by a pump of {co2_power:g} W. Whether that is enough is not calculated." if fine else
                            f"Does not work here. The beds need a vacuum to be cleared, and the pressure outside is {outside:.0f} Pa. They need a pump or a stream of gas.", None, None, "suit-co2"))
    else:
        lasts("co2", "Carbon dioxide", taken, v["co2_capacity"], "kg", "suit-co2")

    # -- heat ---------------------------------------------------------------------------------------------------------
    pump = PUMP if v["cooler"] == "pumped" else 0.0
    steady_power = v["electronics"] + co2_power + maker_power + pump
    reaction = waste_left * LIOH_HEAT if v["scrubber"] in ("lioh", "metox") else np.zeros_like(t)
    load = work + steady_power + reaction + through.heat

    plate = v.get("radiator", 0.0)
    if plate > 0:
        u = np.interp(t, t, c.wind)
        air = ph.cooling_by_air(c.gas, c.pressure, c.air, np.full_like(t, RADIATOR), u, 0.45, c.gravity) if c.gas else np.zeros_like(t)
        height = np.radians(np.clip(c.sun, 0, 90))
        absorbs = max(v["absorbs"], v["absorbs_dusty"]) if dusty else v["absorbs"]
        sun = absorbs * (c.beam * np.cos(height) / np.pi + 0.5 * c.spread + 0.5 * c.albedo * (c.beam * np.sin(height) + c.spread))
        around = v["emits"] * (0.5 * 0.95 * ph.SIGMA * c.ground**4 + 0.5 * c.sky)
        radiates = np.maximum(plate * (v["emits"] * ph.SIGMA * RADIATOR**4 - around - sun + air * (RADIATOR - c.air)), 0)
    else:
        radiates = np.zeros_like(t)

    works, reason = True, ""
    if v["cooler"] == "radiator":
        water_power, water = np.zeros_like(t), 0.0
        works, reason = plate > 0, "No radiator is given."
    else:
        water_power, water = np.full_like(t, v["cooling_w"]), v["water"]
        if v["cooler"] == "sublimator" and outside >= 10:
            water_power, works, reason = np.zeros_like(t), False, f"A sublimator needs a vacuum. The pressure here is {outside:.0f} Pa, and NASA calls it unworkable on Mars."
        elif v["cooler"] == "membrane":
            drive = float(ph.vapour_pressure(MEMBRANE_WATER))
            water_power = water_power * np.clip((drive - c.pressure) / drive, 0, 1)
            if water_power.max() <= 0:
                works, reason = False, f"Water does not evaporate through the membrane at {outside:.0f} Pa."
    by_plate = np.clip(np.minimum(radiates, load), 0, None)
    by_water = np.clip(np.minimum(water_power, load - by_plate), 0, None)
    warmed = np.clip(np.minimum(v.get("heater", 0.0), -load), 0, None)
    left = load - by_plate - by_water + warmed
    # the body stores what is left over; when the balance turns, the store empties again as far as cooling or heat allow
    spare = np.where(left > 0, 0.0, water_power - by_water + radiates - by_plate)
    stored, now = np.empty_like(t), 0.0
    for i in range(len(t)):
        now += left[i] * MINUTE
        if now > 0 and left[i] <= 0:
            now = max(0.0, now - spare[i] * MINUTE)
        elif now < 0 and left[i] >= 0:
            now = min(0.0, now + load[i] * MINUTE)
        stored[i] = now
    share = stored / v["wearer"]
    over = np.nonzero((share > STORED[1]) | (share < STORED[0]))[0]
    h = float(t[over[0]] / 3600) if len(over) else np.inf
    top, low = float(share[plan].max()), float(share[plan].min())
    if not works:
        text = reason + (f" The wearer overheats after {words(h)}." if np.isfinite(h) and load.mean() > 0 else "")
    elif np.isfinite(h):
        text = (f"The wearer overheats after {words(h)}: up to {float(load[plan].max()):.0f} W arise and {float((water_power + radiates)[plan].min()):.0f} W can be carried off."
                if share[over[0]] > 0 else f"The wearer grows too cold after {words(h)}: {-float(load[plan].min()):.0f} W more are lost than made.")
    else:
        text = f"Balanced. {float(load[plan].mean()):.0f} W on average have to leave; up to {float(load[plan].max()):.0f} W."
    used_share = max(top / STORED[1], low / STORED[0], 0.0)
    checks.append(Check("heat", "Heat of the body", h >= goal, text, None if used_share < 0.02 else 1 / used_share - 1, min(h, end), "suit-heat"))
    if works and v["cooler"] != "radiator":
        lasts("water", "Cooling water", np.cumsum(by_water * MINUTE) / ph.evaporation(273.15), water, "kg")

    # -- power ----------------------------------------------------------------------------------------------------------
    lasts("power", "Battery", np.cumsum((steady_power + warmed) * MINUTE) / 3600, v["battery"], "Wh")

    # -- strength and load ----------------------------------------------------------------------------------------------
    p = v["pressure"] * 1000
    trunk, limb = ph.fabric_tension(p, v["trunk"] / 100) / 100, ph.fabric_tension(p, v["limb"] / 100) / 100  # N/cm
    have = min((v.get("strength_trunk") or v["strength"]) / trunk, v["strength"] / limb)
    checks.append(Check("strength", "Strength of the wall", have >= FACTOR, f"Holds {have:.1f} times the pressure; {FACTOR:g} times are required. The wall pulls with {trunk:.0f} N/cm around the trunk and {limb:.0f} N/cm around a limb.",
                        have / FACTOR - 1, None, "fos-softgoods"))
    mass = v["garment_kg"] + v["pack_kg"]
    most = ph.greatest_suit_mass(v["wearer"], v["uptake"], course.gravity, carried=v["tools_kg"])
    checks.append(Check("load", "Mass that can be worn", mass <= most, f"{mass:.0f} kg; a person of {v['wearer']:.0f} kg can carry {max(most, 0):.0f} kg here"
                        + ("." if course.gravity > 3 else ". NASA's formula was made for Mars; here it is used outside its range."), most / mass - 1, None))

    checks = [k for k in checks if k.id not in leave]
    ending = {k.id: k.hours for k in checks if k.hours is not None}
    first = min(ending, key=lambda k: ending[k])
    bad, unknown = [k for k in checks if k.passes is False], [k for k in checks if k.passes is None]
    name = {k.id: k.name for k in checks}
    lasting = min(ending.values())
    if bad:
        outcome, summary = "exceeds_limit", f"Does not hold: {', '.join(k.name.lower() for k in bad)}."
    elif unknown:
        outcome, summary = "insufficient_data", f"Cannot be answered: {', '.join(k.name.lower() for k in unknown)}."
    else:
        outcome, summary = "within_limits", f"Holds for {goal:g} h. {name[first]} is used up first, after {words(lasting)}." if lasting < end else f"Holds for {goal:g} h."
    cut = np.arange(0, int(goal * 60) + 1, max(1, int(goal * 60 / 160)))

    def line(y: np.ndarray, digits: int = 1) -> list[float]:
        return [round(float(x), digits) for x in y[cut]]

    series = {
        "hours": [round(float(x) / 3600, 3) for x in t[cut]],
        "heat": {"unit": "W", "courses": [{"name": "Body", "y": line(work)}, {"name": "Through the wall", "y": line(through.heat)}, {"name": "Carried off", "y": line(by_plate + by_water)}]},
        "outside": {"unit": "°C", "courses": [{"name": "Sunlit side", "y": line(through.lit - 273.15)}, {"name": "Shaded side", "y": line(through.shade - 273.15)},
                                                *([{"name": "Air", "y": line(c.air - 273.15)}] if c.gas else []), {"name": "Ground", "y": line(c.ground - 273.15)}]},
    }
    figures = {"wall": round(float(through.heat[plan].mean()), 1), "oxygen": round(float(used[plan][-1]), 3), "co2": round(float(taken[plan][-1]), 3),
               "water": round(float(np.sum(by_water[plan]) * MINUTE / ph.evaporation(273.15)), 3), "power": round(float(np.sum((steady_power + warmed)[plan]) * MINUTE / 3600), 1),
               "mass": mass, "most_mass": round(most, 1), "factor": round(have, 2), "dose": round(course.dose * goal / 24, 3), "work": round(float(work[plan].mean()), 0)}
    return Day(checks, outcome, summary, float(min(lasting, end)), first, series, figures)
