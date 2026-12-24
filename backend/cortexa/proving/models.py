"""Real suits written in the terms of an invention, with the figures of the register. What is not published is left out, never guessed."""

from __future__ import annotations

from typing import Any

from cortexa.industry.register import register
from cortexa.proving.kinds import Kind

# what the register says in words, as choices; masses are the sub-totals named in its notes
WORDS: dict[str, dict[str, Any]] = {
    "a7lb": {"insulation": "foil", "scrubber": "lioh", "cooler": "sublimator", "garment_kg": 35.4, "pack_kg": 60.8, "maker": "none", "radiator": 0.0, "heater": 0.0},
    "emu": {"insulation": "foil", "scrubber": "metox", "cooler": "sublimator", "garment_kg": 65.2, "pack_kg": 89.2, "maker": "none", "radiator": 0.0, "heater": 0.0},
    "xemu": {"insulation": "foil", "scrubber": "swing", "cooler": "membrane", "garment_kg": 75.8, "pack_kg": 101.6, "maker": "none", "radiator": 0.0, "heater": 0.0},
}
AIM = ("body", "place", "lat", "lon", "begins", "night", "hours", "wearer", "uptake", "work", "work_w", "return_min", "tools_kg")


def begin(kind: Kind, model: str = "") -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """Values, where each comes from, and the fields for which nothing is published."""
    values = kind.begin()
    origins: dict[str, Any] = {f.id: {"basis": f.basis, "source": f.source} for f in kind.fields if f.start is not None and f.basis}
    unknown: list[str] = []
    if not model:
        return values, origins, unknown
    e = register().get(model)
    for f in kind.fields:
        if f.id in WORDS[model]:
            values[f.id] = WORDS[model][f.id]
            origins[f.id] = {"basis": "published", "source": e["name"], "entry": model}
        elif f.register:
            figure = e.get("figures", {}).get(f.register)
            if figure and figure.get("value") is not None:
                values[f.id] = round(figure["value"] * f.scale, 4)
                origins[f.id] = {"basis": figure["basis"], "source": e["name"], "entry": model}
            else:
                values.pop(f.id, None)
                origins.pop(f.id, None)
                unknown.append(f.id)
    return values, origins, unknown


def beside(kind: Kind, model: str, own: dict[str, Any]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    """A real suit doing the day of the owner's invention: its values, the checks that cannot be made, and why."""
    values, _, unknown = begin(kind, model)
    values |= {k: own[k] for k in AIM if k in own}
    leave, said = ["strength", "reserve"], ["strength of its fabric", "use of its emergency oxygen"]
    if "co2_capacity" in unknown and values["scrubber"] in ("lioh", "metox"):
        leave.append("co2")
        said.append("how much carbon dioxide it takes up")
        values["co2_capacity"] = 99.0
    if "electronics" in unknown:
        values["electronics"] = 48.0
        said.append("its power, taken as on Apollo")
    if "leak" in unknown:
        values["leak"] = 9.8
        said.append("its leak, taken as on Apollo")
    for f, check in (("water", "water"), ("cooling_w", "heat")):
        if f in unknown:
            values[f] = kind.get(f).high
            leave.append(check)
            said.append({"water": "the mass of its cooling water", "heat": "its greatest cooling"}[check])
    values["strength"] = 1.0
    return values, tuple(leave), said
