"""Suits with open parts: what the register knows of them, what could stand in the gaps, and what the published working day says to it (D-93).

A suit has one hard fact that is published for nearly every one: how long it keeps its wearer alive. Every supply must last that long.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.gaps import puzzle
from cortexa.gaps.facts import STATES, Fact
from cortexa.gaps.options import MOST, Option
from cortexa.gaps.ranges import Answer, Prior, Range, neat
from cortexa.gaps.stages import NAMES, UNITS, Slot, told
from cortexa.industry.register import register
from cortexa.proving import physics as ph
from cortexa.proving.suit import LIOH_HEAT, MEMBRANE_WATER, PUMP
from cortexa.proving.suit_form import SUIT

KEYS = ("mass_kg", "pressure_pa", "oxygen_kg", "leak_kg_h", "co2_capacity_kg", "cooling_water_kg", "cooling_w", "battery_wh", "power_w")
NAMES |= {"mass_kg": "Mass", "pressure_pa": "Pressure inside", "oxygen_kg": "Oxygen", "leak_kg_h": "Leak", "co2_capacity_kg": "Carbon dioxide it can take up", "cooling_water_kg": "Cooling water", "cooling_w": "Greatest cooling", "battery_wh": "Battery",
          "power_w": "Power of its electronics"}
UNITS |= {"mass_kg": "kg", "pressure_pa": "Pa", "oxygen_kg": "kg", "leak_kg_h": "kg/h", "co2_capacity_kg": "kg", "cooling_water_kg": "kg", "cooling_w": "W", "battery_wh": "Wh", "power_w": "W"}
GROUPS = (("body", "Garment and pack", ("mass_kg", "pressure_pa")), ("breath", "Breath", ("oxygen_kg", "leak_kg_h", "co2_capacity_kg")), ("heat", "Cooling", ("cooling_water_kg", "cooling_w")), ("power", "Power", ("battery_wh", "power_w")))
WORLDS = {"orbit": "outside a station in Earth orbit", "moon": "on the Moon", "mars": "on Mars"}

# supply against need over the published hours: what is usual, and the widest that is believed. Real suits: 0.93 to 1.72 (`trial`)
LASTS, WIDE = (0.92, 2.2), (0.82, 3.5)
COOLS = (0.97, 2.0), (0.85, 3.0)  # greatest cooling against the greatest load of an hour of hard work; real suits: 0.98 to 1.18
HARD = 530.0  # W of an hour of hard work, NASA's figure for Mars; the station suit is built for 586 W for a quarter of an hour
EVER: dict[str, tuple[float, float, str]] = {  # for each hour of the published day, or by itself
    "mass_kg": (70.0, 190.0, "Real suits weigh 96 to 177 kg with their packs; NASA's studies for Mars go down to 104 kg."),
    "pressure_pa": (23500.0, 57000.0, "Real suits hold 25.9 to 40 kPa; the xEMU could go up to 56.5 kPa. Less than about 23 kPa of oxygen is not enough to work."),
    "oxygen_kg": (0.06, 0.24, "Real suits carry 80 to 120 g for each hour outside."),
    "leak_kg_h": (0.0015, 0.03, "Real suits leak 4 to 14 g an hour."),
    "co2_capacity_kg": (0.06, 0.24, "The body gives off about 100 g of carbon dioxide an hour."),
    "cooling_water_kg": (0.3, 1.3, "Real suits carry 650 to 810 g of water for each hour outside."),
    "cooling_w": (420.0, 1100.0, "Real suits can carry off 586 to 810 W."),
    "battery_wh": (35.0, 170.0, "Real suits carry 62 to 95 Wh for each hour outside."),
    "power_w": (32.0, 130.0, "The electronics of real suits draw 48 to 64 W."),
}
HOURLY = ("oxygen_kg", "co2_capacity_kg", "cooling_water_kg", "battery_wh")
SUPPLY = {"oxygen_kg": ("oxygen", "Oxygen"), "co2_capacity_kg": ("co2", "Cleaning of the breath"), "cooling_water_kg": ("water", "Cooling water"), "battery_wh": ("battery", "Battery")}
KIND = "what suits were ever like"


@dataclass(frozen=True, slots=True)
class Suit:
    entry: dict[str, Any]
    day: dict[str, Any]
    slots: tuple[Slot, ...]

    @property
    def id(self) -> str:
        return str(self.entry["id"])

    @property
    def open(self) -> tuple[Slot, ...]:
        return tuple(s for s in self.slots if s.state == "open")

    def slot(self, id: str) -> Slot | None:
        return next((s for s in self.slots if s.id == id), None)

    def value(self, key: str) -> float | None:
        x = (self.entry["figures"].get(key) or {}).get("value")
        return float(x) if x is not None else None

    def basis(self, key: str) -> str:
        return str((self.entry["figures"].get(key) or {}).get("basis") or "not_published")

    @property
    def hours(self) -> float:
        return self.value("eva_hours") or 8.0

    def said_place(self) -> str:
        return f"Worn {WORLDS[self.day['world']]}"

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(k for k in KEYS if k != "co2_capacity_kg" or self.day["co2"] != "swing")


def read(id: str) -> Suit:
    e = register().get(id)
    day = e.get("day") or {}
    slots = []
    for k in (k for k in KEYS if k != "co2_capacity_kg" or day.get("co2") != "swing"):
        f = e["figures"].get(k) or {}
        if f.get("value") is None:
            slots.append(Slot(f"0.{k}", 0, k, "open"))
        elif f.get("basis") == "estimate":
            slots.append(Slot(f"0.{k}", 0, k, "estimate"))
    return Suit(e, day, tuple(slots))


@lru_cache(maxsize=1)
def every() -> tuple[Suit, ...]:
    return tuple(read(id) for id, e in register().entries.items() if e["kind"] == "suit" and e.get("day"))


def without_day() -> list[dict[str, str]]:
    return [{"id": id, "name": e["name"]} for id, e in register().entries.items() if e["kind"] == "suit" and not e.get("day")]


def fields() -> tuple[Any, ...]:
    """The fields of the proving ground that stand for a figure of the register."""
    return tuple(f for f in SUIT.fields if f.register)


# -- the sums --------------------------------------------------------------------------------------------------------------------------------

def needs(s: Suit, x: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """What the published day asks for, by the same laws as the proving ground, taken as an average over the day."""
    w, h, swing = float(s.day["work_w"]), s.hours, s.day["co2"] == "swing"
    breath, waste = float(ph.oxygen_rate(w)) * 3600, float(ph.co2_rate(w)) * 3600
    power = x["power_w"] + (PUMP if s.day["cooler"] == "pumped" else 0.0)
    heat = w + power + (0.0 if swing or s.day["co2"] == "metox" else waste / 3600 * LIOH_HEAT)
    return {"oxygen_kg": h * (breath + x["leak_kg_h"]), "co2_capacity_kg": np.full_like(power, h * waste), "cooling_water_kg": h * 3600 * heat / ph.evaporation(273.15), "battery_wh": h * power, "cooling_w": HARD + power}


def _force(s: Suit) -> float:
    """What is left of a membrane's cooling in the thin air of Mars, without a pump."""
    if s.day["cooler"] != "membrane" or s.day["world"] != "mars":
        return 1.0
    return max(0.0, 1 - 700.0 / float(ph.vapour_pressure(MEMBRANE_WATER)))


