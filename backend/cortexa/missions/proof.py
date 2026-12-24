"""What a calculated flight has shown, and whether that is what a step asks for (D-87). Everything is read from the record of the flight."""

from __future__ import annotations

import math
from typing import Any

from cortexa.industry.register import register

NAMES = {"earth": "the Earth", "moon": "the Moon", "mars": "Mars"}
AIR = 45.0  # kilometres: maps and chosen places agree to this at worst


class Need:
    """One thing that a flight must show."""

    __slots__ = ("data", "kind")

    def __init__(self, kind: str, **data: Any) -> None:
        self.kind, self.data = kind, data

    def text(self) -> str:
        d = self.data
        match self.kind:
            case "rocket":
                return f"The rocket is {_name(d['id'])}."
            case "without":
                return f"The rocket flies without its {d['stage']}."
            case "pad":
                return f"It starts from {_name(d['id'].split('/')[0])}."
            case "carries":
                return f"{_name(d['id'])} takes part."
            case "orbit":
                return f"It ends in orbit around {NAMES[d['world']]}, {_between(d)}."
            case "orbit_once":
                return f"It reaches an orbit around {NAMES[d['world']]}, {_between(d)}."
            case "docked":
                return f"It docks with {_name(d['station']) if d.get('station') else d['part']}."
            case "rested":
                return f"The joined craft stay together for at least {_hours(d['hours'])}."
            case "filled":
                return f"At least {d['kg'] / 1000:,.0f} t of propellant pass into {d['part']}."
            case "remains":
                return f"{d['part']} is still there at the end."
            case "landed":
                where = "near the south pole" if d.get("below") is not None else "on the far side" if d.get("far") else f"within {d['km']:g} km of the chosen place" if d.get("near") else ""
                return f"It lands on {NAMES[d['world']]}{' ' + where if where else ''}."
            case "stayed":
                return f"It stays on {NAMES[d['world']]} for at least {_hours(d['hours'])}."
            case "rose":
                return f"It lifts off from {NAMES[d['world']]} again."
            case "home":
                return "It comes back to the Earth."
            case "toward":
                return f"It leaves the Earth and reaches {NAMES[d['world']]}."
            case "crew":
                return f"A crew of {d['n']} is on board."
            case "uncrewed":
                return "Nobody is on board: this flight comes before the first crew."
        raise KeyError(self.kind)


def _hours(h: float) -> str:
    return f"{h:g} hour{'' if h == 1 else 's'}"


def _name(id: str) -> str:
    return str(register().get(id)["name"])


def _between(d: dict[str, Any]) -> str:
    low, high = d.get("low_km"), d.get("high_km")
    return f"between {low:g} and {high:g} km high" if low and high else f"at least {low:g} km high" if low else f"at most {high:g} km high"


def facts(e: dict[str, Any], f: dict[str, Any], stood: list[dict[str, Any]]) -> dict[str, Any]:
    """`e`: the record; `f`: the flight as calculated; `stood`: craft of earlier flights that took part, with their parts."""
    plan, lock = e["setup"]["plan"], e["lock"]
    aboard = [*(plan.get("craft") or []), *[p for c in stood for p in c["parts"]]]
    if ship := (plan.get("rocket") or {}).get("ship"):
        aboard.append(ship)
    models = {str(p.get("model") or "").rsplit(".", 1)[0] for p in aboard} | set((lock.get("stations") or {}).values())
    versions = {str(p["version"]) for p in plan.get("craft") or [] if p.get("version")}
    events = f["events"]
    world = lock["site"]["body"] if lock.get("site") else f["stretches"][0]["world"] if f["stretches"] else "earth"
    down, stays, rose, last = [], [], set(), None
    for x in sorted([*({"t": s["t"][-1], "s": s} for s in f["stretches"]), *({"t": v["t"], "e": v} for v in events if v["kind"] == "landed")], key=lambda x: (x["t"], "e" in x)):
        if s := x.get("s"):
            if s["kind"] == "ascent":
                rose.add(s["world"])
                if last and last["world"] == s["world"]:
                    stays.append({"world": s["world"], "hours": (s["t"][0] - last["t"]) / 3600})
                    last = None
            if s["world"] in NAMES:
                world = s["world"]
        else:
            last = {"world": world, "at": x["e"]["at"], "t": x["t"], "mass_kg": float(x["e"].get("mass") or 0)}
            down.append(last)
    if last and last["world"] != "earth":
        stays.append({"world": last["world"], "hours": max(f["took_s"] - last["t"], 0) / 3600})
    rests, joined = [], False
    for x in plan.get("steps") or []:
        joined = joined or x["do"] == "meet"
        if x["do"] == "rest" and joined:
            rests.append(float(x.get("hours") or 0))
        if x["do"] in ("split", "land"):
            joined = False
    rings = [(s["world"], _low(s)) for s in f["stretches"] if s["kind"] == "coast" and s["world"] in NAMES]
    return {
        "touched": {w: max(d["mass_kg"] for d in down if d["world"] == w) for w in {d["world"] for d in down}}, "rockets": {r for c in stood for r in c.get("rockets", [])},
        "ok": e["verdict"] == "holds", "rocket": (lock.get("vehicle") or {}).get("register"), "without": (lock.get("vehicle") or {}).get("without") or [], "place": (lock.get("site") or {}).get("place"), "pad": (lock.get("site") or {}).get("pad"),
        "models": models - {""}, "versions": versions, "docked": [str(v.get("name")) for v in events if v["kind"] in ("docked", "joined")], "stations": lock.get("stations") or {},
        "met": {c["name"]: [p["name"] for p in c["parts"]] for c in stood}, "filled": [(str(v.get("name")), float(v.get("kg") or 0)) for v in events if v["kind"] == "filled"], "left": e["metrics"].get("left") or [],
        "down": down, "stays": stays, "rose": rose, "rests": rests, "worlds": [s["world"] for s in f["stretches"]], "crew": int(plan.get("crew") or 0), "rings": rings, "orbit": f.get("orbit"),
        "speed": (f["marks"].get("landing") or {}).get("speed_ms"),
    }


