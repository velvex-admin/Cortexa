"""The way of a reusable thing from its landing to its next lift-off, step by step in days (D-111).

Nobody publishes the days of the single steps. What is measured are whole intervals: the 134 that ended in 2026 for boosters of Falcon,
those of the capsules, one for New Glenn, one for Super Heavy. The steps are sized so that their sum is the shortest interval that has been
shown; what goes beyond it in reality is waiting for a mission, a pad or a ship, and Cortexa leaves it to the owner.
"""

from __future__ import annotations

from typing import Any

P, E = "published", "estimate"
W = "https://en.wikipedia.org/wiki/"
SEA = ({"name": "At sea, towed to port", "days": 3.0, "basis": P}, {"name": "Lifted off, legs folded, laid down", "days": 1.5, "basis": E}, {"name": "Road to the hall", "days": 0.5, "basis": E})
LAND = ({"name": "Made safe, legs folded, laid down", "days": 1.0, "basis": E}, {"name": "Road to the hall", "days": 0.2, "basis": E})
JOIN = ({"name": "Second stage joined, checks", "basis": E}, {"name": "Payload joined, rolled out", "days": 2.0, "basis": P})
FALCON_TOLD = "Three days at sea and the last two days before a launch are published. The other steps are estimates: their sum is the shortest turn that any Falcon booster has shown."

# How long a pad needs between two launches at the least, in days: the shortest gap of 2026, and for Starship the best so far
PADS = {"slc-40": (1.88, "45 hours, the shortest gap of 2026"), "slc-4e": (1.34, "32 hours, the shortest gap of 2026"), "pad-2": (38.0, "38 days, the shortest gap so far"), "lc-39a": (1.88, "taken from pad 40, whose equipment is alike; the shortest gap of 2026 was 33 days")}
# How long a landing ship needs from one landing to the next, in days
SHIPS = {"real:ocisly": (2.79, "67 hours, its shortest gap of 2026"), "real:asog": (3.76, "90 hours, its shortest gap of 2026")}
NEW_FALCON = 59.0  # days from one new booster to the next: six were new in 353 days of 2026
LEADER = 37  # flights of the most used booster on the day of the freeze


def inspection(flights: int, crew: bool) -> tuple[str, str]:
    """The class of inspection after so many flights. Said by SpaceX in 2022; nothing newer is known."""
    if crew or flights >= LEADER - 3:
        return "C", "the most thorough: for the boosters with the most flights and before every flight with people"
    if flights and flights % 6 == 0:
        return "B", "every sixth or seventh flight"
    return "A", "after every flight"


def booster(type: str, landed: str, flights: int, crew: bool = False, own: dict[str, float] | None = None) -> dict[str, Any]:
    """From the landing until the booster can lift off again. `landed`: sea, land or tower. `own`: days that the owner states for a rocket of their own."""
    kind, why = inspection(flights, crew)
    look = f"Inspection of class {kind} and work"
    if type in ("falcon-9", "falcon-heavy") or type not in ("starship-v3", "new-glenn"):
        steps = [*SEA, {"name": look, "days": 12.0, "basis": E}, {**JOIN[0], "days": 1.0}, JOIN[1]] if landed == "sea" else [*LAND, {"name": look, "days": 4.0, "basis": E}, {**JOIN[0], "days": 1.5}, JOIN[1]]
        told = FALCON_TOLD if type.startswith("falcon") else "Taken from Falcon 9, because for this rocket nobody has shown a turn. You can state days of your own."
        if own:
            steps = [s | ({"days": float(own["work"]), "basis": "entered"} if s["name"] == look and own.get("work") else {}) for s in steps]
    elif type == "starship-v3":
        steps = [{"name": "Made safe on the tower", "days": 0.33, "basis": P}, {"name": "Lifted down and driven to the hall", "days": 0.19, "basis": P}, {"name": "Inspection and work", "days": 128.0, "basis": E}, {"name": "Rolled out, stacked, rehearsed", "days": 2.5, "basis": E}]
        told = "The first two steps are those of flight 16. The whole is the only quick turn that Super Heavy has shown: booster 14, a version 2, flew again after 131 days. No booster of version 3 has flown twice."
    else:
        steps = [*SEA, {"name": "Inspection, all seven engines replaced", "days": 149.0, "basis": E}, {**JOIN[0], "days": 1.0}, JOIN[1]]
        told = "The whole is the one turn that New Glenn has shown: 157 days between its second and third flight. All seven engines were replaced."
    return {"steps": [dict(s) for s in steps], "told": told, "class": kind, "why": why}


def capsule(type: str) -> dict[str, Any]:
    crew = type == "crew-dragon"
    whole = 137.0 if crew else 164.0
    return {"steps": [{"name": "Lifted from the sea and brought to port", "days": 1.0, "basis": E}, {"name": "Road to the hall in Florida", "days": 5.0, "basis": E}, {"name": "New heat shield, new trunk, inspection", "days": whole - 16.0, "basis": E}, {"name": "Loaded with propellant, joined to the rocket", "days": 10.0, "basis": E}],
            "told": f"The whole is the shortest turn that a {'crew' if crew else 'cargo'} Dragon has shown, {whole:.0f} days from splashdown to launch; usual are {232 if crew else 322}. The single steps are estimates."}


def fairing() -> dict[str, Any]:
    return {"steps": [{"name": "Lifted from the sea and brought to port", "days": 2.0, "basis": E}, {"name": "Cleaned, dried, inspected", "days": 5.35, "basis": E}, JOIN[1]], "told": "The whole is the fastest reuse of a half: 9 days and 8 hours. The single steps are estimates."}


def whole(flow: dict[str, Any]) -> float:
    return sum(float(s["days"]) for s in flow["steps"])
