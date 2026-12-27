"""A whole rocket from the owner's choices: sizes, masses, thrust and what it can lift (D-72).

Tanks are sized by the volume of the propellant. The empty mass is a fit to 24 real stages of the register: propellant, surface of the
tanks, what stands on top, and insulation for hydrogen. No aerodynamics and no bending are worked out here.
"""

from __future__ import annotations

import math
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.rocketry import engines, walls
from cortexa.rocketry.engines import FEEDS, FUELS, G0

# relative mass of a tank wall, and the alloy it stands for
METALS: dict[str, dict[str, Any]] = {
    "aluminium": {"name": "Aluminium", "mass": 1.0, "alloy": "al-2219"},
    "aluminium-lithium": {"name": "Aluminium-lithium", "mass": 0.86, "alloy": "al-2219"},
    "steel": {"name": "Stainless steel", "mass": 1.22, "alloy": "ss-304l"},
    "carbon": {"name": "Carbon fibre", "mass": 0.68, "alloy": None},
}
COATS = ("white", "orange", "black", "silver", "grey", "red", "blue", "green", "yellow")
SOLID = {"isp_vac_s": 272.0, "isp_sea_s": 244.0, "density": 1750.0, "case": 0.115, "burn_s": 115.0}
MOST_ENGINES = 37


def start() -> dict[str, Any]:
    """The rocket a new design begins with: it reaches orbit with ten tonnes."""
    ready = {e["id"]: e for e in engines.READY}
    return {
        "diameter": 3.7, "nose": 4.6, "nose_length": 7.0, "payload_kg": 10000.0, "metal": "aluminium", "margin": 1.4, "coat": "white",
        "stages": [{"engine": ready["kerosene-medium"], "count": 9, "propellant_kg": 380000.0},
                   {"engine": ready["kerosene-space"], "count": 1, "propellant_kg": 92000.0}],
        "boosters": None,
    }


def arrange(n: int, r: float, room: float) -> list[tuple[int, float]] | None:
    """Rings of n equal circles of radius r inside a circle of radius `room`: (how many, ring radius), or None if they do not fit."""
    gap = r * 1.05
    if n == 1:
        return [(1, 0.0)] if gap <= room else None
    rings, left, out = [], n, room - gap
    if n <= 4:
        need = gap / math.sin(math.pi / n)
        return [(n, min(need * 1.12, out))] if need <= out + 1e-9 else None
    while left > 0:
        if out < gap * 0.35:
            if left == 1 and (not rings or out >= -gap * 1.0):
                rings.append((1, 0.0))
                left = 0
                break
            return None
        most = max(1, math.floor(math.pi / math.asin(min(1.0, gap / out)) + 1e-9)) if out >= gap else 1
        # keep one for the middle where it makes a fuller pattern
        take = left if left <= most and not (left == most + 1) else most
        if take == left and left > 4 and out >= 2 * gap and rings == [] and left - 1 <= most:
            take = left - 1
        if take == 1:
            rings.append((1, 0.0))
        else:
            rings.append((take, out))
        left -= take
        out -= 2 * gap
    return rings


def _tank(prop: float, density: float, r: float) -> tuple[float, float]:
    """Volume and length of the cylinder that holds it, ends included."""
    v = prop / density / 0.96
    ends = 2 * (2 / 3) * math.pi * r**3 * 0.7  # flattened domes
    return v, max(0.35 * r, (v - ends) / (math.pi * r * r)) + 1.4 * r


def _body(prop: float, fuel: engines.Fuel, bar: float, volume: float, r: float, above: float) -> float:
    """What a stage weighs without its engines: a fit to 24 real stages of the register with published masses, from the Saturn V to
    Firefly Alpha. Half of them are met within a tenth, the worst are 46 percent too light and 63 percent too heavy. Tanks that must
    hold more than 3 bar need thicker walls on top."""
    return 0.0371 * prop + 16.9 * 2 * volume / r + 0.0033 * above + fuel.insulation * volume + 2 * max(bar - 3, 0) * 1e5 * volume * 2700 * 1.4 / 420e6


