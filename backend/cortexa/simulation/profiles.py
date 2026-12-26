"""The usual kinds of flight, each with the steps that real flights of its kind took. A proposal: every step can be changed."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError

PROFILES: dict[str, dict[str, Any]] = {
    "orbit": {"name": "To Earth orbit", "about": "Lift-off, the climb, and the release of what is carried. The way of every satellite.", "world": "earth"},
    "station": {"name": "To a space station", "about": "The launch waits until the turning Earth carries the pad under the orbit of the station; then the ship catches up, docks, and a capsule returns to the sea.",
                "world": "earth", "needs": ["craft", "target"], "ships": ["crew-dragon", "soyuz-ms", "shenzhou", "cygnus-xl"]},
    "ship-home": {"name": "Starship to orbit and back", "about": "Up, one day in orbit, and back on its belly to the tower from which it started. The ship lets go of its load in orbit.",
                  "world": "earth", "rocket": "starship-v3"},
    "moon-around": {"name": "Round the Moon and back", "about": "Once round the Moon and home again without another large burn, as Artemis II flew in April 2026.", "world": "moon", "needs": ["craft", "capsule"], "ships": ["orion"],
                    "rocket": "sls-block-1"},
    "moon-orbit": {"name": "Into orbit around the Moon", "about": "Three to five days on the way, then a burn behind the Moon that keeps the craft there. The way of relay satellites and mapping craft.", "world": "moon", "needs": ["craft"], "ships": ["orion"]},
    "moon-land": {"name": "A landing on the Moon", "about": "To the Moon, into a low orbit, down to a chosen place. The way of robotic landers and cargo.", "world": "moon", "needs": ["craft", "site"], "ships": ["blue-ghost", "nova-c", "blue-moon-mk1", "change-6"]},
    "moon-return": {"name": "To the Moon's surface and home", "about": "A ship and a lander: the ship waits in lunar orbit, the lander goes down and comes back up to it, and the capsule returns to the Earth. The order of Apollo; Artemis IV and China's landing use two launches.",
                    "world": "moon", "needs": ["craft", "site", "capsule"], "ships": ["apollo-csm", "apollo-lm"], "rocket": "saturn-v"},
    "mars-orbit": {"name": "Into orbit around Mars", "about": "Months on the way, then one long burn into a stretched orbit.", "world": "mars", "needs": ["craft"], "ships": []},
    "mars-land": {"name": "A landing on Mars", "about": "Straight from the way into the air of Mars: heat shield, parachute, engines. The way of every American lander since 1997.", "world": "mars", "needs": ["craft", "site", "shell"], "ships": ["msl-skycrane"]},
    "own": {"name": "My own steps", "about": "An empty list to be filled step by step.", "world": ""},
}

STEPS: dict[str, dict[str, Any]] = {
    "cast": {"name": "Let go of parts", "about": "The named parts are released and are no longer calculated.", "fields": ["parts"]},
    "leave": {"name": "Leave for the Moon or Mars", "about": "One burn out of Earth orbit.", "fields": ["world", "days", "height_km", "inclination", "straight", "site"]},
    "around": {"name": "Round the Moon and home", "about": "One burn out of Earth orbit; the Moon turns the path back.", "fields": ["height_km", "land"]},
    "halo": {"name": "Into the halo orbit at the Moon", "about": "From an orbit around the Earth round the Moon at 130 km with a burn there, and into the nearly rectilinear orbit that reaches 70,000 km out. From a low orbit around the Moon: up into it.", "fields": ["days", "to"]},
    "lower": {"name": "From the halo orbit into a low one", "about": "One burn far out, one at the lowest point. With a place, the low orbit passes over it.", "fields": ["height_km", "site"]},
    "stop": {"name": "Brake into orbit", "about": "At the lowest point over the Moon or Mars.", "fields": ["height_km", "high_km"]},
    "raise": {"name": "Change the height of the orbit", "about": "Two burns, half a turn apart.", "fields": ["height_km"]},
    "rest": {"name": "Wait", "about": "In orbit, docked, or on the ground.", "fields": ["hours"]},
    "meet": {"name": "Meet and dock", "about": "With a craft that is already in orbit. The last way to the port is flown with the small thrusters, as the real ship of that kind does it. Whether the latches catch depends on the speed of the first touch and on how far beside the middle it comes.",
             "fields": ["name", "patience_h", "touch_ms", "blind_m"]},
    "turn": {"name": "Turn round and dock", "about": "The ship lets go, turns, docks with what stood below it and pushes from then on, as Apollo did on its first day.", "fields": ["parts"]},
    "split": {"name": "Undock", "about": "The named parts fly on; the others wait in this orbit.", "fields": ["parts", "keep"]},
    "land": {"name": "Land", "about": "On the Moon with engines; on the Earth and Mars through the air.", "fields": ["site", "storm"]},
    "up": {"name": "Take off", "about": "From the ground into orbit, to a ship that waits there or alone.", "fields": ["to", "height_km"]},
    "join": {"name": "Take up a craft on the ground", "about": "One that stands beside this one: its parts belong to this craft from then on.", "fields": ["name"]},
    "fill": {"name": "Pass propellant on", "about": "From the named parts into another part that is docked. How well this works without weight is not calculated.", "fields": ["parts", "into", "kg", "keep_kg", "times"]},
    "under": {"name": "Launch under another orbit", "about": "Only as the first step: the hour of launch is chosen so that the pad passes under the orbit of the other craft, which later comes to this one.", "fields": ["name"]},
    "home": {"name": "Go home to the Earth", "about": "One burn, the way back, and the entry of the capsule.", "fields": ["days", "site", "land"]},
}


def _place(lat: float, lon: float, name: str) -> dict[str, Any]:
    return {"world": "earth", "latitude": lat, "longitude": lon, "name": name}


# Where ships that come home from a station usually come down. The areas are the real ones, the points in them are chosen by Cortexa.
PACIFIC = _place(31.5, -118.5, "Pacific Ocean off California")
AREAS = {
    "starliner": _place(32.94, -106.42, "White Sands"),
    "soyuz-ms": _place(47.3, 69.5, "Steppe south-east of Dzhezkazgan"),  # nasa.gov/blogs/spacestation, landings of 2024, 2025 and 2026
    "shenzhou": _place(41.6, 100.1, "Dongfeng landing area"),
    "mengzhou": _place(41.6, 100.1, "Dongfeng landing area"),
    "gaganyaan": _place(21.5, 68.0, "Arabian Sea off Gujarat"),
}


def draft(kind: str, parts: list[dict[str, Any]], *, last_stage: str, site: dict[str, Any] | None, target: dict[str, Any] | None, waiting: list[dict[str, Any]]) -> dict[str, Any]:
    """`target`: a station or craft in orbit around the Earth; `waiting`: a lander that is already at the Moon, with its parts."""
    if kind not in PROFILES:
        raise CortexaError("That kind of flight is not known.")
    names = [p["name"] for p in parts]
    capsule = [p for p in parts if p.get("shell") == "capsule"]
    lander = [p["name"] for p in parts if p.get("look") in ("lander", "ascent")]
    say: list[str] = []
    orbit: dict[str, Any] = {"height_km": 200}
    release = [{"do": "cast", "parts": [last_stage]}] if last_stage else []
    steps: list[dict[str, Any]] = []
    if kind == "orbit":
        orbit, steps = {"height_km": 400}, release
    elif kind == "ship-home":
        orbit = {"height_km": 300}
        steps = [{"do": "cast", "parts": ["Cargo"]}, {"do": "rest", "hours": 20}, {"do": "land", "site": {"place": "ksc", "pad": "lc-39a-starship"}}]
        say.append("It lands where it can be caught: at the tower of the Starship pad at Kennedy. Under the last step you may choose another place.")
    elif kind == "station":
        if target is None:
            say.append("Choose the station or craft to dock with.")
        else:
            orbit = {"height_km": max(200, round(target["low_m"] / 1000 - 150)), "inclination": round(target["inclination_deg"], 2)}
            steps = [*release, {"do": "meet", "name": target["name"]}, {"do": "rest", "hours": 24}]
            if capsule:
                home = site or AREAS.get(str(capsule[0].get("register")), PACIFIC)
                steps += [{"do": "split", "parts": names, "keep": target["name"]}, {"do": "land", "site": home}]
                if not site:
                    say.append(f"It comes home to its usual area: {home['name']}. The point there is chosen by Cortexa; under the last step you may choose another.")
            else:
                say.append("Nothing in this craft can enter the air, so it stays at the station.")
    elif kind == "moon-around":
        steps = [{"do": "around", "height_km": 6500, "land": True}]
    elif kind == "moon-orbit":
        steps = [{"do": "leave", "world": "moon", "days": 4, "height_km": 100, "inclination": 90}, {"do": "stop", "height_km": 100}]
    elif kind == "moon-land":
        steps = [{"do": "leave", "world": "moon", "days": 4, "height_km": 100, "site": site}, {"do": "stop", "height_km": 100}, {"do": "rest", "hours": 4}, {"do": "land", "site": site}]
    elif kind == "moon-return":
        own = [n for n in names if n not in lander]
        ship = "Ship in lunar orbit"
        steps = [{"do": "leave", "world": "moon", "days": 3, "height_km": 110, "site": site}, {"do": "stop", "height_km": 110}, {"do": "rest", "hours": 2}]
        if not lander and waiting:
            w = waiting[0]
            lander = w["parts"]
            steps[-1] = {"do": "meet", "name": w["name"], "patience_h": 48}
        if not lander:
            say.append("There is no lander: add one to this launch, or choose one that already waits in lunar orbit.")
        elif not own:
            say.append("There is no ship to wait in lunar orbit and to go home with.")
        else:
            last = lander[-1]
            if lander[-1] in names and names.index(lander[-1]) < names.index(own[0]):  # it stands below the ship, as on the Saturn V
                steps.insert(1, {"do": "turn", "parts": own})
            steps += [{"do": "split", "parts": lander, "keep": ship}, {"do": "land", "site": site}, {"do": "rest", "hours": 24}, {"do": "up", "to": ship}, {"do": "cast", "parts": [last]}, {"do": "home", "days": 3, "land": True}]
    elif kind == "mars-orbit":
        steps = [{"do": "leave", "world": "mars", "days": 300, "height_km": 400, "inclination": 75}, {"do": "stop", "height_km": 400, "high_km": 30000}]
    elif kind == "mars-land":
        steps = [{"do": "leave", "world": "mars", "days": 300, "site": site, "straight": True}, {"do": "land", "site": site}]
        if not any(p.get("shell") for p in parts):
            say.append("Nothing in this craft has a heat shield, so it cannot enter the air of Mars.")
    if "capsule" in PROFILES[kind].get("needs", []) and not capsule:
        say.append("Nothing in this craft is a capsule, so nothing can come home through the air.")
    return {"orbit": orbit, "steps": steps, "say": say}