def grades(s: Suit, x: dict[str, np.ndarray]) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """For each supply: its share of the need, and what that says (0 agrees, 1 doubtful, 2 contradicts)."""
    need = needs(s, x)
    out = {}
    for k in s.keys:
        if k in SUPPLY:
            share = x[k] / need[k]
            out[k] = share, _grade(share, LASTS, WIDE)
    share = x["cooling_w"] * _force(s) / need["cooling_w"]
    out["cooling_w"] = share, _grade(share, *COOLS)
    return out


def _grade(v: np.ndarray, usual: tuple[float, float], wide: tuple[float, float]) -> np.ndarray:
    return np.where((v >= usual[0]) & (v <= usual[1]), 0, np.where((v >= wide[0]) & (v <= wide[1]), 1, 2))


def ends(s: Suit, key: str) -> tuple[float, float]:
    low, high, _ = EVER[key]
    return (low * s.hours, high * s.hours) if key in HOURLY else (low, high)


def columns(s: Suit, values: dict[str, float], loose: list[Slot], many: int) -> dict[str, np.ndarray]:
    u = puzzle.spread(len(loose), many)
    out = {}
    for k in s.keys:
        v = values.get(f"0.{k}", s.value(k))
        out[k] = np.full(many, np.nan if v is None else v)
    for i, slot in enumerate(loose):
        low, high = ends(s, slot.key)
        out[slot.key] = low * (high / low) ** u[:, i]
    return out