def work_out(spec: dict[str, Any]) -> dict[str, Any]:
    """Everything that follows from a specification. `problems` stop it from being saved, `hints` do not."""
    r = float(spec["diameter"]) / 2
    metal = METALS.get(spec.get("metal", ""), METALS["aluminium"])
    margin, payload = float(spec["margin"]), float(spec["payload_kg"])
    nose = float(spec["nose"]) / 2
    given = spec["stages"]
    if not 0.25 <= r <= 8:
        raise CortexaError("The rocket can be 0.5 to 16 m wide.")
    if not 1 <= len(given) <= 4:
        raise CortexaError("A rocket has one to four stages.")
    if not 1.05 <= margin <= 2.5:
        raise CortexaError("The strength margin can be 1.05 to 2.5.")
    if not 0 <= payload <= 1e6:
        raise CortexaError("The cargo can be up to 1,000 t.")
    if not 0.6 * r <= nose <= 2.2 * r:
        raise CortexaError("The nose can be between 0.6 and 2.2 times as wide as the rocket.")
    problems: list[str] = []
    hints: list[str] = []
    strong = metal["mass"] * margin / 1.4
    fairing = 14.0 * 2 * math.pi * nose * (float(spec["nose_length"]) + nose) * 0.8 * strong
    stages: list[dict[str, Any]] = []
    z = 0.0
    above = payload + fairing
    made: list[dict[str, Any]] = []
    for i in range(len(given) - 1, -1, -1):  # from the top down, because each carries what stands on it
        g = given[i]
        e = engines.figures(g["engine"])
        n, prop = int(g["count"]), float(g["propellant_kg"])
        if not 1 <= n <= MOST_ENGINES:
            raise CortexaError(f"A stage can have 1 to {MOST_ENGINES} engines.")
        if not 100 <= prop <= 6e6:
            raise CortexaError("A stage can hold 0.1 to 6,000 t of propellant.")
        fuel, feed = FUELS[e["fuel"]], FEEDS[e["feed"]]
        v, length = _tank(prop, fuel.density, r)
        # without a pump the tanks themselves must hold more than the pressure of the engine
        bar = max(feed.tank, e["pressure_bar"] * 1.35 if e["feed"] == "none" else 0)
        push = n * max(e["thrust_vac_n"], 1)
        dry = _body(prop, fuel, bar, v, r, above) * strong + n * e["mass_kg"]
        if e["unproven"] and e["unproven"] not in hints:
            hints.append(e["unproven"])
        skirt = 0.55 * r
        wall = walls.wall(str(spec.get("metal") or "aluminium"), margin, r, length, bar - 1.0, fuel.density)
        if wall and wall["more_kg"] > 0.6 * 0.0371 * prop * strong:
            dry += wall["more_kg"] - 0.6 * 0.0371 * prop * strong  # so wide a tank needs a thicker wall than the weight of real stages allows for
            hints.append(f"The tank of stage {i + 1} is so wide that its wall must be {wall['skin_mm']:.1f} mm thick to hold the pressure. That makes the stage heavier than real ones of its size.")
        rings = arrange(n, e["exit_m"] / 2, r * (1.12 if i == 0 else 0.97))
        if rings is None:
            problems.append(f"The engines of stage {i + 1} do not fit under it. Make the rocket wider or the nozzles smaller.")
        made.append({"index": i, "engine": {**e, "name": g["engine"].get("name", "Engine")}, "count": n, "propellant_kg": prop, "dry_kg": dry, "tank_m": length, "skirt_m": skirt, "rings": rings or [(1, 0.0)],
                     "volume_m3": v, "thrust_vac_n": push, "thrust_sea_n": n * e["thrust_sea_n"], "isp_vac_s": e["isp_vac_s"], "carried_kg": above, "wall": wall})
        above += dry + prop
    made.reverse()
    z = made[0]["engine"]["length_m"] * 0.86
    for i, s in enumerate(made):
        s["base_m"] = z  # where its body begins
        z += s["skirt_m"] + s["tank_m"]
        s["top_m"] = z
        z += (made[i + 1]["engine"]["length_m"] * 0.95 + 0.15 * r) if i + 1 < len(made) else 0.0
        s["parts_m"] = z  # where it comes off
    flare = max(0.0, abs(nose - r)) * 1.1 + 0.25 * r
    stages = made
    boosters = _boosters(spec, stages[0], strong, problems) if spec.get("boosters") else None
    phases = _phases(stages, boosters, problems, r)
    height = z + flare + float(spec["nose_length"]) + 2.1 * nose
    lift = sum(p["dry_kg"] + p["propellant_kg"] for p in phases) + payload + fairing
    phases[-1]["dry_kg"] += fairing  # carried all the way: a little pessimistic
    total, speeds = lift, []
    for p in phases:
        speeds.append(p["isp_vac_s"] * G0 * math.log(total / (total - p["propellant_kg"])))
        total -= p["propellant_kg"] + p["dry_kg"]
    first = phases[0]
    ground = first["thrust_sea_n"] / (lift * G0)
    if ground < 1.03:
        hints.append(f"On Earth its engines push only {ground * 100:.0f}% of its weight: it would stay on the ground. It may still lift off from smaller worlds.")
    elif ground < 1.18:
        hints.append("It leaves the ground slowly and loses much to gravity. More thrust or less propellant helps.")
    lower = [stages[0]["engine"], *([boosters["engine"]] if boosters and boosters.get("engine") else [])]
    if any(not e["works_at_sea"] for e in lower):
        hints.append("The nozzles of the first stage are too wide for thick air. On Earth its jet would break away and shake the engine apart.")
        first["thrust_sea_n"] = min(first["thrust_sea_n"], 0.2 * first["thrust_vac_n"])
        ground = min(ground, first["thrust_sea_n"] / (lift * G0))
    slender = height / (2 * r)
    if slender > 24:
        problems.append(f"It is {slender:.0f} times as long as it is wide and would bend. Make it wider.")
    elif slender > 19:
        hints.append("It is very slender. Real rockets of that shape bend in the wind.")
    for i, s in enumerate(stages[1:], 1):
        push = s["thrust_vac_n"] / ((s["carried_kg"] + s["dry_kg"] + s["propellant_kg"]) * G0)
        s["push"] = push
        if push < 0.35:
            hints.append(f"Stage {i + 1} pushes with only {push:.2f} of its weight; it may fall back before it is fast enough.")
    return {
        "height_m": height, "diameter_m": 2 * r, "nose_m": 2 * nose, "liftoff_kg": lift, "fairing_kg": fairing, "payload_kg": payload,
        "speed_ms": sum(speeds), "speeds_ms": speeds, "thrust_to_weight": ground, "stages": stages, "boosters": boosters, "phases": phases,
        "flare_m": flare, "problems": problems, "hints": hints, "margin": margin, "metal": spec.get("metal"),
    }


