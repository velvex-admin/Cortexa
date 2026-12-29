"""Single things with a serial number: where each one is, what it waits for, and what has happened to it (D-107).

Three sources: the real things of the freeze (register), those of the owner's own (table `thing`), and pads and stations (register).
The state is worked out from the seed, the events and the work up to the day that is asked for. What belongs to a flight that was set
aside does not count.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.ids import new_id, now_iso
from cortexa.fleet import days
from cortexa.industry.register import register
from cortexa.registry import projects
from cortexa.registry.db import Database, Tx

KINDS = {
    "article": ("Built inventions", "Built invention"),
    "booster": ("Boosters", "Booster"), "ship": ("Ships of Starship", "Ship"), "capsule": ("Capsules", "Capsule"), "fairing": ("Halves of fairings", "Fairing half"),
    "recovery_ship": ("Recovery ships", "Recovery ship"), "landing_zone": ("Landing places", "Landing place"), "pad": ("Launch pads", "Launch pad"), "station": ("Stations", "Station"),
}
STATES = {
    "ready": "Ready", "between": "Between two flights", "new": "Not flown yet", "in_use": "In use", "other": "Used for something else", "retired": "Retired", "busy": "Busy",
    "lost": "Lost", "expended": "Used up", "building": "Being built", "damaged": "Damaged, being rebuilt", "closed": "Out of use",
}
FLIES = {"ready", "between", "new"}
# The least number of days from a landing to the next lift-off that has ever been shown. No thing of the freeze is taken as ready earlier.
SHOWN = {("falcon-9", "sea"): 20.5, ("falcon-9", "land"): 9.15, ("new-glenn", "sea"): 157.0, ("crew-dragon", ""): 137.0, ("cargo-dragon", ""): 164.0}
PAD_STATE = {"operating": "ready", "tested": "ready", "development": "building", "paused": "closed", "planned": "building"}


def landed_on(where: str) -> str:
    return "land" if where.startswith("LZ") else "tower" if where == "tower" else "sea"


def least(t: dict[str, Any]) -> float | None:
    """Days from the last landing of a real thing until it can leave again, at the least. None: nobody has shown it."""
    kind = {"falcon-heavy": "falcon-9"}.get(t["type"], t["type"])
    return SHOWN.get((kind, landed_on(t.get("landed", "")) if t["kind"] == "booster" else ""))


def real() -> dict[str, dict[str, Any]]:
    """The things of the freeze, each as its seed."""
    r, out = register(), {}
    for x in r.things.values():
        t = {"id": f"real:{x['id']}", "origin": "real", "kind": x["kind"], "type": x["type"], "serial": x["serial"], "name": x["name"], "place": x["place"], "state": x["state"],
             "flights": x.get("flights"), "note": x["note"], "source": x["source"], "last": x.get("last"), "landed": x.get("landed"), "day": 0.0} | {k: x[k] for k in ("task", "role") if x.get(k)}
        if x["state"] == "between" and x.get("last"):
            wait = least(x)
            t["free"] = None if wait is None else max(0.0, math.ceil(days.since(x["last"]) + wait))
        out[t["id"]] = t
    for e in r.entries.values():
        if e.get("type") == "launch_site":
            for p in e.get("pads", []):
                if p.get("status") == "ended" or "lat" not in p:
                    continue
                state = "damaged" if p["id"] == "lc-36" and p.get("status") == "paused" else PAD_STATE.get(p.get("status", ""), "closed")
                id = f"pad:{e['id']}.{p['id']}"
                out[id] = {"id": id, "origin": "real", "kind": "pad", "type": e["id"], "serial": p["id"].upper(), "name": p["name"], "place": e["id"], "state": state, "flights": None,
                           "note": p.get("note") or "", "source": e["sources"][0], "day": 0.0, "rockets": p.get("rockets", [])}
                if r_ := r.repairs.get(f"{e['id']}.{p['id']}"):
                    out[id] |= {"free": days.since(r_["until"]), "note": r_["said"], "source": r_["source"]}
        elif e["kind"] == "station" and e.get("status") == "operating" and "periapsis_km" in (e.get("orbit") or {}):
            id = f"station:{e['id']}"
            out[id] = {"id": id, "origin": "real", "kind": "station", "type": e["id"], "serial": e["name"], "name": e["name"], "place": e["id"], "state": "in_use", "flights": None, "note": e["now"], "source": e["sources"][0], "day": 0.0}
    return out


class Yard:
    def __init__(self, db: Database) -> None:
        self.db = db

    # -- what counts ---------------------------------------------------------------------------------------------------------------
    @staticmethod
    def _aside(tx: Tx) -> set[str]:
        return set(projects.get_setting(tx, "flights_aside", []))

    def seeds(self, tx: Tx) -> dict[str, dict[str, Any]]:
        out = real()
        aside = self._aside(tx)
        for x in tx.rows("thing", order="created_at"):
            if x["flight_id"] in aside:
                continue
            out[x["id"]] = {"id": x["id"], "origin": "own", "kind": x["kind"], "type": x["type"], "serial": x["serial"], "name": x["name"], "day": x["day"], "project_id": x["project_id"],
                            "place": None, "state": "new", "flights": 0, "note": "", "source": None} | {k: v for k, v in x["payload"].items() if k in ("place", "state", "note", "landed", "task", "role", "rockets", "type_name", "design")}
        return out

    def works(self, tx: Tx, thing: str | None = None) -> list[dict[str, Any]]:
        aside = self._aside(tx)
        return [w for w in tx.rows("work", order="first") if not w["withdrawn_at"] and w["flight_id"] not in aside and (thing is None or thing in w["things"])]

    # -- the state on a day --------------------------------------------------------------------------------------------------------
    def every(self, tx: Tx, day: float | None = None) -> dict[str, dict[str, Any]]:
        """Each thing as it stands on that day."""
        day = days.now(tx) if day is None else day
        aside, past, busy = self._aside(tx), defaultdict(list), defaultdict(list)
        for e in tx.sql("SELECT * FROM thing_event ORDER BY day, seq"):
            if e["flight_id"] not in aside:
                past[e["thing_id"]].append(e)
        for w in self.works(tx):
            for id in w["things"]:
                busy[id].append(w)
        out = {}
        for id, t in self.seeds(tx).items():
            if t["day"] <= day:
                out[id] = self._stand(dict(t), past[id], busy[id], day)
        return out

    @staticmethod
    def _stand(t: dict[str, Any], past: list[dict[str, Any]], busy: list[dict[str, Any]], day: float) -> dict[str, Any]:
        free, seen = t.pop("free", 0.0), False
        for e in past:
            if e["day"] > day:
                continue
            p = e["payload"]
            seen = True
            t |= {k: p[k] for k in ("state", "place", "landed", "note", "craft") if k in p}
            if p.get("flown"):
                t["flights"] = (t["flights"] or 0) + 1
                t["last_day"] = e["day"]
                if t["kind"] == "pad" and t["state"] == "building":  # who starts from it takes it as finished
                    t["state"], free = "ready", 0.0
        t["free_day"] = None if free is None else free if not seen else 0.0
        for w in busy:
            if w["last"] > day and (t["free_day"] is None or w["last"] > t["free_day"]):
                t["free_day"] = w["last"]
            if w["first"] <= day < w["last"]:
                t["work"] = {"id": w["id"], "title": w["title"], "first": w["first"], "last": w["last"], "step": step_on(w, day)}
                if t["state"] in FLIES:
                    t["state"] = "busy"
        if t["state"] == "damaged" and t["free_day"] is not None and t["free_day"] <= day:  # rebuilt by then
            t["state"] = "ready"
        if t["state"] in ("lost", "expended", "retired", "building", "closed", "other"):
            t["free_day"] = None
        if t["state"] not in FLIES and t["free_day"] is not None and t["free_day"] <= day:
            t["free_day"] = None  # it is away, as a capsule at a station is, and nobody has said for how long
        t["ready"] = t["state"] in FLIES and t["free_day"] is not None and t["free_day"] <= day
        t["state_name"] = STATES[t["state"]]
        return t

    def one(self, tx: Tx, id: str, day: float | None = None) -> dict[str, Any]:
        t = self.every(tx, day).get(id)
        if t is None:
            raise NotFound("That thing is not known.")
        return t

    def history(self, tx: Tx, id: str) -> list[dict[str, Any]]:
        aside = self._aside(tx)
        rows = [e for e in tx.rows("thing_event", order="seq", thing_id=id) if e["flight_id"] not in aside]
        out = [{"day": e["day"], "kind": e["kind"], "text": e["payload"].get("text", ""), "flight": e["flight_id"]} for e in rows]
        out += [{"day": w["first"], "kind": "work", "text": w["title"], "last": w["last"], "flight": w["flight_id"], "steps": w["payload"].get("steps", [])} for w in self.works(tx, id)]
        return sorted(out, key=lambda x: x["day"])

    # -- what happens --------------------------------------------------------------------------------------------------------------
    def happen(self, tx: Tx, id: str, kind: str, text: str, *, day: float | None = None, flight: str | None = None, work: str | None = None, **change: Any) -> None:
        tx.insert("thing_event", thing_id=id, day=days.now(tx) if day is None else day, kind=kind, flight_id=flight, work_id=work, payload={"text": text, **change}, created_at=now_iso())

    def make(self, tx: Tx, *, kind: str, type: str, name: str = "", serial: str = "", project_id: str | None = None, flight: str | None = None, day: float | None = None, built: dict[str, Any] | None = None, **payload: Any) -> str:
        """A new thing of the owner's own. Its serial number goes on from those of its type."""
        if not serial:
            mine = tx.rows("thing", type=type, kind=kind)
            serial = f"{payload.get('mark') or 'C'}{len(mine) + 1:03d}"
        id = new_id()
        tx.insert("thing", id=id, project_id=project_id, kind=kind, type=type, serial=serial, name=name or serial, day=days.now(tx) if day is None else day, flight_id=flight, payload=payload, built=built or {}, created_at=now_iso())
        return id

    def begin(self, tx: Tx, *, kind: str, title: str, things: list[str], steps: list[dict[str, Any]], first: float | None = None, project_id: str | None = None, flight: str | None = None, sure: bool = False, **payload: Any) -> dict[str, Any]:
        """Work that takes days. `steps`: name, days, basis. The things it names are busy until it ends. `sure`: it has been checked before that they are free."""
        first = days.now(tx) if first is None else first
        last = round(first + sum(float(s["days"]) for s in steps), 4)  # as fine as the count of days itself, or it would never quite end
        known = self.seeds(tx)
        for id in things:
            if id not in known and not id.startswith("craft:"):  # what flights have left in orbit is worked out from the flights
                raise NotFound("That thing is not known.")
            for w in [] if sure else self.works(tx, id):
                if w["first"] < last and first < w["last"]:
                    raise CortexaError(f"{known[id]['name'] if id in known else 'It'} is busy until day {math.ceil(w['last'])}: {w['title'].lower()}.")
        id_ = new_id()
        tx.insert("work", id=id_, project_id=project_id, kind=kind, title=title, first=first, last=last, things=things, flight_id=flight, payload={"steps": steps, **payload}, created_at=now_iso())
        return {"id": id_, "first": first, "last": last}

    # -- days ----------------------------------------------------------------------------------------------------------------------
    def ahead(self, tx: Tx) -> list[dict[str, Any]]:
        """What comes next, the nearest first: the end of a work, or a real thing that can leave again."""
        day = days.now(tx)
        out = [{"day": w["last"], "text": f"{w['title']}: finished", "work": w["id"]} for w in self.works(tx) if w["last"] > day]
        out += [{"day": w["first"], "text": f"{w['title']}: begins", "work": w["id"]} for w in self.works(tx) if w["first"] > day]
        seen = {id for w in self.works(tx) for id in w["things"]}
        out += [{"day": t["free_day"], "text": f"{t['name']} is rebuilt" if t["kind"] == "pad" else f"{t['name']} can fly again at the earliest", "thing": t["id"]} for t in self.every(tx).values() if t["origin"] == "real" and t["id"] not in seen and t["free_day"] and t["free_day"] > day]
        return sorted(out, key=lambda x: x["day"])

    def go(self, tx: Tx, to: float | None = None) -> dict[str, Any]:
        """On to a day, or to the next event."""
        if to is None:
            coming = self.ahead(tx)
            if not coming:
                raise CortexaError("Nothing is waiting. Choose a day.")
            to = coming[0]["day"]
        before = days.now(tx)
        return {"before": before, "day": days.go(tx, to)}


def step_on(w: dict[str, Any], day: float) -> str:
    """Which step of a work is under way on that day."""
    t = w["first"]
    for s in w["payload"].get("steps", []):
        t += float(s["days"])
        if day < t:
            return str(s["name"])
    return w["title"]
