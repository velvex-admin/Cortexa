"""The flights of version 3 of Starship, calculated: when each thing happens, against the time line that its maker published for each flight (D-120)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from cortexa.core.cases import Case

PLANS = "SpaceX, mission pages of flights 12 to 16: flight test timelines"
NAMES = {"press": "The air presses hardest", "off": "Most booster engines stop", "back": "The booster turns back", "back_end": "Its burn back ends", "land": "Its landing burn begins", "down": "It is down", "orbit": "The ship's engines stop"}
WHO = "Starship, flight {n}"


@lru_cache(maxsize=4)
def times(load: float = 48000.0) -> dict[str, float]:
    """Seconds after lift-off from Starbase, with the booster back at its tower. The load hardly changes them."""
    from cortexa.flight import recover
    from cortexa.flight.ascent import Goal, Pad
    from cortexa.flight.vehicle import from_register
    from cortexa.industry.register import register
    e = register().get("starship-v3")
    v = from_register(e, {b["id"]: b for b in register().entries.values() if b["kind"] == "engine"}, load)
    way = recover.Way(**{k: e["return"][0][k] for k in ("back", "brake", "land", "first", "lean")})
    c, _, homes = recover.climb(v, Pad("earth", 25.9968, -97.1581, 3.0), Goal(268e3, 30.5), [recover.Plan(0, 9.0, "pad", way, (("the tower", Pad("earth", 25.9968, -97.1581, 20.0)),))])
    off = next(x["t"] for x in c.table.events if x["kind"] == "burnt out" and x["stage"] == 0)  # type: ignore[union-attr]
    out = {"press": float(c.series["t"][int(c.series["q"].argmax())]), "off": float(off), "orbit": float(c.end)}
    for b in homes[0].out.burns:
        if b[0] == "back":
            out |= {"back": homes[0].t0 + b[1], "back_end": homes[0].t0 + b[2]}
        if b[0] == "land":
            out |= {"land": homes[0].t0 + b[1], "down": homes[0].t0 + b[2]}
    return {k: round(x, 1) for k, x in out.items()}


def plan(f: dict[str, Any]) -> dict[str, Any]:
    """One of the real flights as a plan that can be flown here, with its real fault as far as it is known."""
    x = f["fly"]
    steps: list[dict[str, Any]] = [{"do": "cast", "parts": ["Satellites"]}]
    if x["stays"]:
        steps += [{"do": "rest", "hours": 21}, {"do": "land", "site": {"place": "starbase", "pad": "pad-2"}}]
    return {"name": f"Starship flight {f['n']}, flown again", "rocket": {"register": "starship-v3", "back": {"0": "pad"}, **({"cause": x["cause"]} if x.get("cause") else {})}, "pad": {"place": "starbase", "pad": "pad-2"},
            "orbit": {"height_km": x["height_km"], "inclination": x["inclination"]}, "craft": [{"name": "Satellites", "dry_kg": x["payload_kg"], "look": "probe", "basis": "estimate"}], "steps": steps, "wind": "usual", "fairing": False, "assumed": x["said"]}


def cases(flights: list[dict[str, Any]]) -> list[Case]:
    ours = times()
    out = []
    for f in flights:
        t = f.get("times")
        if not t or f["n"] < 13:  # flight 12 was the first of its version and turned its booster back with fewer engines
            continue
        for k, allowed in (("off", 10.0), ("down", 32.0), ("orbit", 30.0)):
            out.append(Case(f"ss{f['n']}-{k}", WHO.format(n=f["n"]), NAMES[k], t[k], ours[k], "s", allowed, PLANS, "The real ship first flew just below an orbit and burned again later; here it goes into its orbit at once." if k == "orbit" else ""))
    last = flights[-1]
    out.append(Case("ss16-back", WHO.format(n=last["n"]), "How long the booster burns back", last["times"]["back_end"] - last["times"]["back"], ours["back_end"] - ours["back"], "s", 5, PLANS, "Not met. The real booster burns longer, with fewer engines or less thrust than the 13 at full power that are taken here; which is not published."))
    return out