def _boosters(spec: dict[str, Any], core: dict[str, Any], strong: float, problems: list[str]) -> dict[str, Any]:
    b = spec["boosters"]
    n, prop, r = int(b["count"]), float(b["propellant_kg"]), float(b["diameter"]) / 2
    if n not in (2, 3, 4, 6, 8):
        raise CortexaError("There can be 2, 3, 4, 6 or 8 boosters.")
    if not 0.15 <= r <= 8 or not 100 <= prop <= 6e6:
        raise CortexaError("That booster is outside what can be built here.")
    body = float(spec["diameter"]) / 2
    if (body + r) * math.sin(math.pi / n) < r * 1.02:
        problems.append("The boosters do not fit side by side around the rocket. Use fewer or thinner ones.")
    out: dict[str, Any] = {"count": n, "kind": b["kind"], "radius_m": r, "propellant_kg": prop}
    if b["kind"] == "solid":
        length = prop / SOLID["density"] / 0.86 / (math.pi * r * r)
        thrust = prop * SOLID["isp_vac_s"] * G0 / SOLID["burn_s"]
        out |= {"dry_kg": prop * SOLID["case"] * (0.6 + 0.4 * strong), "thrust_vac_n": thrust, "thrust_sea_n": thrust * SOLID["isp_sea_s"] / SOLID["isp_vac_s"],
                "isp_vac_s": SOLID["isp_vac_s"], "tank_m": length, "engine": None, "engines": 1, "rings": [(1, 0.0)],
                "exit_m": min(1.9 * r, 0.62 * math.sqrt(thrust / 1e6) + 0.15)}
    else:
        e = engines.figures(b["engine"])
        m = int(b["engines"])
        if not 1 <= m <= MOST_ENGINES:
            raise CortexaError(f"A booster can have 1 to {MOST_ENGINES} engines.")
        fuel, feed = FUELS[e["fuel"]], FEEDS[e["feed"]]
        v, length = _tank(prop, fuel.density, r)
        bar = max(feed.tank, e["pressure_bar"] * 1.35 if e["feed"] == "none" else 0)
        shell = _body(prop, fuel, bar, v, r, 0.0) * strong
        rings = arrange(m, e["exit_m"] / 2, r * 1.12)
        if rings is None:
            problems.append("The engines of the boosters do not fit under them.")
        out |= {"dry_kg": shell + m * e["mass_kg"], "thrust_vac_n": m * e["thrust_vac_n"], "thrust_sea_n": m * e["thrust_sea_n"], "isp_vac_s": e["isp_vac_s"],
                "tank_m": length, "engine": {**e, "name": b["engine"].get("name", "Engine")}, "engines": m, "rings": rings or [(1, 0.0)], "exit_m": e["exit_m"]}
    if out["tank_m"] > core["parts_m"] * 1.25 and out["tank_m"] > 4 * r:
        problems.append("The boosters are longer than the stage they are fixed to. Make them wider or load less.")
    if out["tank_m"] < r:
        problems.append("The boosters are wider than they are long. Make them thinner.")
    return out


