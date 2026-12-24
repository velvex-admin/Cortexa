"""The parts of a real ship or lander, as a flight needs them: empty mass, propellant, thrust, specific impulse, shell.

What the register does not know stays empty and is named, so that the owner can enter a value of their own (D-80).
"""

from __future__ import annotations

from typing import Any

FIELDS = {  # of a part -> the figure in the register, what it is called
    "dry_kg": ("dry_mass_kg", "empty mass"), "propellant_kg": ("propellant_kg", "propellant"), "thrust_n": ("thrust_n", "thrust"),
    "isp_s": ("isp_s", "specific impulse"), "diameter_m": ("diameter_m", "diameter"),
}
WORST = {"measured": 0, "published": 1, "estimate": 2}


def _value(figures: dict[str, Any], key: str) -> tuple[float | None, str]:
    f = figures.get(key) or {}
    v = f.get("value")
    return (float(v), f["basis"]) if isinstance(v, (int, float)) else (None, "not_published")


def _whole(e: dict[str, Any]) -> dict[str, Any]:
    """An entry without a list of parts is one part."""
    f = e.get("figures", {})
    out = {k: f[k] for k in ("propellant_kg", "isp_s", "dry_mass_kg") if k in f}
    if "main_thrust_n" in f:
        out["thrust_n"] = f["main_thrust_n"]
    wide = f.get("diameter_m") or f.get("width_m")
    if wide:
        out["diameter_m"] = wide
    whole, _ = _value(f, "mass_kg")
    fuel, basis = _value(f, "propellant_kg")
    dry, _ = _value(f, "dry_mass_kg")
    if dry is None and whole and fuel:
        out["dry_mass_kg"] = {"value": whole - fuel, "basis": basis, "note": "Whole mass less propellant"}
    elif fuel is None and whole and dry:
        out["propellant_kg"] = {"value": whole - dry, "basis": basis if basis != "not_published" else "estimate", "note": "Whole mass less empty mass"}
    return {"name": e["name"], "look": "lander" if e["kind"] == "lander" else "service", "figures": out}


def parts(e: dict[str, Any]) -> list[dict[str, Any]]:
    """From the lowest to the highest. `missing` names what is not in the register."""
    out = []
    for i, p in enumerate(e.get("parts") or [_whole(e)]):
        f = p.get("figures", {})
        row: dict[str, Any] = {"name": p["name"], "shell": p.get("shell", ""), "look": p.get("look", "service"), "stays": bool(p.get("stays")), "least": 0.1, "register": e["id"], "model": f"{e['id']}.{i}", "notes": []}
        passive = bool(p.get("passive"))
        missing, basis = [], "measured"
        for field, (key, word) in FIELDS.items():
            v, b = _value(f, key)
            row[field] = v
            if v is not None:
                basis = b if WORST[b] > WORST[basis] else basis
                if f[key].get("note"):
                    row["notes"].append(f"{word[0].upper()}{word[1:]}: {f[key]['note']}")
            elif field == "dry_kg" or field == "diameter_m" and row["shell"] or field in ("propellant_kg", "thrust_n", "isp_s") and not passive:
                missing.append(field)
        tower, _ = _value(f, "tower_kg")
        if tower:
            row["tower_kg"] = tower
        low, _ = _value(f, "throttle_min_pct")
        if low is not None:
            row["least"] = low / 100
        out.append(row | {"missing": missing, "basis": basis})
    return out
