"""What the register knows of the parts of a lander or a ship, of the way it has to fly, and what stays open (D-93)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.gaps.stages import Slot
from cortexa.gaps.way import Stack
from cortexa.industry.craft import parts as as_flown
from cortexa.industry.register import Register, register

KEYS = ("propellant_kg", "dry_mass_kg", "thrust_n", "isp_s")
START = {"earth": "low Earth orbit", "moon-way": "the path to the Moon", "moon": "a low orbit of the Moon", "mars": "the air of Mars", "station": "low Earth orbit"}


@dataclass(frozen=True, slots=True)
class Part:
    name: str
    look: str
    shell: str
    passive: bool  # it has no engine that pushes on this way
    figures: dict[str, dict[str, Any]]

    def value(self, key: str) -> float | None:
        x = (self.figures.get(key) or {}).get("value")
        return float(x) if isinstance(x, (int, float)) else None

    def basis(self, key: str) -> str:
        return str((self.figures.get(key) or {}).get("basis") or "not_published")


@dataclass(frozen=True, slots=True)
class Craft:
    entry: dict[str, Any]
    parts: tuple[Part, ...]
    slots: tuple[Slot, ...]
    way: dict[str, Any]

    @property
    def id(self) -> str:
        return str(self.entry["id"])

    @property
    def open(self) -> tuple[Slot, ...]:
        return tuple(s for s in self.slots if s.state == "open")

    def slot(self, id: str) -> Slot | None:
        return next((s for s in self.slots if s.id == id), None)

    def whole(self, key: str) -> float | None:
        x = (self.entry["figures"].get(key) or {}).get("value")
        return float(x) if x is not None else None

    @property
    def load(self) -> float:
        return float(self.way.get("load_kg") or 0.0)

    @property
    def mass(self) -> float | None:
        """The published mass of the whole craft at the start of its way."""
        return float(self.way["mass_kg"]) if self.way.get("mass_kg") else self.whole("mass_kg")

    @property
    def delta_v(self) -> float | None:
        return float(self.way["delta_v_ms"]) if self.way.get("delta_v_ms") else self.whole("delta_v_ms")

    @property
    def legs(self) -> list[dict[str, Any]]:
        return list(self.way.get("legs") or [])

    @property
    def counted(self) -> list[int]:
        """The parts that belong to the published mass: of a Mars lander those that enter the air, not the cruise stage."""
        left = set((self.legs[0].get("before") or []) if self.legs else [])
        return [i for i in range(len(self.parts)) if i not in left]

    @property
    def carrier(self) -> tuple[str, float] | None:
        """The rocket that is to throw it, and what the rocket can throw there."""
        id = self.way.get("rocket")
        if not id:
            return None
        e = register().entries.get(id) or {}
        key = {"mars": "payload_mars_kg", "moon-way": "payload_moon_kg", "station": "payload_leo_kg"}.get(self.way["start"])
        kg = ((e.get("figures") or {}).get(key or "") or {}).get("value")
        return (e["name"], float(kg)) if kg else None


def _whole(e: dict[str, Any], load: float) -> dict[str, Any]:
    """An entry without a list of parts is one part. What it carries is not part of its empty mass, where the way says so."""
    f = e["figures"]
    out = {k: f[k] for k in ("propellant_kg", "isp_s", "dry_mass_kg", "throttle_min_pct") if k in f}
    if "main_thrust_n" in f:
        out["thrust_n"] = f["main_thrust_n"]
    if wide := f.get("diameter_m") or f.get("width_m"):
        out["diameter_m"] = wide

    def v(k: str) -> float | None:
        x = (f.get(k) or {}).get("value")
        return float(x) if x is not None else None
    whole = (e.get("way") or {}).get("mass_kg") or v("mass_kg")
    fuel, dry = v("propellant_kg"), v("dry_mass_kg")
    if whole and fuel and dry is None:
        out["dry_mass_kg"] = {"value": whole - fuel - load, "basis": f["propellant_kg"]["basis"], "note": "The whole mass less propellant" + (" and load" if load else "")}
    elif whole and dry and fuel is None and whole - dry - load > 0.02 * whole:
        out["propellant_kg"] = {"value": whole - dry - load, "basis": f["dry_mass_kg"]["basis"], "note": "The whole mass less the empty mass" + (" and the load" if load else "")}
    return {"name": e["name"], "look": "lander" if e["kind"] == "lander" else "service", "figures": out}


def read(id: str, r: Register | None = None) -> Craft:
    r = r or register()
    e = r.get(id)
    way = e.get("way") or {}
    rows = e.get("parts") or [_whole(e, float(way.get("load_kg") or 0.0))]
    parts = tuple(Part(p["name"], p.get("look", "service"), p.get("shell", ""), bool(p.get("passive")), p.get("figures", {})) for p in rows)
    slots = []
    for i, p in enumerate(parts):
        wanted = (("dry_mass_kg",) if p.passive else KEYS) + (("diameter_m",) if p.shell else ())
        for key in wanted:
            if p.value(key) is None:
                slots.append(Slot(f"{i}.{key}", i, key, "open"))
            elif p.basis(key) == "estimate":
                slots.append(Slot(f"{i}.{key}", i, key, "estimate"))
    return Craft(e, parts, tuple(slots), way)


@lru_cache(maxsize=1)
def every() -> tuple[Craft, ...]:
    return tuple(read(id) for id, e in register().entries.items() if e["kind"] in ("lander", "ship") and e.get("way") and e.get("status") != "cancelled")


def without_way() -> list[dict[str, str]]:
    """Landers and ships of which so little is published that nothing could be judged."""
    return [{"id": id, "name": e["name"]} for id, e in register().entries.items() if e["kind"] in ("lander", "ship") and not e.get("way") and e.get("status") != "cancelled"]


def stack(c: Craft, values: dict[str, float]) -> Stack | None:
    """One variant, if nothing is open any more."""
    out = {k: np.zeros((len(c.parts), 1)) for k in KEYS}
    for i, p in enumerate(c.parts):
        for k in KEYS:
            v = values.get(f"{i}.{k}", p.value(k))
            if v is None:
                if k == "dry_mass_kg" or not p.passive:
                    return None
                v = 0.0
            out[k][i] = 0.0 if p.passive and k != "dry_mass_kg" else v
        if p.shell and p.value("diameter_m") is None and f"{i}.diameter_m" not in values:
            return None
    return Stack(out["dry_mass_kg"], out["propellant_kg"], out["thrust_n"], out["isp_s"], c.load)


def flown(c: Craft, values: dict[str, float], number: int, *, load: float | None = None) -> list[dict[str, Any]]:
    """The parts as a flight takes them, with the owner's figures in the open places. What it carries, its published load if nothing else is said, is counted with the lowest part."""
    rows = as_flown(c.entry)
    out = []
    for i, (row, p) in enumerate(zip(rows, c.parts, strict=True)):
        name = {"dry_mass_kg": "dry_kg", "propellant_kg": "propellant_kg", "thrust_n": "thrust_n", "isp_s": "isp_s", "diameter_m": "diameter_m"}
        mine = {name[k.split(".", 1)[1]]: v for k, v in values.items() if k.split(".", 1)[0] == str(i)}
        given = {name[k]: p.value(k) for k in KEYS if p.value(k) is not None and not p.passive or k == "dry_mass_kg"}
        full = {k: v for k, v in row.items() if k not in ("missing", "notes")} | {k: v for k, v in given.items() if v is not None} | mine
        if i == 0:
            full["dry_kg"] += c.load if load is None else load
        out.append(full | ({"basis": "entered", "completed": number} if mine else {}))
    return out
