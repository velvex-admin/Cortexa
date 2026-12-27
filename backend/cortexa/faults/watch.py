"""What was watched during a flight, how close each came to its limit, and what this type has shown before (D-113)."""

from __future__ import annotations

from typing import Any

from cortexa.faults.catalogue import OUTSIDE

NOT = ("The strength of the walls of real rockets. No maker publishes how thick they are and how they are stiffened.",
       *(n + "." for n, _, _ in OUTSIDE))


def look(f: dict[str, Any], before: list[dict[str, Any]], booster: tuple[int, int] | None) -> list[dict[str, Any]]:
    """`before`: the figures of earlier flights of this type that succeeded. `booster`: its flights with this one, and the most that any has shown."""
    out: list[dict[str, Any]] = []
    c, marks = f.get("climb") or {}, f.get("marks") or {}

    def row(id: str, name: str, value: float, unit: str, limit: float | None, basis: str, digits: int = 1, shown: float | None = None) -> None:
        state = "open" if limit is None else "broken" if value > limit else "near" if value > 0.9 * limit else "kept"
        out.append({"id": id, "name": name, "value": round(value, digits), "unit": unit, "limit": None if limit is None else round(limit, digits), "basis": basis, "state": state, "shown": None if shown is None else round(shown, digits), "beyond": shown is not None and value > 1.02 * shown})

    def most(key: str, scale: float = 1.0) -> float | None:
        return max((float(m[key]) * scale for m in before if m.get(key) is not None), default=None)

    if c:
        row("air", "Pressure of the air stream", c["peak_q"] / 1000, "kPa", None, "No limit of this rocket is published.", 1, most("max_q", 1e-3))
        row("g", "Greatest load", c["peak_g"], "g", None, "The engines are throttled at the load that its maker states, if one does.", 2, most("max_g"))
    if w := marks.get("wind"):
        row("wind", "Air pressing askew", w["load_lag"] / 1000, "kPa·°", w["least_break"] / 1000, f"The lowest of the {w['of']} breaking loads that makers of other rockets state.")
    if (s := marks.get("swing")) and s.get("greatest") is not None:
        row("swing", "Swing of the engines", s["greatest"], "°", s.get("limit"), s.get("limit_basis") or "Not published for this rocket.", 2)
    for x in marks.get("walls") or []:
        row(f"wall{x['stage']}", f"Wall of {x['name']}, against buckling", 100 * x["buckling"], "%", 100.0, f"NASA's guide on buckling (SP-8007); {x['skin_mm']:.1f} mm of skin with ribs. Real walls bear up to half as much again.", 0)
        row(f"ring{x['stage']}", f"Wall of {x['name']}, against bursting", 100 * x["bursting"], "%", 100.0, "The strength of its metal.", 0)
    if booster:
        row("booster", "Flights of its booster", booster[0], "", booster[1], "The most that any booster has flown.", 0)
    return out
