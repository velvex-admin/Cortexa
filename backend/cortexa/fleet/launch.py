"""Which single things a flight uses, whether they are free on that day, and what becomes of them (D-111)."""

from __future__ import annotations

import math
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.fleet import days, flows
from cortexa.fleet.yard import Yard
from cortexa.registry.db import Tx

COAST = {"ksc": "florida", "ccsfs": "florida", "vandenberg": "california", "starbase": "texas"}
NAMES = {"florida": "Florida", "california": "California", "texas": "Texas"}
CATCHES = {"florida": "real:asog", "california": "real:ocisly"}
FAIRINGS = {"florida": "ccsfs", "california": "vandenberg"}
CAPSULES = ("crew-dragon", "cargo-dragon")


class Busy(CortexaError):
    """Something is not free yet. `day`: when it is."""

    def __init__(self, message: str, day: float | None) -> None:
        super().__init__(message, kind="busy", **({"day": day} if day is not None else {}))


def needs(rocket: dict[str, Any], back: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """The boosters a rocket is made of: every stage that can come back, whether it does or not."""
    entry, out = rocket.get("entry"), []
    coming = {int(b["stage"]): b for b in back or []}
    if entry:
        for r in entry.get("return") or []:
            s = entry["stages"][r["stage"]]
            role = ("core" if s["role"] == "core" else "side") if entry["id"] == "falcon-heavy" else ""
            out.append({"stage": r["stage"], "name": s["name"], "count": int(s.get("count") or 1), "type": entry["id"], "type_name": entry["name"], "role": role, "to": (coming.get(r["stage"]) or {}).get("to"), "by": r["by"]})
    else:
        stages = rocket["facts"].get("stages") or []
        for i, b in sorted(coming.items()):
            out.append({"stage": i, "name": stages[i].get("name") or f"Stage {i + 1}", "count": int(stages[i].get("each") or 1), "type": f"design:{rocket.get('asset') or rocket['version']}", "type_name": rocket["name"], "role": "", "to": b["to"], "by": b.get("by", "legs")})
    return out


def region(place: str | None) -> str | None:
    return COAST.get(place or "")


def pool(every: dict[str, dict[str, Any]], need: dict[str, Any], coast: str | None) -> list[dict[str, Any]]:
    """The boosters of this kind, those that can fly now first, then the one that is free the soonest."""
    mine = [t for t in every.values() if t["kind"] == "booster" and t["type"] == need["type"] and (t.get("role") or "") == need["role"] and t["state"] not in ("lost", "expended", "retired")]
    for t in mine:
        t["here"] = coast is None or region(t["place"]) in (None, coast)
    return sorted(mine, key=lambda t: (not t["here"], not t["ready"], t["free_day"] if t["free_day"] is not None else 1e9, t["flights"] or 0))


def fresh(tx: Tx, type: str, day: float) -> float:
    """From which day on a new booster can be had. Falcon: the factory made six in 2026. Of the others the time is not published and not counted."""
    if not type.startswith("falcon"):
        return day
    made = sum(1 for t in tx.rows("thing", kind="booster") if t["type"].startswith("falcon"))
    return max(day, made * flows.NEW_FALCON)


def offer(yard: Yard, tx: Tx, rocket: dict[str, Any], back: list[dict[str, Any]] | None, place: str | None, pad: str | None, craft: list[dict[str, Any]], crew: bool) -> dict[str, Any]:
    """Everything the form needs: the boosters to choose from, the pad, the ship, the capsule."""
    day, every, coast = days.now(tx), yard.every(tx), region(place)
    out: dict[str, Any] = {"day": day, "boosters": [], "coast": NAMES.get(coast or "")}
    for need in needs(rocket, back):
        rows = pool(every, need, coast)
        out["boosters"].append({**need, "new_day": fresh(tx, need["type"], day), "things": [brief(t) | {"inspection": flows.inspection(t["flights"] or 0, crew)[0] if t["flights"] else None, "beyond": (t["flights"] or 0) >= flows.LEADER} for t in rows]})
    out["pad"] = brief(every[f"pad:{place}.{pad}"]) if f"pad:{place}.{pad}" in every else None
    ship = CATCHES.get(coast or "") if any(b["to"] == "sea" and b["type"].startswith("falcon") for b in out["boosters"]) else None
    out["ship"] = brief(every[ship]) if ship else None
    kind = capsule_of(craft)
    out["capsules"] = [brief(t) for t in capsules(every, kind)] if kind else []
    return out


def brief(t: dict[str, Any]) -> dict[str, Any]:
    return {k: t.get(k) for k in ("id", "name", "serial", "flights", "state", "state_name", "ready", "free_day", "place", "here", "origin")} | ({"work": t["work"]["step"]} if t.get("work") else {})


def capsule_of(craft: list[dict[str, Any]]) -> str | None:
    return next((k for c in craft for k in CAPSULES if str(c.get("model") or c.get("register") or "").split(".")[0] == k and not c.get("completion")), None)


def capsules(every: dict[str, dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    mine = [t for t in every.values() if t["kind"] == "capsule" and t["type"] == kind and t["state"] not in ("lost", "retired")]
    return sorted(mine, key=lambda t: (not t["ready"], t["free_day"] if t["free_day"] is not None else 1e9, t["flights"] or 0))


def soon(day: float | None) -> str:
    return "It is not known when it will be." if day is None else f"It is free on day {math.ceil(day * 10) / 10:g}."


def choose(yard: Yard, tx: Tx, rocket: dict[str, Any], back: list[dict[str, Any]] | None, place: str | None, pad: str | None, craft: list[dict[str, Any]], wanted: dict[str, Any], reserved: set[str] = frozenset()) -> dict[str, Any]:  # type: ignore[assignment]
    """The things this flight takes. What the owner has not chosen is chosen here: what has waited the longest. Refused if something is not free."""
    day, every, coast = days.now(tx), yard.every(tx), region(place)
    out: dict[str, Any] = {"boosters": [], "pad": None, "ship": None, "capsule": None}
    p = every.get(f"pad:{place}.{pad}")
    if p:
        if p["id"] in reserved:
            raise Busy(f"{p['name']} is taken by a flight that is being calculated. Wait until it is done.", None)
        if p["state"] in ("damaged", "busy") or p["free_day"] and p["free_day"] > day:
            raise Busy(f"{p['name']} is not free{': it is being made ready after the last launch.' if p.get('work') else '. ' + p['note']} {soon(p['free_day'])}", p["free_day"])
        out["pad"] = p["id"]
    taken = set(reserved)
    for need in needs(rocket, back):
        asked = [x for x in (wanted.get("boosters") or {}).get(str(need["stage"])) or [] if x]
        ids: list[str] = []
        for n in range(need["count"]):
            rows = [t for t in pool(every, need, coast) if t["id"] not in taken]
            new = fresh(tx, need["type"], day)
            want = asked[n] if n < len(asked) else None
            if want is None:
                ready = [t for t in rows if t["ready"] and t["here"]]
                want = ready[0]["id"] if ready else "new"
                if want == "new" and new > day:
                    soonest = min([t["free_day"] for t in rows if t["here"] and t["free_day"] is not None] + [new])
                    raise Busy(f"No booster for {need['type_name']} is ready{f' in {NAMES[coast]}' if coast in NAMES else ''}. The next is free on day {math.ceil(soonest * 10) / 10:g}.", soonest)
            if want == "new":
                if new > day:
                    raise Busy(f"A new booster is not there yet: the factory finished six in 2026, one every {flows.NEW_FALCON:.0f} days. The next comes on day {new:g}.", new)
                ids.append("new")
                continue
            t = next((t for t in rows if t["id"] == want), None)
            if t is None:
                raise CortexaError("That booster does not belong to this rocket, or it is chosen twice.")
            if not t["here"]:
                raise CortexaError(f"{t['name']} stands in {NAMES.get(region(t['place']) or '', 'another place')}. Cortexa does not move boosters between the coasts; how many days that takes is not published.")
            if not t["ready"]:
                raise Busy(f"{t['name']} is not ready{': ' + t['work']['step'].lower() if t.get('work') else ''}. {soon(t['free_day'])}", t["free_day"])
            taken.add(want)
            ids.append(want)
        out["boosters"].append({**need, "ids": ids})
    if any(b["to"] == "sea" and b["type"].startswith("falcon") for b in out["boosters"]) and (id := CATCHES.get(coast or "")):
        s = every[id]
        if s["free_day"] and s["free_day"] > day:
            raise Busy(f"The landing ship {s['name']} is still at sea with the last booster. {soon(s['free_day'])}", s["free_day"])
        out["ship"] = id
    if kind := capsule_of(craft):
        rows = capsules(every, kind)
        want = wanted.get("capsule")
        t = next((t for t in rows if t["id"] == want), None) if want else rows[0] if rows else None
        if want and t is None:
            raise CortexaError("That capsule does not belong to this ship.")
        if t is not None:
            if not t["ready"]:
                raise Busy(f"No capsule is ready. {t['name']} is the next. {soon(t['free_day'])}" if not want else f"{t['name']} is not ready. {soon(t['free_day'])}", t["free_day"])
            out["capsule"] = t["id"]
    return out


def fairing_flies(rocket: dict[str, Any], under: bool, coast: str | None) -> bool:
    return bool(under and (rocket.get("entry") or {}).get("id") in ("falcon-9", "falcon-heavy") and coast in FAIRINGS)


def leave(yard: Yard, tx: Tx, flight: str, things: dict[str, Any], f: dict[str, Any], *, day: float, who: str, place: str | None, project_id: str | None, crew: bool, own_days: dict[str, float] | None = None, under: bool = False) -> None:
    """Write what the flight did to each of its things, and begin the work that follows."""
    aim = "" if f["ok"] else ", which did not reach its aim"
    if pad := things.get("pad"):
        yard.happen(tx, pad, "flown", f"Lift-off of {who}{aim}", day=day, flight=flight, flown=True)
        if least := flows.PADS.get(pad.split(".")[-1]):
            yard.begin(tx, sure=True, kind="pad", title="The pad is made ready again", things=[pad], steps=[{"name": "Checked and made ready", "days": least[0], "basis": "published"}], first=day, flight=flight, told=least[1])
    home = {(int(d["part"]), int(d.get("which") or 0)): d["home"] for d in (f.get("climb") or {}).get("dropped") or [] if d.get("home")}
    coast = region(place)
    at_sea = False
    for b in things.get("boosters") or []:
        for n, id in enumerate(b["ids"]):
            if id == "new":
                id = yard.make(tx, kind="booster", type=b["type"], project_id=project_id, flight=flight, day=day, place=place, state="new", role=b["role"], type_name=b["type_name"], mark="C", note="Built for you after the day of the freeze.")
            h = home.get((b["stage"], n))
            if h is None:
                why = "used up: it fell back after its burn" if not b["to"] else "lost on its way back" if f["ok"] else "lost with the flight"
                yard.happen(tx, id, "flown", f"Flight of {who}{aim}; {why}", day=day, flight=flight, flown=True, state="lost" if b["to"] else "expended", place=None)
                continue
            landed = "tower" if b["by"] == "tower" else "sea" if h["to"] == "sea" else "land"
            where = {"tower": "caught by the tower", "sea": "landed on a ship", "land": f"landed: {h.get('place') or 'on land'}"}[landed]
            yard.happen(tx, id, "flown", f"Flight of {who}{aim}; {where}", day=day, flight=flight, flown=True, state="between", place=place, landed={"sea": "ship", "tower": "tower", "land": "land"}[landed], used_kg=h.get("used_kg"))
            count = yard.one(tx, id, day)["flights"] or 1
            flow = flows.booster(b["type"], landed, count, crew, own_days)
            yard.begin(tx, sure=True, kind="return", title="From the landing to the next lift-off", things=[id], steps=flow["steps"], first=day, flight=flight, told=flow["told"], inspection=flow["class"], why=flow["why"])
            at_sea |= landed == "sea"
    if at_sea and (ship := things.get("ship")):
        least = flows.SHIPS[ship]
        yard.happen(tx, ship, "caught", f"A booster of {who} landed on it", day=day, flight=flight)
        yard.begin(tx, sure=True, kind="ship", title="To port with the booster, and out again", things=[ship], steps=[{"name": "At sea and in port", "days": least[0], "basis": "published"}], first=day, flight=flight, told=least[1])
    if under and f.get("ok"):
        every = yard.every(tx, day)
        mine = next((t for t in every.values() if t["origin"] == "own" and t["kind"] == "fairing" and t["ready"] and t["place"] == FAIRINGS[str(coast)]), None)
        id = mine["id"] if mine else yard.make(tx, kind="fairing", type="falcon-9", project_id=project_id, flight=flight, day=day, place=FAIRINGS[str(coast)], state="new", mark="F", name="", note="Both halves of a fairing. Cortexa keeps them as a pair.")
        yard.happen(tx, id, "flown", f"Flight of {who}; both halves lifted from the sea", day=day, flight=flight, flown=True, state="between")
        flow = flows.fairing()
        yard.begin(tx, sure=True, kind="fairing", title="From the sea to the next flight", things=[id], steps=flow["steps"], first=day, flight=flight, told=flow["told"])
    if id := things.get("capsule"):
        capsule(yard, tx, id, flight, f, day=day, who=who, start=True)


def capsule(yard: Yard, tx: Tx, id: str, flight: str, f: dict[str, Any], *, day: float, who: str, start: bool = False) -> None:
    """A capsule is in space, back in the sea, or lost."""
    kind = yard.one(tx, id, day)["type"]
    for i, (_, c) in enumerate((f.get("left") or {}).items()):
        if not any(str(p.get("model") or "").split(".")[0] == kind for p in c["parts"]):
            continue
        if c.get("ground") and c["world"] == "earth":
            over = day + max(0.0, float(f["stretches"][-1]["t"][-1])) / 86400 if f.get("stretches") else day
            yard.happen(tx, id, "flown", f"{'Flight' if start else 'Way home'} of {who}; back in the sea", day=day, flight=flight, flown=start, state="between", craft=None)
            flow = flows.capsule(kind)
            yard.begin(tx, sure=True, kind="return", title="From the sea to the next flight", things=[id], steps=[*([{"name": "In flight", "days": round(over - day, 3), "basis": "calculated"}] if over - day > 0.01 else []), *flow["steps"]], first=day, flight=flight, told=flow["told"])
        elif f["ok"]:
            yard.happen(tx, id, "flown", f"Flight of {who}; in space", day=day, flight=flight, flown=start, state="in_use", craft=f"{flight}.{i}")
        return
    yard.happen(tx, id, "flown", f"Flight of {who}, which did not reach its aim", day=day, flight=flight, flown=start, state="lost" if not f["ok"] else "between")
