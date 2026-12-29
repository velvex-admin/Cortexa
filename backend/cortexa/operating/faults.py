"""Faults that can befall a part, what each does to the calculation, and how its cause is found in the measured values (D-89).

Nothing fails by chance. A fault is set by the owner, or taken from a fixed list whose order never changes, so that the same
exercise is always the same fault.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError


@dataclass(frozen=True, slots=True)
class Fault:
    id: str
    name: str
    acts: str  # the quantity it changes
    adds: bool  # is the size added, or taken away as a share?
    unit: str
    low: float
    high: float
    usual: float
    about: str

    def within(self, size: Any) -> float:
        try:
            s = float(size)
        except (TypeError, ValueError):
            raise CortexaError(f"{self.name}: a number is needed.") from None
        if not self.low <= s <= self.high:
            raise CortexaError(f"{self.name}: the size must lie between {self.low:g} and {self.high:g} {self.unit}.")
        return s

    def bends(self, size: float) -> float:
        """What a size does to the quantity: a sum or a factor."""
        return size if self.adds else 1 + size / 100 if self.acts in ("leak", "dust") else 1 - size / 100


FAULTS = {f.id: f for f in (
    Fault("panels", "Part of the source fails", "gain", False, "%", 1, 100, 25, "Strings of cells or a converter give nothing more."),
    Fault("cells", "Part of the battery fails", "capacity", False, "%", 1, 95, 30, "Cells no longer hold their charge."),
    Fault("dust", "Dust settles faster", "dust", False, "% more", 10, 2000, 200, "As when a storm passes close by."),
    Fault("heater", "The heating fails", "heater", False, "%", 1, 100, 60, "Part of the heaters gives nothing."),
    Fault("insulation", "The insulation is damaged", "leak", False, "% more", 5, 1000, 100, "More warmth passes to the outside."),
    Fault("radiator", "The radiator is blocked", "plate", False, "%", 1, 100, 60, "Warmth is no longer carried off well."),
    Fault("draw", "A machine draws too much", "use", True, "W", 1, 1e6, 1000, "It stays on, and its electricity becomes heat."),
    Fault("air", "Air escapes", "air", True, "kg a day", 0.01, 1000, 1, "A seal or the wall lets more air out."),
    Fault("water", "Less water is won back", "water_back", False, "%", 1, 100, 50, "The machine that cleans the water works badly."),
    Fault("breath", "Less oxygen is won back", "oxygen_back", False, "%", 1, 100, 100, "The machine that wins oxygen from the breath stops."),
    Fault("scrubber", "Carbon dioxide is taken out badly", "co2", False, "%", 1, 100, 50, "It gathers in the air."),
    Fault("pump", "The plant makes less", "output", False, "%", 1, 100, 40, "Its pump clogs or cells fail; it takes less electricity as well."),
)}


def fitting(part: dict[str, Any]) -> list[Fault]:
    """The faults that can befall a part."""
    kind, v = part["kind"], part["values"]
    sunny = v.get("source") == "solar"
    names = {
        "power": ["panels", "cells", *(["dust"] if sunny else []), "heater", "insulation"],
        "habitat": ["heater", "insulation", *(["radiator"] if v.get("plate") else []), "draw", "air", *(["water"] if v.get("water_back") else []), *(["breath"] if v.get("oxygen_back") else []), "scrubber"],
        "rover": [*(["panels"] if v.get("source") in ("solar", "atomic") else []), "cells", *(["dust"] if sunny else []), "heater", "insulation", "draw"],
        "plant": ["pump"],
    }
    return [FAULTS[n] for n in names.get(kind, [])]


def of(part: dict[str, Any], id: Any) -> Fault:
    f = next((f for f in fitting(part) if f.id == id), None)
    if f is None:
        raise CortexaError(f"This fault cannot befall {part['name']}.")
    return f


def usual(part: dict[str, Any], fault: Fault) -> float:
    """The size that is tried when none is named: what a machine draws goes with the size of the part."""
    if fault.id == "draw":
        v = part["values"]
        return max(round(0.2 * (v.get("equipment_w") or v.get("work_w") or 100.0), 1), 1.0)
    return fault.usual


class Effects:
    """The faults of a stretch of days, laid over the quantities they change. `first`: the day at which the stretch begins."""

    def __init__(self, plan: dict[str, Any], set_: list[dict[str, Any]], first: int, days: int, per: int, laid: dict[tuple[str, str], np.ndarray] | None = None) -> None:
        """`laid`: factors for each day that no fault makes: what has not arrived, dust, wear, cables (D-125)."""
        self.first, self.days, self.per, self.laid = first, days, per, laid or {}
        self.set = [(f, of(next(p for p in plan["parts"] if p["id"] == f["part"]), f["fault"])) for f in set_]

    def _over(self, part: str, acts: str, steps: bool) -> tuple[np.ndarray, np.ndarray]:
        n = self.per if steps else 1
        times, plus = np.ones(self.days * n), np.zeros(self.days * n)
        if (y := self.laid.get((part, acts))) is not None:
            times = np.repeat(y[self.first:self.first + self.days], n).astype(float)
        for f, what in self.set:
            if f["part"] == part and what.acts == acts:
                a = max(f["day"] - self.first, 0) * n
                b = (f["day"] + f["lasts"] - self.first) * n if f["lasts"] else len(times)
                if b > a:
                    if what.adds:
                        plus[a:b] += what.bends(f["size"])
                    else:
                        times[a:b] *= what.bends(f["size"])
        return times, plus

    def steps(self, part: str, acts: str, y: np.ndarray | float) -> np.ndarray:
        times, plus = self._over(part, acts, True)
        return np.broadcast_to(np.asarray(y, float), times.shape) * times + plus

    def daily(self, part: str, acts: str, y: np.ndarray | float) -> np.ndarray:
        times, plus = self._over(part, acts, False)
        return np.broadcast_to(np.asarray(y, float), times.shape) * times + plus
