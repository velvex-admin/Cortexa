"""Does a satellite serve? Commissioning, control, a way for the data, users, a licence: five shares whose product is its service (D-112)."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.ids import new_id, now_iso
from cortexa.fleet import days
from cortexa.fleet.yard import Yard
from cortexa.flight import decay
from cortexa.ground import coverage
from cortexa.ground.coverage import Orbit
from cortexa.ground.needs import ALL, CLEAR, FIRST_USE, HALF, LICENCE, LICENCE_TOLD, PURPOSES, SMALLEST
from cortexa.industry.register import register
from cortexa.registry.db import Tx

USUAL = {"purpose": "", "control": [], "data": [], "relays": [], "users": 0, "gb_day": 50.0, "rate_mbit_s": 300.0, "licence": "", "waits": False, "battery_h": 6.0}


def orbit_of(c: dict[str, Any]) -> Orbit:
    """The orbit of a craft as the fleet lists it. One that stands still gets its longitude from where it was left."""
    o, x = c["orbit"], c["path"][0]
    return Orbit(o["low_m"], o["high_m"], o["inclination_deg"], math.degrees(math.atan2(x[1], x[0])))


@lru_cache(maxsize=400)
def _contact(o: Orbit, stations: tuple[tuple[str, str, float, float, float], ...], relays: tuple[float, ...]) -> dict[str, Any]:
    return coverage.contact(o, [{"id": i, "name": n, "lat": la, "lon": lo, "mask": m} for i, n, la, lo, m in stations], list(relays))


def contact(o: Orbit, stations: list[dict[str, Any]], relays: list[float]) -> dict[str, Any]:
    return _contact(o, tuple((s["id"], s["name"], s["lat"], s["lon"], s.get("mask", 5.0)) for s in stations), tuple(relays))


def stations(own: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Every station that can be used: those of the networks and the owner's own antennas."""
    out = {s["id"]: s | {"network": n["name"]} for n in register().networks for s in n["stations"]}
    for a in own:
        out[a["id"]] = {"id": a["id"], "name": a["name"], "lat": a["lat"], "lon": a["lon"], "mask": 10.0, "basis": "entered", "network": "Your own antennas"}
    return out


