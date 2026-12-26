"""What a flight can be put together from: the rockets, pads, ships, landers and landing places of the register."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.flight import wind
from cortexa.flight.plan import held_back
from cortexa.flight.vehicle import from_register
from cortexa.industry.craft import parts
from cortexa.industry.register import register
from cortexa.simulation import stations
from cortexa.simulation.profiles import PROFILES, STEPS


@lru_cache(maxsize=1)
def shelf() -> dict[str, Any]:
    r = register()
    pads, rockets = [], []
    for e in r.entries.values():
        if e["kind"] != "place" or e.get("type") != "launch_site":
            continue
        for p in e.get("pads", []):
            if "lat" in p and p.get("status") != "ended":
                pads.append({"place": e["id"], "pad": p["id"], "name": p["name"], "at": e["name"], "lat": p["lat"], "lon": p["lon"], "rockets": p.get("rockets", []), "status": p.get("status"), "note": p.get("note")})
    for e in r.entries.values():
        if e["kind"] != "rocket" or e.get("status") == "cancelled":
            continue
        engines = {s["engine"]: r.get(s["engine"]) for s in e.get("stages", []) if s.get("engine")}
        problem, basis = "", None
        try:
            basis = from_register(e, engines, 1000.0).basis
        except CortexaError as x:
            problem = x.message
        f = e.get("figures", {})
        rockets.append({**r.brief(e), "problem": problem, "basis": basis, "height_m": _of(f, "height_m"), "diameter_m": _of(f, "diameter_m"), "payload_leo_kg": _of(f, "payload_leo_kg"), "held_kg": (held_back().get(e["id"]) or {}).get("held_kg") or 0,
                        "back": [{"stage": x["stage"], "to": [t for t in x["to"] if t == "pad" or e["stages"][x["stage"]].get("count", 1) == 1], "by": x["by"], "note": x["note"], "basis": x["basis"]} for x in e.get("return") or []],
                        "stages": [{"name": s["name"], "solid": s["propellants"] == "solid", "role": s["role"], "engines": s.get("engines") or 1} for s in e.get("stages", [])],
                        "pads": [f"{p['place']}/{p['pad']}" for p in pads if e["id"] in p["rockets"]]})
    craft = [{**r.brief(e), "kind": e["kind"], "crew": _of(e.get("figures", {}), "crew"), "parts": parts(e), "profile": _usual(e.get("way") or {}), "rocket": (e.get("way") or {}).get("rocket")} for e in r.entries.values() if e["kind"] in ("ship", "lander") and e.get("status") != "cancelled"]
    places = [{"id": e["id"], "name": e["name"], "type": e["type"], "body": e["body"], "lat": e["lat"], "lon": e["lon"], "status": e.get("status")}
              for e in r.entries.values() if e["kind"] == "place" and e.get("type") in ("landing", "candidate") and e["body"] in ("moon", "mars")]
    order = {"operating": 0, "flown": 1, "tested": 2, "development": 3, "planned": 4, "paused": 5, "ended": 6}
    for rows in (rockets, craft):
        rows.sort(key=lambda x: (bool(x.get("problem")), order.get(str(x["status"]), 9), x["name"]))
    return {"rockets": rockets, "winds": {p: w for p in dict.fromkeys(x["place"] for x in pads) if (w := wind.site(p))}, "pads": pads, "craft": craft, "places": sorted(places, key=lambda p: (p["body"], p["type"], p["name"])),
            "stations": [{"id": i, "name": r.get(i)["name"], "orbit": stations.craft(i)["orbit"]} for i in stations.known()],
            "profiles": [{"id": k, "needs": [], "ships": [], **v} for k, v in PROFILES.items()], "steps": [{"do": k, **v} for k, v in STEPS.items()]}


def _of(figures: dict[str, Any], key: str) -> float | None:
    return (figures.get(key) or {}).get("value")


def _usual(way: dict[str, Any]) -> str | None:
    """The kind of flight that a craft was made for."""
    does = {g["do"] for g in way.get("legs") or []}
    return "mars-land" if "mars" in does else "moon-land" if "land" in does else "moon-orbit" if "stop" in does else "station" if "visit" in does else None