def explore(s: Suit, values: dict[str, float], *, free: tuple[str, ...] | None = None, many: int = puzzle.MANY, without: tuple[str, ...] = ()) -> Answer:
    loose = [x for x in s.slots if (x.id in free if free is not None else x.id not in values and x.state == "open")]
    if not loose:
        return Answer([], 0, 0)
    x = columns(s, values, loose, many)
    g = grades(s, x)
    tests = {f"the published {s.hours:g} hours: {SUPPLY.get(k, ('', 'greatest cooling'))[1].lower()}": v < 2 for k, (_, v) in g.items()}
    sure = np.logical_and.reduce([v < 1 for _, v in g.values()])
    plain = np.logical_and.reduce([np.abs(np.log(share / 1.25)) < 0.25 for k, (share, _) in g.items() if k in SUPPLY])
    return puzzle.answer(loose, {f"0.{k}": v for k, v in x.items()}, puzzle.Judged(tests, sure, plain), {q.id: prior(s, q) for q in loose}, without)


def prior(s: Suit, slot: Slot) -> Prior:
    low, high = ends(s, slot.key)
    return Prior(slot, low, high, EVER[slot.key][2])


def judge(s: Suit, values: dict[str, float], *, hours: dict[str, float] | None = None) -> list[Fact]:
    """`hours`: how long each supply lasted in the full test, in place of the average day."""
    x = {k: np.array([values.get(f"0.{k}", s.value(k) or np.nan)]) for k in s.keys}
    if not all(np.isfinite(v).all() for v in x.values()):
        return []
    out = []
    for k, (share, grade) in grades(s, x).items():
        n, g = float(share[0]), int(grade[0])
        if k == "cooling_w":
            out.append(Fact("cooling", "Greatest cooling", f"{HARD:.0f} W of hard work, and the electronics", f"{float(x[k][0]) * _force(s):.0f} W", STATES[g],
                            "Enough for an hour of hard work, as in real suits." if g == 0 else "A little less than an hour of hard work asks for." if n < 1 and g == 1 else "The wearer would overheat at hard work." if n < 1 else "Far more than any real suit can carry off.", "0.cooling_w" if "0.cooling_w" in values else "", short="its greatest cooling", label="Needed"))
            continue
        id, name = SUPPLY[k]
        lasts = (hours or {}).get(id) or n * s.hours
        if hours and id in hours:
            n = lasts / s.hours
            g = int(_grade(np.array([n]), LASTS, WIDE)[0]) if n < 1 or id != "water" else g  # at a cold place water is left over: that says nothing against it
        out.append(Fact(id, name, f"{s.hours:g} hours", f"{'at least ' if hours and lasts >= 24 else ''}{lasts:.1f} hours", STATES[g],
                        "In real suits supplies last between a twelfth less and seven tenths more than the published time." if g == 0 else
                        f"Runs out {abs(1 - n) * 100:.0f} % early. In real suits that is about as much as the calculation can be wrong." if n < 1 and g == 1 else
                        f"Runs out {abs(1 - n) * 100:.0f} % early: the wearer would not live through the published day." if n < 1 else
                        "Much more than the day needs. Every kilogram has to be carried; real suits hold less in reserve.", f"0.{k}" if f"0.{k}" in values else "", short=f"its {name.lower()}", label="Needed"))
    for k in ("mass_kg", "pressure_pa", "leak_kg_h", "power_w"):
        if f"0.{k}" in values:
            low, high, why = EVER[k]
            v = values[f"0.{k}"]
            g = 0 if low * 1.15 <= v <= high * 0.95 else 1 if low <= v <= high else 2
            out.append(Fact(f"0.{k}.built", NAMES[k], f"{told(low, k)} to {told(high, k)}", told(v, k), STATES[g], why if g == 0 else "At the edge of what was ever built. " + why if g == 1 else "No suit was ever like that. " + why, f"0.{k}", f"the {NAMES[k][0].lower()}{NAMES[k][1:]}", "Usual"))
    return out


# -- what could go in ----------------------------------------------------------------------------------------------------------------------

