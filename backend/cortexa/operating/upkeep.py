"""A base that grows, gathers dust, wears out and is repaired (D-125).

Everything here ends as a factor for each day on the quantities on which faults act as well: what a source gives, what a battery holds, what a machine wins
back. So the one net and the books of energy and mass stay what they were.

Nothing fails by chance. The danger of each unit is added up hour by hour from its published time between failures; when the sum reaches the limit that a
fixed rule gave this very unit, it fails (D-108, D-109).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from math import log
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.core.fixed import share
from cortexa.operating import landings

CLEAN, FULL = 0.10, 0.48  # share of sunlight that a radiator takes in, clean and wholly covered
CREEL = "Creel, Coping with Dust for Extraterrestrial Exploration (2017): radiators of the Apollo rovers took in 0.07 of the sunlight when clean, 0.35 to 0.45 with dust"
WALK, DRIVE, STILL = 0.004, 0.002, 0.0001  # share of a surface that a walk, a drive and a quiet day cover. Assumptions
WIPES = {"brush": 0.5, "shield": 0.95}  # share of the dust that a cleaning takes away. A brush did little for Apollo
LIFE = json.loads(Path(__file__).with_name("wear.json").read_text())
# name, what it acts on, share that is lost while it stands still, kg, hours between failures, hours of repair, factor. Estimates: nothing published could be read
OWN: dict[str, tuple[tuple[str, str, float, float, float, float, float], ...]] = {
    "power": (("Converter", "gain", 0.25, 25.0, 60000.0, 4.0, 1.3), ("String of cells of the battery", "capacity", 0.20, 60.0, 90000.0, 3.0, 1.2)),
    "plant": (("Pump", "output", 1.0, 30.0, 20000.0, 4.0, 1.5), ("Stack of cells", "output", 0.35, 20.0, 40000.0, 5.0, 1.3)),
    "rover": (("String of cells of the battery", "capacity", 0.25, 30.0, 90000.0, 6.0, 1.5),),
}
# what a system does, and the share that is lost while one unit stands still. The air is cleaned twice over, as on the space station
ACTS = {"water": ("water_back", 1.0), "oxygen": ("oxygen_back", 1.0), "breath": ("co2", 0.5), "climate": ("plate", 0.5)}
FIRST = {"co2": 0, "gain": 1, "capacity": 2, "plate": 3, "oxygen_back": 4, "water_back": 5, "output": 6}  # what is repaired first
IDLE = 0.1  # wear of a machine that stands still, against one at work. An assumption
COPPER = 2.8e-8  # ohm m, of aluminium for its low mass


@dataclass(slots=True)
class Upkeep:
    here: np.ndarray  # are people there, day by day?
    stands: dict[str, np.ndarray]  # is the part in place?
    dirt: dict[str, np.ndarray]  # share of sunlight that its radiator takes in
    laid: dict[tuple[str, str], np.ndarray]  # factor on a quantity, day by day
    log: list[dict[str, Any]] = field(default_factory=list)
    failures: list[dict[str, Any]] = field(default_factory=list)
    spares: np.ndarray | None = None
    hours: np.ndarray | None = None  # of repair, each day
    landings: list[int] = field(default_factory=list)
    lost: dict[str, float] = field(default_factory=dict)  # share of a source that stays in its cable
    heavy: list[str] = field(default_factory=list)  # parts that nothing there can move


def present(v: dict[str, Any], days: int) -> np.ndarray:
    d = np.arange(days)
    if not v.get("people"):
        return np.zeros(days, bool)
    if v["stays"] == "always":
        return d >= v["first_crew"]
    return (d >= v["first_crew"]) & ((d - v["first_crew"]) % max(v["again"], 1) < v["each"])


def cable(v: dict[str, Any], how: dict[str, Any], watt: float) -> float:
    """Share of the power that stays in the cable from a power station to the centre."""
    if watt <= 0 or how["away"] <= 0:
        return 0.0
    return min(watt * COPPER * 2 * how["away"] / (how["cross"] * 1e-6) / v["volts"] ** 2, 1.0)


def weighs(p: dict[str, Any]) -> float:
    return float(p["values"]["mass"] if p["kind"] == "rover" else p["how"].get("weighs") or 0.0)


def course(plan: dict[str, Any], day: float, watts: dict[str, float]) -> Upkeep:
    """The whole time, day by day. `day`: seconds. `watts`: mean power of each source, for its cable."""
    v, days, parts = plan["values"], plan["days"], plan["parts"]
    seed = str((plan.get("nature") or {}).get("seed") or "drawing")
    here, hours = present(v, days), day / 3600
    up = Upkeep(here, {}, {}, {}, spares=np.zeros(days), hours=np.zeros(days))
    said = up.log.append
    loads = max(v["cargo_kg"], 1.0)

    # -- what lands, and when it stands -------------------------------------------------------------------------------------------------
    touch: dict[int, int] = {}
    for p in parts:
        when, mass = int(p["how"].get("arrives") or 0), weighs(p) * p["count"]
        flights = int(np.ceil(mass / loads)) if mass else 0
        single = weighs(p)
        if when and p["kind"] not in ("relay",):
            touch[when] = touch.get(when, 0) + max(flights, 1)
            moves = 1 if single <= v["moves_kg"] or p["kind"] == "rover" else 0
            if not moves:
                up.heavy.append(p["name"])
            ready = when + (int(np.ceil(flights * v["set_up"])) if p["kind"] != "rover" else 1)
            stands = np.arange(days) >= ready if moves else np.zeros(days, bool)
            said({"day": when, "text": f"{p['name']}: {'lands' if flights <= 1 else f'comes with {flights} landings'}." + ("" if moves else f" It weighs {single:,.0f} kg, and nothing there moves more than {v['moves_kg']:,.0f} kg: it stays on its lander."), "level": "" if moves else "bad"})
            if moves and ready < days:
                said({"day": ready, "text": f"{p['name']}: in place and at work.", "level": ""})
        else:
            stands = np.ones(days, bool)
        up.stands[p["id"]] = stands
    for s in plan["supplies"]:
        kilos = sum(float(s[k]) for k in ("oxygen", "water", "food", "air")) + v["spares_each"]
        touch[s["day"]] = touch.get(s["day"], 0) + max(int(np.ceil(kilos / loads)), 1)
    for d in np.nonzero(np.diff(np.r_[False, here]))[0]:
        said({"day": int(d), "text": "People arrive." if here[d] else "The people leave.", "level": ""})
        if here[d] and d > 0:
            touch[int(d)] = touch.get(int(d), 0) + 1
    up.landings = sorted(d for d, n in touch.items() for _ in range(n) if d < days)

    # -- dust ---------------------------------------------------------------------------------------------------------------------------
    walks = sum(p["how"]["walks"] for p in parts if p["kind"] == "suit") / 7
    drives = sum(1 / max(p["values"]["every"], 1) for p in parts if p["kind"] == "rover")
    moon = v["body"] == "moon"
    one = landings.covers(v["landed_kg"], v["apart"], v["pad"]) if moon else 0.0
    lies, cover = 0.0, np.zeros(days)
    for d in range(days):
        lies = 1 - (1 - lies) * (1 - STILL - WALK * walks * here[d] - DRIVE * drives) * (1 - one) ** touch.get(d, 0)
        if v["wiped"] and d and d % max(int(v["wiped"]), 1) == 0 and (here[d] or v["wipe"] == "shield"):
            lies *= 1 - WIPES[v["wipe"]]
        cover[d] = lies
    for p in parts:
        up.dirt[p["id"]] = CLEAN + (FULL - CLEAN) * cover
        if moon and p["values"].get("source") == "solar":
            up.laid[(p["id"], "gain")] = 1 - cover

    # -- cables -------------------------------------------------------------------------------------------------------------------------
    for p in parts:
        if p["kind"] == "power":
            up.lost[p["id"]] = cable(v, p["how"], watts.get(p["id"], 0.0))
            up.laid[(p["id"], "gain")] = up.laid.get((p["id"], "gain"), np.ones(days)) * (1 - up.lost[p["id"]])

    # -- what stands there --------------------------------------------------------------------------------------------------------------
    for p in parts:
        for acts in ("gain", "capacity", "use", "heater", "leak", "output", "plate", "air"):
            if not up.stands[p["id"]].all():
                up.laid[(p["id"], acts)] = up.laid.get((p["id"], acts), np.ones(days)) * up.stands[p["id"]]

    # -- wear and repair ------------------------------------------------------------------------------------------------------------------
    units = []
    for p in parts:
        list_ = [(name, *ACTS[s], kg, mtbf, repair, k) for s, name, kg, mtbf, repair, k in LIFE["units"] if ACTS[s][0] not in ("water_back", "oxygen_back") or p["values"].get(ACTS[s][0])] if p["kind"] == "habitat" else OWN.get(p["kind"], ())
        for n in range(int(p["count"]) if p["kind"] != "suit" else 0):
            for name, acts, loses, kg, mtbf, repair, k in list_:
                units.append({"part": p["id"], "of": p["name"], "name": name, "acts": acts, "loses": loses / p["count"], "kg": kg, "rate": hours * k / mtbf, "repair": repair, "sum": 0.0, "times": 0,
                              "id": f"{p['id']}/{n}/{name}", "living": p["kind"] == "habitat"})
    for u in units:
        u["limit"] = -log(share(seed, "fails", u["id"], 0))
    down: list[dict[str, Any]] = []
    left, budget = float(v["spares_kg"]), v["repair_h"] / 7
    bring = {s["day"] for s in plan["supplies"]}
    for d in range(days):
        if d in bring:
            left += v["spares_each"]
        for u in units:
            if not up.stands[u["part"]][d] or u.get("down"):
                continue
            u["sum"] += u["rate"] * (1.0 if here[d] or not u["living"] else IDLE)
            if u["sum"] >= u["limit"]:
                u["down"] = True
                f = {"day": d, "part": u["part"], "of": u["of"], "name": u["name"], "acts": u["acts"], "kg": u["kg"], "hours": u["repair"], "left": u["repair"], "loses": u["loses"], "back": None, "why": "", "unit": u, "spare": False}
                down.append(f)
                up.failures.append(f)
        work = budget if here[d] else budget * 0.2 if v["robot"] == "yes" else 0.0  # machines alone are taken to be five times slower
        for f in sorted(down, key=lambda f: (FIRST[f["acts"]], f["day"])):
            if not f["spare"]:
                if left < f["kg"]:
                    f["why"] = "no spare part"
                    continue
                left, f["spare"] = left - f["kg"], True
            f["why"] = "" if work > 0 else "nobody there" if not here[d] else "no hours left"
            took = min(work, f["left"])
            f["left"], work = f["left"] - took, work - took
            up.hours[d] += took
            if f["left"] <= 1e-9:
                f["back"] = d
                u = f["unit"]
                u["down"], u["sum"], u["times"] = False, 0.0, u["times"] + 1
                u["limit"] = -log(share(seed, "fails", u["id"], u["times"]))
        for f in down:
            if f["back"] is None or f["back"] == d and f["day"] < d:
                key = (f["part"], f["acts"])
                y = up.laid.setdefault(key, np.ones(days)).copy()
                y[d] *= 1 - min(f["loses"], 1.0)
                up.laid[key] = y
        down = [f for f in down if f["back"] is None]
        up.spares[d] = left
    for f in up.failures:
        f.pop("unit")
    return up


# -- what NASA asks of its base (Moon Base, volume 2 of the Human Exploration Architecture, 17 December 2026) --------------------------------------
MEASURES = "https://www.nasa.gov/wp-content/uploads/2026/10/hsmd-400-12172026-volume-02-moon-base.pdf"


def spares(days: float, sure: float) -> tuple[float, int]:
    """kg and number of spare units so that the life support of the space station does not run out of any of them, with this certainty."""
    from math import exp

    rate = [24 * days * u[5] / u[3] for u in LIFE["units"]]
    kg, n = [u[2] for u in LIFE["units"]], [0] * len(rate)
    last = [exp(-x) for x in rate]
    holds = last[:]
    whole = sum(log(x) for x in holds)
    while whole < log(sure):
        i = max(range(len(n)), key=lambda i: (log(holds[i] + last[i] * rate[i] / (n[i] + 1)) - log(holds[i])) / kg[i])
        n[i] += 1
        last[i] *= rate[i] / n[i]
        whole -= log(holds[i])
        holds[i] += last[i]
        whole += log(holds[i])
    return sum(a * b for a, b in zip(n, kg, strict=True)), sum(n)
