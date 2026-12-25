"""What the register knows of the stages of a rocket, what follows from it, and what stays open."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from cortexa.flight.vehicle import NEEDED, known
from cortexa.industry.register import FIGURES, Register, register, words

NAMES = {"propellant_kg": "Propellant", "dry_mass_kg": "Empty mass", "thrust_vac_n": "Thrust in vacuum", "isp_vac_s": "Specific impulse in vacuum", "burn_s": "Burn time", "diameter_m": "Diameter", "thrust_n": "Thrust in vacuum", "isp_s": "Specific impulse"}
UNITS = {"propellant_kg": "kg", "dry_mass_kg": "kg", "thrust_vac_n": "N", "isp_vac_s": "s", "burn_s": "s", "diameter_m": "m", "thrust_n": "N", "isp_s": "s"}
SPACE = {"other": "kerosene", "lox/rp1": "kerosene", "lox/ch4": "methane", "lox/lh2": "hydrogen", "nto/udmh": "storable", "nto/mmh": "storable"}  # the fuel whose tanks come nearest


@dataclass(frozen=True, slots=True)
class Stage:
    name: str
    role: str
    count: int
    engines: int
    engine: str
    propellants: str
    figures: dict[str, dict[str, Any]]  # as published, with what follows from the engine

    @property
    def solid(self) -> bool:
        return self.propellants == "solid"

    def value(self, key: str) -> float | None:
        x = (self.figures.get(key) or {}).get("value")
        return float(x) if x is not None else None

    def basis(self, key: str) -> str:
        return str((self.figures.get(key) or {}).get("basis") or "not_published")


@dataclass(frozen=True, slots=True)
class Slot:
    """A figure that the calculation of a flight needs and that is not published, or only estimated from outside."""

    id: str
    stage: int  # -1: the whole rocket
    key: str
    state: str  # open, estimate

    @property
    def name(self) -> str:
        return NAMES[self.key]

    @property
    def unit(self) -> str:
        return UNITS[self.key]


@dataclass(frozen=True, slots=True)
class Rocket:
    entry: dict[str, Any]
    stages: tuple[Stage, ...]
    slots: tuple[Slot, ...]

    @property
    def id(self) -> str:
        return str(self.entry["id"])

    def whole(self, key: str) -> float | None:
        x = (self.entry["figures"].get(key) or {}).get("value")
        return float(x) if x is not None else None

    @property
    def open(self) -> tuple[Slot, ...]:
        return tuple(s for s in self.slots if s.state == "open")

    @property
    def first(self) -> list[int]:
        """The stages that are lit on the ground."""
        side = [i for i, s in enumerate(self.stages) if s.role == "booster"]
        return side + [i for i, s in enumerate(self.stages) if s.role == "core"]

    def slot(self, id: str) -> Slot | None:
        return next((s for s in self.slots if s.id == id), None)


def read(id: str, r: Register | None = None) -> Rocket:
    r = r or register()
    e = r.get(id)
    stages, slots = [], []
    for i, s in enumerate(e.get("stages") or []):
        figures = known(s, r.get(s["engine"]) if s.get("engine") else {})
        x = Stage(s["name"], s["role"], int(s.get("count") or 1), int(s.get("engines") or 1), s.get("engine") or "", s["propellants"], figures)
        stages.append(x)
        for key in NEEDED:
            if x.value(key) is None:
                if x.solid and key == "thrust_vac_n" and x.value("burn_s") is not None:
                    continue  # a solid motor is described by its burn time
                slots.append(Slot(f"{i}.{key}", i, key, "open"))
            elif x.basis(key) == "estimate":
                slots.append(Slot(f"{i}.{key}", i, key, "estimate"))
    d = e["figures"].get("diameter_m") or {}
    if stages and d.get("value") is None:
        slots.append(Slot("rocket.diameter_m", -1, "diameter_m", "open"))
    return Rocket(e, tuple(stages), tuple(slots))


def every(r: Register | None = None) -> list[Rocket]:
    r = r or register()
    return [read(id, r) for id, e in r.entries.items() if e["kind"] == "rocket" and e.get("stages") and e.get("status") != "cancelled"]


def filled(rocket: Rocket, values: dict[str, float]) -> dict[str, Any]:
    """The entry with the owner's figures in the open places. The register itself is never changed."""
    e = {**rocket.entry, "figures": dict(rocket.entry["figures"])}
    stages = [{**s, "figures": dict(s["figures"])} for s in rocket.entry["stages"]]
    for id, v in values.items():
        slot = rocket.slot(id)
        if slot is None:
            continue
        figure = {"value": float(v), "basis": "entered", "note": "Entered by the owner. It is not known from the real rocket."}
        if slot.stage < 0:
            e["figures"][slot.key] = figure
        else:
            stages[slot.stage]["figures"][slot.key] = figure
    e["stages"] = stages
    return e


def told(value: float, key: str) -> str:
    return words(value, UNITS.get(key) or FIGURES.get(key, ("", ""))[1])