class Service:
    """The arrangements for satellites. What is in orbit and what stands on the ground is handed in by the caller."""

    def __init__(self, yard: Yard) -> None:
        self.yard = yard

    # -- licences ------------------------------------------------------------------------------------------------------------------
    def licences(self, tx: Tx, craft: list[dict[str, Any]], plans: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
        day, out = days.now(tx), []
        for r in tx.rows("licence", order="day"):
            granted = r["day"] + sum(s["days"] for s in LICENCE)
            flying = [c for c in craft if plans.get(c["id"], {}).get("licence") == r["id"]]
            state, text = "granted", f"Granted on day {granted:.0f}."
            if day < granted:
                state, text = "asked", f"Asked for on day {r['day']:.0f}. The answer is to be expected on day {granted:.0f}."
            elif not flying and day > r["day"] + FIRST_USE:
                state, text = "lapsed", "Lapsed: no satellite used the frequencies within seven years of the filing."
            elif r["satellites"] > 1 and day > granted + HALF and len(flying) < r["satellites"] / 2:
                state, text = "cut", f"Cut to {len(flying)}: six years after the licence less than half of the {r['satellites']} satellites were in orbit."
            out.append({"id": r["id"], "name": r["name"], "purpose": r["purpose"], "satellites": r["satellites"], "day": r["day"], "granted_day": granted, "state": state, "text": text, "flying": len(flying),
                        "use_by": r["day"] + FIRST_USE, "half_by": granted + HALF if r["satellites"] > 1 else None, "all_by": granted + ALL if r["satellites"] > 1 else None})
        return out

    def apply(self, tx: Tx, project_id: str, *, name: str, purpose: str, satellites: int, size_m: float, height_km: float, steers: bool) -> str:
        """Ask for a licence for a system. What the rules exclude is refused at once, with the reason."""
        if purpose not in PURPOSES:
            raise CortexaError("Choose what the satellites are for.")
        if size_m < SMALLEST:
            raise CortexaError(f"It would be refused: a satellite of {size_m * 100:.0f} cm can hardly be tracked from the ground. For that reason the United States refused four satellites of Swarm in December 2017.")
        if height_km < 2000 and not steers and height_km > 600:
            raise CortexaError(f"It would be refused: from {height_km:,.0f} km a satellite without engines does not come down within {CLEAR:.0f} years. Go lower than 600 km, or give it engines.")
        id = new_id()
        tx.insert("licence", id=id, project_id=project_id, name=name.strip()[:80] or PURPOSES[purpose]["name"], purpose=purpose, satellites=satellites, day=days.now(tx), payload={"size_m": size_m, "height_km": height_km, "steers": steers}, created_at=now_iso())
        self.yard.begin(tx, kind="licence", title=f"Licence for {name.strip()[:80] or PURPOSES[purpose]['name']}", things=[], steps=LICENCE, project_id=project_id, told=LICENCE_TOLD, licence=id)
        return id

    # -- one satellite -------------------------------------------------------------------------------------------------------------
    @staticmethod
    def plans(tx: Tx) -> dict[str, dict[str, Any]]:
        return {r["craft"]: {**USUAL, **r["plan"]} for r in tx.rows("service")}

    def arrange(self, tx: Tx, craft: str, plan: dict[str, Any]) -> None:
        now = tx.get("service", craft)
        merged = {**USUAL, **(now["plan"] if now else {}), **plan}
        if merged["purpose"] and merged["purpose"] not in PURPOSES:
            raise CortexaError("Choose what the satellite is for.")
        begun = self._commissioning(tx, craft)
        if begun and now and merged["purpose"] != now["plan"].get("purpose"):
            raise CortexaError("Its commissioning has begun. The purpose of a satellite cannot be changed in orbit.")
        if now:
            tx.update("service", craft, plan=merged, updated_at=now_iso())
        else:
            tx.insert("service", craft=craft, plan=merged, updated_at=now_iso())

    def _commissioning(self, tx: Tx, craft: str) -> dict[str, Any] | None:
        return next((w for w in self.yard.works(tx, f"craft:{craft}") if w["kind"] == "commissioning"), None)

    def begin(self, tx: Tx, c: dict[str, Any], own: list[dict[str, Any]], relays: dict[str, float]) -> dict[str, Any]:
        """The first contact and what follows until it can work."""
        plan = self.plans(tx).get(c["id"], dict(USUAL))
        if not plan["purpose"]:
            raise CortexaError("Say first what the satellite is for.")
        if self._commissioning(tx, c["id"]):
            raise CortexaError("Its commissioning has already begun.")
        if self.lost(tx, c, plan):
            raise CortexaError(str(c.get("harmed") or "It is lost: nobody spoke to it before its battery was empty."))
        known = stations(own)
        chosen = [known[i] for i in plan["control"] if i in known]
        k = contact(orbit_of(c), chosen, [relays[i] for i in plan["relays"] if i in relays])
        if not k["share"]:
            raise CortexaError("None of your control stations can ever see it." if chosen else "Nobody can command it: it has no control station. Rent one, or build an antenna.")
        p = PURPOSES[plan["purpose"]]
        steps = [{"name": "First contact", "days": round((k["first_h"] or 0) / 24, 4), "basis": "calculated"}, *p["steps"]]
        w = self.yard.begin(tx, kind="commissioning", title=f"Commissioning of {c['name']}", things=[f"craft:{c['id']}"], steps=steps, project_id=c["project_id"], flight=c["flight"], told=p["told"])
        self.yard.happen(tx, f"craft:{c['id']}", "commissioning", "Commissioning begun", flight=c["flight"], work=w["id"])
        return w

    def lost(self, tx: Tx, c: dict[str, Any], plan: dict[str, Any]) -> bool:
        """One that waits for a command to open its panels dies when its battery is empty before anybody has spoken to it."""
        if c.get("harmed"):
            return True
        if not plan["waits"] or self._commissioning(tx, c["id"]):
            return False
        return days.now(tx) > float(c.get("day") or 0) + plan["battery_h"] / 24

    def judge(self, tx: Tx, c: dict[str, Any], own: list[dict[str, Any]], relays: dict[str, float], licences: list[dict[str, Any]], plans: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """The five needs of one satellite, each with its share, and the service that is left."""
        day, plan = days.now(tx), plans.get(c["id"], dict(USUAL))
        o, known = orbit_of(c), stations(own)
        p = PURPOSES.get(plan["purpose"])
        rows: list[dict[str, Any]] = []

        def row(id: str, name: str, share: float, text: str) -> None:
            rows.append({"id": id, "name": name, "share": round(max(0.0, min(1.0, share)), 4), "text": text})

        dead = self.lost(tx, c, plan)
        w = self._commissioning(tx, c["id"])
        if dead:
            row("commissioning", "Commissioning", 0, str(c["harmed"]) if c.get("harmed") else f"Lost. It waited for the command to open its panels, and its battery was empty after {plan['battery_h']:g} hours.")
        elif w is None:
            row("commissioning", "Commissioning", 0, "Not begun. It flies, but nobody has spoken to it." + (f" It waits for a command to open its panels; its battery lasts {plan['battery_h']:g} hours." if plan["waits"] else ""))
        elif w["last"] > day:
            row("commissioning", "Commissioning", 0, f"Under way until day {math.ceil(w['last'])}.")
        else:
            row("commissioning", "Commissioning", 1, f"Finished on day {math.ceil(w['last'])}.")
        far = [relays[i] for i in plan["relays"] if i in relays]
        control = [known[i] for i in plan["control"] if i in known]
        k = contact(o, control, far) if control or far else None
        if k is None:
            row("control", "Control", 0, "No control station. Nobody can command it, turn it, or move it out of the way.")
        else:
            enough = 1.0 if o.still and k["share"] or k["share"] > 0.9 else min(1.0, k["passes_day"] / 2)
            row("control", "Control", enough, f"Seen {'all the time' if o.still and k['share'] else f'''{k['passes_day']:g} times a day'''}{'' if o.still else f'''; the longest silence is {k['longest_quiet_h']:g} hours'''}." + (" Two passes a day are taken as enough." if not o.still else ""))
        data = [known[i] for i in plan["data"] if i in known]
        d = contact(o, data, far) if data or far else None
        if d is None:
            row("data", "A way for the data", 0, "No station receives what it measures or carries.")
        elif p and p["live"]:
            row("data", "A way for the data", d["share"], f"For {d['share']:.0%} of the time a gateway{' or a relay' if far else ''} is in view. Only then can it carry a word between two people.")
        else:
            minutes = d["share"] * 1440
            can = minutes * 60 * plan["rate_mbit_s"] / 8 / 1000
            share = 1.0 if not plan["gb_day"] else min(1.0, can / plan["gb_day"])
            row("data", "A way for the data", share, f"{minutes:,.0f} minutes a day carry up to {can:,.0f} GB; it makes {plan['gb_day']:g} GB a day.")
        who = p["users"] if p else "users"
        row("users", "Users", 1.0 if plan["users"] > 0 else 0.0, f"{plan['users']:,.0f} {who}." if plan["users"] else f"No {who}. The satellite works for nobody, as those of the American MUOS did for years: their telephones came late.")
        mine = next((x for x in licences if x["id"] == plan["licence"]), None)
        good = mine is not None and mine["state"] in ("granted", "cut") and (not p or mine["purpose"] == plan["purpose"])
        row("licence", "Licence", float(good), "None. It may not send." if mine is None else mine["text"] if mine["purpose"] == plan["purpose"] else "The licence is for another purpose.")
        whole = math.prod(r["share"] for r in rows)
        state = "lost" if dead else "serving" if whole > 0 else "commissioning" if w and w["last"] > day else "idle"
        near = coverage.sees(o, 40.0, 0.0) if p and p["live"] else None
        return {"id": c["id"], "name": c["name"], "flight": c["flight"], "orbit": c["orbit"], "project_id": c["project_id"], "purpose": plan["purpose"], "plan": plan, "needs": rows, "service": round(whole, 4), "state": state,
                "contact": k, "data_contact": d, "user_minutes_day": round(near * 1440) if near is not None else None, "stays": decay.words(c["stays"]) if c.get("stays") else None, "work": {"last": w["last"], "steps": w["payload"]["steps"], "first": w["first"], "told": w["payload"].get("told")} if w else None}


def relays_of(judged: list[dict[str, Any]], craft: list[dict[str, Any]]) -> dict[str, float]:
    """The owner's own relay satellites that stand still and are in service, with their longitudes."""
    by = {c["id"]: orbit_of(c) for c in craft}
    return {j["id"]: by[j["id"]].lon_deg for j in judged if j["purpose"] == "relay" and by[j["id"]].still and all(n["share"] for n in j["needs"] if n["id"] in ("commissioning", "control", "licence"))}


def find(craft: list[dict[str, Any]], id: str) -> dict[str, Any]:
    c = next((x for x in craft if x["id"] == id), None)
    if c is None:
        raise NotFound("That satellite is not in orbit around the Earth.")
    return c


__all__ = ["Service", "decay", "find", "orbit_of", "relays_of", "stations"]
