"""What a machine would weigh: each block by what such hardware has weighed so far (D-130).

A block says what it does, not what it is made of. Its weight is therefore an estimate from published hardware: one figure for each kind, times its size.
Machines smaller than those behind the figures come out too light, because boxes, valves and controls do not shrink with them.
"""

from __future__ import annotations

from math import exp, log
from typing import Any

from cortexa.laboratory import matter

G0 = 9.80665
GROWS, FRAME = 0.30, 0.177  # what the mass of a first sketch usually grows by; frame, of everything that is mounted on it
GROWS_FROM = "NASA COMPASS, Enceladus stage (TM-2011-216973): 30 % growth; Lucy (NTRS 20250001468): frame 17.7 % of the empty craft"
BVAD = "NASA, Life support baseline values and assumptions, TP-2015-218570 rev. 2 (2022)"
CAMP = "NASA/CR-2020-220368, Small lunar base camp power (2020)"
TRADES = "Mason and others, Key design trades for a lunar fission surface power system (2025)"
ASSUMED = "Assumed: nothing published was found"
# kW of heat, kg of reactor, kg of shield: Kilopower with 1 and with 10 kW, and the plan of 2025 with 40 kW of electricity
REACTOR = ((4.3, 136.0, 148.0), (43.3, 235.0, 547.0), (175.0, 1132.0, 1370.0))
PACKS = {"O2": (0.275, 1.45), "N2": (0.524, 1.93), "Xe": (0.099, 0.099), "Kr": (0.099, 0.099), "H2": (0.35, 10.0), "CH4": (0.30, 2.0), "H2O": (0.10, 0.10)}  # kg of tank for each kg: cold and liquid; pressed gas
PACK_FROM = {"O2": BVAD, "N2": BVAD, "Xe": "NASA TM-2011-216973, xenon tank"}
CELLS = {"moon": (3.3, "NASA TM-20210011743, vertical array for the Moon, with its mast"), "mars": (1.5, "Compact Telescoping Surface Array (NASA, 2019), its aim"), "space": (2.1, "Lucy, solar wings (NTRS 20250001468)")}


def _between(kw: float, i: int) -> float:
    """Reactors do not shrink with their power: a power law from one published size to the next, and beyond them as over the last piece."""
    rows = REACTOR
    a, b = (rows[0], rows[1]) if kw < rows[1][0] else (rows[1], rows[2])
    return exp(log(a[i]) + (log(kw) - log(a[0])) * (log(b[i]) - log(a[i])) / (log(b[0]) - log(a[0])))


def _process(p: dict[str, Any], m: dict[str, Any], most: dict[tuple[str, str], float]) -> tuple[float, str, bool]:
    """kg, where the figure is from, and whether it is an assumption. `most`: the strongest flow through each block, W, by block and account it goes to."""
    v, k, ports = p["values"], p["kind"], p["ports"]
    into = lambda at: most.get((p["id"], ports.get(at, "")), 0.0) / 1000  # kW  # noqa: E731
    stores = {s["id"]: s for s in m["stores"]}
    if k == "radiate":
        return (v["m2"] * 5.0, TRADES + ": radiator that unfolds, 5 kg/m²", False) if v["emits"] >= 0.2 else (v["m2"] * 1.5, CAMP + ": 20 layers of insulation, 1.5 kg/m²", False)
    if k == "conduct":
        return v["wk"] * 0.3, ASSUMED + ": heat pipes, 0.3 kg for each watt and degree", True
    if k == "pump":
        return max(most.get((p["id"], ports.get("hot", "")), 0.0) / 1000 - v["watt"] / 1000, v["watt"] / 1000) * 4.8, "Lunar base heat pump, phase 1 (1995): 4.8 kg for each kilowatt that is lifted", False
    if k == "nuclear":
        kw = v["watt"] / 1000
        if v["half"] > 0:
            return v["watt"] / 156.0, "Heat module of the ASRG (NASA, 2007): 156 W/kg", False
        if kw > 5000:
            return 0.0, "Counted with its nozzle", False
        return _between(max(kw, 0.5), 1) + _between(max(kw, 0.5), 2), CAMP + "; " + TRADES + ": reactor and shield", False
    if k == "cells":
        kg, src = CELLS["moon" if m["place"].startswith("moon") else "mars" if m["place"] == "mars" else "space"]
        return v["m2"] * kg, src, False
    if k == "mirror":
        return v["m2"] * 3.3, ASSUMED + "; taken like solar cells on the Moon", True
    if k == "engine":
        return into("bus") * 19.7, TRADES + ": Stirling engines as built in, 19.7 kg for each kilowatt of electricity", False
    if k == "thermo":
        return into("bus") * 124.0, "Next radioisotope generator (NTRS 2024): 124 kg for each kilowatt of electricity with their housing, without the heat source", False
    if k == "heater":
        return v["watt"] / 1000 * 1.02, "NASA TM-2011-216973: 1 kg for each kilowatt", False
    if k == "beam":
        mirror = 50.0 * 0.785 * v["sends"] ** 2
        return v["watt"] * v["laser"] / 1e5 * 13.3 + mirror + 0.785 * v["gets"] ** 2 * 2.1, "Laser power beaming for the Moon (NASA, 2024): 13 kg for each kilowatt of light, not made for space; mirror 50 kg/m²", False
    if k in ("motor", "brake"):
        kw = v["watt"] / 1000 if k == "motor" else most.get((p["id"], ports.get("bus", "")), 0.0) / 1000
        return kw / 2.4, "Mars Science Helicopter (NASA/TM, 2020): motors with 2.4 kW/kg", False
    if k == "rotor":
        lifted = sum(s["values"]["kg"] for s in m["stores"] if s["id"] == ports.get("mover"))
        return into("air") / 2.4 + most.get((p["id"], "air"), 0.0) / 2.4e6 + 0.15 * lifted, "Mars Science Helicopter (NASA/TM, 2020): blades and hubs 15 % of what flies", False
    if k == "nozzle":
        gas = stores.get(ports.get("tank", ""), {}).get("substance", "H2")
        hot = stores[ports["body"]]["values"]["bears"] if ports.get("body") else stores.get(ports.get("tank", ""), {"values": {"t": 293}})["values"]["t"]
        push = v["flow"] * (2 * matter.heat(gas, 1.0, min(hot, 3000.0))) ** 0.5 * v["share"] / 100
        if ports.get("body") and push > 1e4:
            return push / (3.25 * G0), "NTR study (NASA/TM-2018-219725): thrust 3 to 3.5 times the weight, reactor included", False
        return push / (30 * G0) + 0.5, ASSUMED + ": thrust 30 times the weight", True
    if k == "ion":
        return v["watt"] / 1000 * 6.5, "NEXT (NASA): thruster 1.8 and its electronics 4.7 kg for each kilowatt", False
    if k == "sail":
        return 0.0125 * v["m2"] + 6.7, "ACS3 (NASA, 2023): film and booms 12.5 g/m², 6.7 kg to unfold it", False
    if k == "turn":
        t = matter.turning(p["texts"]["equation"])
        kw = v["rate"] / 3600 * abs(t.joule) / 1000 * (v["share"] / 100 if t.joule < 0 else 100 / v["share"])
        if {"CO2", "CO", "O2"} <= {*t.takes, *t.gives} and t.joule > 0:
            each = 1.0 if next(iter(t.gives)) == "O2" else t.gives["O2"]
            return v["rate"] * each * 470.0, "Kleinhenz and Paz (NASA, 2017): plant for Mars, 470 kg for each kilogram of oxygen an hour", False
        if ports.get("energy") and t.joule < 0:
            return kw * 5.95, CAMP + ": fuel cell, 5.95 kg/kW", False
        known = set(t.takes) == {"H2O"}
        return kw * 5.46, CAMP + ": electrolysis, 5.46 kg/kW" if known else ASSUMED + "; taken like electrolysis", not known
    if k == "press":
        return most.get((p["id"], ports.get("warms", "space")), 0.0) / 1000 * 20.0, ASSUMED + ": 20 kg/kW", True
    if k == "boil":
        return 1.5, ASSUMED + ": 1.5 kg", True
    return 0.0, "", False  # what only names a flow, or whom it serves


