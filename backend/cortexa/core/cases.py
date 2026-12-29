"""A real, published case that a calculation must reproduce before it may judge anything (D-84)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Case:
    id: str
    subject: str
    name: str
    real: float
    calculated: float
    unit: str
    allowed: float  # largest difference, in the unit
    source: str
    note: str = ""

    @property
    def agrees(self) -> bool:
        return bool(abs(self.calculated - self.real) <= self.allowed)

    def as_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in ("id", "subject", "name", "unit", "source", "note", "agrees")} | {
            "real": round(float(self.real), 3), "calculated": round(float(self.calculated), 3), "allowed": round(float(self.allowed), 3)}