def offer(s: Suit, slot: Slot, values: dict[str, float]) -> tuple[Range, list[Option]]:
    others = {k: v for k, v in values.items() if k != slot.id}
    loose = tuple(x.id for x in s.open if x.id not in others and x.id != slot.id)
    a = explore(s, others, free=(slot.id, *loose))
    rng = next(r for r in a.ranges if r.slot.id == slot.id)
    middle = {r.slot.key: float(r.middle) for r in a.ranges if r.middle}
    k, out = slot.key, list[Option]()
    if rng.middle:
        out.append(Option("middle", "calculated", "The middle of what is left", f"Half of the {a.left:,} variants that no published fact excludes lie below it, half above.", {slot.id: neat(rng.middle)}))
    x = {q: np.array([others.get(f"0.{q}") or (s.value(q) if q != k else None) or middle.get(q) or np.mean(ends(s, q))]) for q in s.keys}
    need = needs(s, x)
    if k in SUPPLY or k == "cooling_w":
        exact = float(need[k][0]) / (_force(s) if k == "cooling_w" else 1.0)
        out.append(Option("need", "calculated", "What the published day asks for, with a quarter to spare", f"{s.hours:g} hours at {s.day['work_w']:g} W on average" + (f" need {told(neat(exact), k)}." if k in SUPPLY else f"; an hour of hard work asks for {told(neat(exact), k)}.") + " A quarter to spare is about what real suits have.", {slot.id: neat(exact * (1.25 if k in SUPPLY else 1.1))}))
    if k == "power_w" and (others.get("0.battery_wh") or s.value("battery_wh")):
        have = float(others.get("0.battery_wh") or s.value("battery_wh") or 0)
        out.append(Option("battery", "calculated", "What its battery feeds for the published day", f"{told(have, 'battery_wh')} over {s.hours:g} hours, with a quarter to spare.", {slot.id: neat(have / s.hours / 1.25)}))
    for o in every():
        v = o.value(k)
        if o.id == s.id or v is None:
            continue
        same = k not in HOURLY or abs(o.hours - s.hours) < 0.01
        out.append(Option(f"like:{o.id}", "built", f"As in {o.entry['name']}" + ("" if same else ", for as many hours"), f"It has {told(v, k)}" + ("." if same else f" for {o.hours:g} hours; the same for each hour is taken here."), {slot.id: neat(v if same else v / o.hours * s.hours)}))
    for id, name, kg, text in MATERIALS.get(k, ()):
        out.append(Option(id, "material", name, text, {slot.id: neat(kg * (s.hours if k in HOURLY else 1.0))}))
    for o in out:
        v = o.values[slot.id]
        o.text = told(v, k)
        o.fits = "unknown" if rng.low is None or rng.high is None else "yes" if rng.low * 0.98 <= v <= rng.high * 1.02 else "no"
    return rng, out[:MOST]


MATERIALS: dict[str, tuple[tuple[str, str, float, str], ...]] = {
    "pressure_pa": (("low", "As low as Apollo", 25855.0, "Pure oxygen at 3.75 psi. Easy joints; hours of breathing oxygen before going out from a normal cabin."), ("high", "High enough to go out at once", 56500.0, "8.2 psi, the highest setting of the xEMU. Hardly any waiting before, and stiff joints.")),
}


# -- how far to trust it ---------------------------------------------------------------------------------------------------------------------

FALSE = ((0.5, "half as large"), (0.7, "a third too small"), (1.4, "40 % too large"), (2.0, "twice as large"))


@lru_cache(maxsize=1)
def trial() -> dict[str, Any]:
    """Published figures of real suits put in, and false ones: how often the published day notices them. A few suits only: that is all there is."""
    rows = []
    for k in KEYS:
        if k in ("mass_kg", "pressure_pa", "leak_kg_h", "power_w"):
            continue
        own = []
        for s in every():
            v = s.value(k)
            if v is None or s.basis(k) not in ("published", "measured") or k not in s.keys:
                continue
            x = {q: np.full(5, s.value(q) if s.value(q) is not None else float(np.sqrt(np.prod(ends(s, q))))) for q in s.keys}
            x[k] = v * np.array([1.0, *(f for f, _ in FALSE)])
            own.append(np.asarray(grades(s, x)[k][1]) == 2)
        if own:
            rows.append({"key": k, "name": NAMES[k], "count": len(own), "accepted": sum(not w[0] for w in own), "inside": sum(not w[0] for w in own), "noticed": [{"name": n, "count": int(sum(w[i + 1] for w in own))} for i, (_, n) in enumerate(FALSE)]})
    count = sum(r["count"] for r in rows)
    return {"rows": rows, "count": count, "things": len([s for s in every() if any(s.basis(k) in ("published", "measured") and s.value(k) for k in SUPPLY)]), "accepted": sum(r["accepted"] for r in rows), "inside": count, "left_out": []}