def weigh(m: dict[str, Any], flows: list[dict[str, Any]]) -> dict[str, Any]:
    """Parts with their weight, the frame, the growth, and the whole. `flows` as in the answer of a machine."""
    most: dict[tuple[str, str], float] = {}
    for f in flows:
        if f.get("most"):
            for end in (f["to"], f["from"]):
                most[f["by"], end] = max(most.get((f["by"], end), 0.0), abs(f["most"]))
    parts: list[dict[str, Any]] = []
    on: dict[str, float] = {}
    for p in m["processes"]:
        kg, src, guess = _process(p, m, most)
        if kg > 0:
            at = p["ports"].get("body") if p["kind"] in ("radiate", "nuclear", "mirror") else None
            parts.append({"id": p["id"], "name": p["name"], "kg": kg, "source": src, "assumed": guess, "of": at})
            if at and p["kind"] != "mirror":
                on[at] = on.get(at, 0.0) + kg
    held = fills = 0.0
    for s in m["stores"]:
        v = s["values"]
        if s.get("found"):
            parts.append({"id": s["id"], "name": s["name"], "kg": 0.0, "source": "Found there, not brought", "assumed": False, "of": None})
        elif s["kind"] == "bus":
            parts.append({"id": s["id"], "name": s["name"], "kg": v["wh"] / 160.0, "source": "Lithium-ion packs, 160 Wh/kg (NASA, regenerative fuel cell review, 2020)", "assumed": False, "of": None})
        elif s["kind"] == "tank":
            cold, gas = PACKS.get(s["substance"], (0.10, 0.10))
            each = cold if v["t"] < 150 or s["substance"] not in PACKS else gas
            fills += v["kg"]
            parts.append({"id": s["id"], "name": f"{s['name']}: the tank", "kg": v["room"] * each, "source": PACK_FROM.get(s["substance"], ASSUMED), "assumed": s["substance"] not in PACK_FROM, "of": None})
        elif s["kind"] == "body":
            # the mass that holds the warmth is mostly that of the hardware sitting on it: only what goes beyond it is counted once more
            parts.append({"id": s["id"], "name": s["name"], "kg": max(v["kg"] - on.get(s["id"], 0.0), 0.0), "source": "As you entered it, less what is mounted on it", "assumed": False, "of": None})
        else:
            held += v["kg"]
    built = sum(p["kg"] for p in parts)
    brought = sum(p["kg"] for p in parts if p["source"] != "As you entered it, less what is mounted on it")
    housed = sum(p["kg"] for p in parts if p["source"].startswith("Next radioisotope"))  # that figure holds its housing already
    frame = (brought - housed) * FRAME / (1 - FRAME)
    grown = (brought + frame) * GROWS
    return {"parts": sorted((p for p in parts if p["kg"] > 0 or p["source"].startswith("Found")), key=lambda p: -p["kg"]), "frame": frame, "growth": grown, "machine": built + frame, "whole": built + frame + grown, "contents": fills, "brought": built + frame + grown + fills, "moves": held, "from": GROWS_FROM}