def _phases(stages: list[dict[str, Any]], boosters: dict[str, Any] | None, problems: list[str], body: float) -> list[dict[str, Any]]:
    """What burns one after the other. Boosters and the stage between them burn together until the boosters are empty."""
    out = []
    for i, s in enumerate(stages):
        out.append({"dry_kg": s["dry_kg"], "propellant_kg": s["propellant_kg"], "thrust_vac_n": s["thrust_vac_n"], "isp_vac_s": s["isp_vac_s"],
                    "thrust_sea_n": s["thrust_sea_n"], "separates_at_m": s["parts_m"] if i + 1 < len(stages) else 0.0, "name": f"Stage {i + 1}",
                    "engines": s["count"], "engine": brief(s["engine"]), "wall": s["wall"]})
    if not boosters:
        return out
    core, n = out[0], boosters["count"]
    thrust, flow_b = n * boosters["thrust_vac_n"], n * boosters["thrust_vac_n"] / (boosters["isp_vac_s"] * G0)
    flow_c = core["thrust_vac_n"] / (core["isp_vac_s"] * G0)
    burn = n * boosters["propellant_kg"] / flow_b
    # the stage in the middle holds back so that something is left once it is alone, as real ones do
    low = max(0.5, min(1.0, 0.62 * core["propellant_kg"] / (flow_c * burn)))
    used = flow_c * burn * low
    if used > core["propellant_kg"] * 0.95:
        problems.append("The first stage runs dry before its boosters. Give it more propellant or fewer engines, or use smaller boosters.")
        used = core["propellant_kg"] * 0.95
    together = {
        "dry_kg": n * boosters["dry_kg"], "propellant_kg": n * boosters["propellant_kg"] + used, "thrust_vac_n": thrust + low * core["thrust_vac_n"], "held_back": low,
        "isp_vac_s": (thrust + low * core["thrust_vac_n"]) / ((flow_b + flow_c * low) * G0), "thrust_sea_n": n * boosters["thrust_sea_n"] + low * core["thrust_sea_n"],
        "separates_at_m": 0.0, "name": "Boosters", "drops": "boosters", "each": n, "ring_m": body + boosters["radius_m"] * 1.06, "wide_m": 2 * boosters["radius_m"], "pause_s": 0.0, "engines": n * boosters["engines"],
        "engine": brief(boosters["engine"]) if boosters["engine"] else None,
    }
    return [together, {**core, "propellant_kg": core["propellant_kg"] - used}, *out[1:]]


def brief(e: dict[str, Any]) -> dict[str, Any]:
    """What a flight needs to know about an engine: which it is and how far it is driven."""
    return {k: e[k] for k in ("key", "name", "fuel", "feed", "pressure_bar")}


def facts(spec: dict[str, Any], f: dict[str, Any]) -> dict[str, Any]:
    """What the rest of Cortexa needs to place it and fly it."""
    return {
        "mass_kg": f["liftoff_kg"], "core_m": f["diameter_m"], "payload_kg": f["payload_kg"], "diameter_m": max(f["diameter_m"], 0.8 * f["nose_m"]), "max_slope_deg": 2, "drag_factor": 1.1 + (0.35 if f["boosters"] else 0.0),
        "stages": f["phases"], "tall_m": f["height_m"], "strength": f["margin"], "metal": f["metal"], "own_works": 1,
        "fairing_kg": f["fairing_kg"],  # counted into the last stage above; a flight takes it out again and lets it go
        "nose_wide_m": f["nose_m"], "nose_long_m": float(spec["nose_length"]) + 1.05 * f["nose_m"],
        "nose_from_m": f["height_m"] - 2.1 * f["nose_m"] / 2 - float(spec["nose_length"]) - f["flare_m"],
    }