def apart(world: str, a: tuple[float, float], b: tuple[float, float]) -> float:
    """Kilometres over the ground."""
    p, q = math.radians(a[0]), math.radians(b[0])
    c = math.sin(p) * math.sin(q) + math.cos(p) * math.cos(q) * math.cos(math.radians(a[1] - b[1]))
    return math.acos(max(-1.0, min(1.0, c))) * {"earth": 6371.0, "moon": 1737.4, "mars": 3389.5}[world]


def shown(n: Need, x: dict[str, Any]) -> tuple[bool, str]:
    """Whether the flight shows it, and what it showed."""
    d = n.data
    match n.kind:
        case "rocket":
            return x["rocket"] == d["id"], f"It flew on {_name(x['rocket'])}." if x["rocket"] else "It flew on no rocket of the register."
        case "without":
            return d["stage"] in x["without"], "" if d["stage"] in x["without"] else f"The {d['stage']} was on board."
        case "pad":
            place, _, pad = d["id"].partition("/")
            good = x["place"] == place and (not pad or x["pad"] == pad)
            return good, f"It started from {_name(x['place'])}." if x["place"] else "It started from another place."
        case "carries":
            return d["id"] in x["models"], "" if d["id"] in x["models"] else "Nothing of it was on board."
        case "orbit":
            left = next((c for c in x["left"] if not c.get("name")), None)
            if not left or not left.get("orbit") or left["world"] != d["world"]:
                return False, "It did not end in that orbit."
            low, high = left["orbit"]["low_m"] / 1000, left["orbit"]["high_m"] / 1000
            return low >= d.get("low_km", 0) - 1 and high <= d.get("high_km", 1e9) + 1, f"It ended {low:,.0f} to {high:,.0f} km high."
        case "orbit_once":
            high = max((low for world, low in x["rings"] if world == d["world"]), default=0.0)
            return high >= d.get("low_km", 0), f"It flew {high:,.0f} km high."
        case "docked":
            if d.get("station"):
                good = any(x["stations"].get(k) == d["station"] for k in x["docked"])
            else:
                good = any(k == d["part"] or d["part"] in x["met"].get(k, []) for k in x["docked"])
            return good, "" if good else ("It docked with " + ", ".join(x["docked"]) + "." if x["docked"] else "It docked with nothing.")
        case "rested":
            got = max(x["rests"], default=0.0)
            return got >= d["hours"], f"They stayed together for {_hours(got)}."
        case "filled":
            got = max((kg for name, kg in x["filled"] if name == d["part"]), default=0.0)
            return got >= d["kg"], f"{got / 1000:,.0f} t passed." if got else "No propellant passed into it."
        case "remains":
            good = any(p["name"] == d["part"] for c in x["left"] for p in c["parts"])
            return good, "" if good else "It is not among what the flight left."
        case "landed":
            here = [q for q in x["down"] if q["world"] == d["world"]]
            if not here:
                return False, f"It did not land on {NAMES[d['world']]}."
            lat, lon = here[-1]["at"]
            where = f"It came down at {abs(lat):.1f}° {'north' if lat >= 0 else 'south'}, {abs((lon + 180) % 360 - 180):.1f}° {'east' if (lon + 180) % 360 >= 180 else 'west'}."
            good = (d.get("below") is None or lat <= d["below"]) and (not d.get("far") or abs((lon + 180) % 360 - 180) > 90) and (not d.get("near") or apart(d["world"], (lat, lon), d["near"]) <= d["km"])
            return good, where
        case "stayed":
            got = max((s["hours"] for s in x["stays"] if s["world"] == d["world"]), default=0.0)
            return got >= d["hours"] - 0.1, f"It stayed for {got:,.0f} hours."
        case "rose":
            good = d["world"] in x["rose"]
            return good, "" if good else "It stayed on the ground."
        case "home":
            good = any(q["world"] == "earth" for q in x["down"])
            return good, f"It came down at {x['speed']:.1f} m/s." if good and x["speed"] else "" if good else "It did not come back."
        case "toward":
            good = d["world"] in x["worlds"] and "sun" in x["worlds"] if d["world"] == "mars" else d["world"] in x["worlds"]
            return good, "" if good else "It did not get there."
        case "crew":
            return x["crew"] >= d["n"], f"{x['crew'] or 'Nobody'} on board."
        case "uncrewed":
            return x["crew"] == 0, "" if x["crew"] == 0 else f"{x['crew']} people were on board."
    raise KeyError(n.kind)


def _low(s: dict[str, Any]) -> float:
    """The lowest point of a stretch of free flight, in kilometres."""
    return min(math.hypot(*p) for p in s["path"]) / 1000 - {"earth": 6378.137, "moon": 1737.4, "mars": 3396.19}[s["world"]]
