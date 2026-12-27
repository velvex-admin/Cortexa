"""What a flight is to show, and whether it did: met, partly met or missed, as NASA scored Artemis I (D-114)."""

from __future__ import annotations

from typing import Any

# kind: name, unit of its value, what it asks
KINDS: dict[str, tuple[str, str, str]] = {
    "climb": ("The whole climb without losing an engine", "", "Every engine burns as planned until the orbit."),
    "orbit": ("Reach an orbit, lowest point at least", "km", "The lowest point of the orbit counts."),
    "freed": ("Set free everything that is to be set free", "", "Each “let go” in the plan counts."),
    "relight": ("Light an engine again in space", "", "At least one burn after the climb."),
    "hours": ("Stay in space for", "h", "Counted from lift-off."),
    "landing": ("The first stage lands where it was to land", "", "On its pad, its ship, or in the arms of the tower."),
    "ship": ("What comes home lands whole", "", "A capsule or a ship, at its place."),
    "docked": ("Dock with another craft", "", "At least once."),
    "filled": ("Pass propellant on, at least", "t", "What flows across, not what is left in the tank."),
    "spare": ("Reach the orbit with propellant to spare, at least", "t", "In the tanks of the last stage."),
    "prediction": ("The climb ends within this time of the prediction", "s", "Prediction and flight are the same only if the rocket was built like its drawing."),
}
WORDS = {"met": "Met", "partly": "Partly met", "missed": "Missed"}


def rule(kind: str, f: dict[str, Any], value: float | None = None) -> str:
    """The same rule for real flights, whose facts were read, and for calculated ones."""
    match kind:
        case "climb":
            return {"whole": "met", "engine out": "partly"}.get(str(f.get("climb")), "missed")
        case "orbit":
            if "reached" in f:
                return "met" if f["reached"] else "missed"
            low = f.get("low_km")
            return "missed" if low is None or low < 100 else "met" if low >= (value or 0) * 0.98 else "partly"
        case "freed":
            return "missed" if not f.get("freed") else "met" if f["freed"] >= f["of"] else "partly"
        case "relight":
            return "met" if f.get("relit") else "missed"
        case "hours":
            planned = value or f.get("planned") or 0
            return "met" if f.get("hours", 0) >= planned else "partly" if f.get("hours", 0) >= planned / 2 else "missed"
        case "boostback":
            return "met" if f.get("share", 0) >= 1 else "partly" if f.get("share", 0) >= 0.5 else "missed"
        case "landing" | "ship":
            if f.get("touch") != "soft":
                return "missed"
            return "partly" if f.get("elsewhere") or f.get("engines", 0) < f.get("planned", 0) else "met"
        case "caught":
            return "met" if f.get("caught") else "missed"
        case "entry":
            return "met" if f.get("whole") else "missed"
        case "docked":
            return "met" if f.get("docked") else "missed"
        case "filled" | "spare":
            t = f.get("tonnes", 0.0)
            return "met" if t >= (value or 0) else "partly" if t >= (value or 0) / 2 and t > 0 else "missed"
        case "prediction":
            off = f.get("off_s")
            return "missed" if off is None else "met" if off <= (value or 0) else "partly" if off <= 3 * (value or 0) else "missed"
    return "missed"


def facts(kind: str, f: dict[str, Any], plan: dict[str, Any]) -> tuple[dict[str, Any], str]:
    """What a calculated flight showed, and the words for it."""
    climb, marks, steps, done = f.get("climb") or {}, f.get("marks") or {}, plan.get("steps") or [], int(f.get("steps_done") or 0)
    kinds = [e["kind"] for e in f.get("events") or []]
    orbits = [x["orbit"]["low_m"] / 1000 for x in (f.get("left") or {}).values() if x.get("orbit")]
    match kind:
        case "climb":
            if not climb or f.get("kind") in ("burst", "silent", "control", "buckled", "short"):
                return {"climb": "lost"}, "The climb did not reach its end."
            out = "engine out" in kinds
            return {"climb": "engine out" if out else "whole"}, "An engine gave less than planned." if out else "Every engine burned as planned."
        case "orbit":
            low = max(orbits, default=(climb.get("low_m") or 0) / 1000 or None) if orbits or climb else None
            return {"low_km": low}, f"Lowest point {low:,.0f} km." if low else "No orbit."
        case "freed":
            of = [i for i, s in enumerate(steps) if s.get("do") in ("cast", "split")]
            n = sum(i < done for i in of)
            return {"freed": n, "of": len(of)}, f"{n} of {len(of)}."
        case "relight":
            n = len(f.get("ledger") or [])
            return {"relit": n > 0}, f"{n} {'burn' if n == 1 else 'burns'} after the climb."
        case "hours":
            t = max((s["t"][-1] for s in f.get("stretches") or [] if s.get("t") and not s.get("beside")), default=0.0) / 3600
            return {"hours": t}, f"{t:,.1f} hours."
        case "landing":
            lost = marks.get("lost") or []
            homes = [d["home"] for d in climb.get("dropped") or [] if d.get("home")]
            return {"touch": "soft" if homes and not lost else "hard"}, "It landed." if homes and not lost else "It was lost." if lost else "None was to come back."
        case "ship":
            g = marks.get("landing") or marks.get("splashdown") or (f.get("ok") and any(x.get("ground") for x in (f.get("left") or {}).values()))
            return {"touch": "soft" if f.get("ok") and g else "hard"}, "It came down whole." if f.get("ok") and g else "It did not come home."
        case "docked":
            return {"docked": "docked" in kinds}, "Docked." if "docked" in kinds else "It did not dock."
        case "filled":
            kg = sum(float(e.get("each") or e.get("kg") or 0) for e in f.get("events") or [] if e["kind"] == "filled")
            return {"tonnes": kg / 1000}, f"{kg / 1000:,.1f} t passed on."
        case "spare":
            kg = max(float(climb.get("margin_kg") or 0), 0.0) if f.get("ok") else 0.0
            return {"tonnes": kg / 1000}, f"{kg / 1000:,.1f} t left."
        case "prediction":
            p = f.get("planned") or {}
            off = abs(climb["seconds"] - p["t"][-1]) if climb and p.get("t") and f.get("kind") != "short" else None
            return {"off_s": off}, "No prediction to compare with." if off is None else f"{off:,.1f} s beside it."
    return {}, ""


def score(asked: list[dict[str, Any]], f: dict[str, Any], plan: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for o in asked:
        if o.get("kind") not in KINDS:
            continue
        got, text = facts(o["kind"], f, plan)
        value = float(o["value"]) if o.get("value") is not None else None
        name, unit, _ = KINDS[o["kind"]]
        out.append({"kind": o["kind"], "name": name + (f" {value:g} {unit}" if value is not None and unit else ""), "result": rule(o["kind"], got, value), "text": text})
    return out
