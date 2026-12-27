"""A depot in orbit, filled one tanker at a time while its propellant boils away (D-114)."""

from __future__ import annotations

from typing import Any

from cortexa.registry import projects
from cortexa.registry.db import Tx

TANK = 1600e3  # kg, what the ship of version 3 holds; how much a depot holds is not published
LOSS = 0.1  # percent of full tanks a day: an assumption between a shielded depot of NASA (well under 0.05) and five times as much as is said of others
MOST = 80


def fill(need_kg: float, each_kg: float, every_days: float, loss: float, tank_kg: float = TANK) -> dict[str, Any]:
    """`loss`: percent of full tanks a day, because the warmth comes through the wall whether the tank is full or not."""
    need_kg = min(need_kg, tank_kg)
    held, rows, gone = 0.0, [], 0.0
    for n in range(1, MOST + 1):
        if n > 1:
            away = min(held, loss / 100 * tank_kg * every_days)
            held, gone = held - away, gone + away
        held = min(held + each_kg, tank_kg)
        rows.append({"n": n, "day": round((n - 1) * every_days, 2), "held_kg": round(held)})
        if held >= need_kg - 1:
            return {"tankers": n, "days": round((n - 1) * every_days, 2), "gone_kg": round(gone), "rows": rows, "never": False}
        if n > 1 and held <= rows[-2]["held_kg"] + 1:
            break
    return {"tankers": None, "days": None, "gone_kg": round(gone), "rows": rows[:12], "never": True, "ceiling_kg": round(max(r["held_kg"] for r in rows))}


def stated(tx: Tx | None) -> float:
    """Percent of full tanks a day that the owner states for the cold propellant of Starship."""
    return float(projects.get_setting(tx, "boil_off", LOSS)) if tx is not None else LOSS


def leak(loss: float, tank_kg: float = TANK) -> float:
    """The warmth in kilowatts that such a loss means, for oxygen and methane mixed 3.6 to 1: 213.1 and 510.8 kJ/kg (NIST)."""
    heat = (3.6 * 213.1 + 510.8) / 4.6
    return loss / 100 * tank_kg * heat / 86400


__all__ = ["LOSS", "TANK", "fill", "leak", "stated"]
