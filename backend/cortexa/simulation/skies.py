"""What the owner has left round the Earth: how near other things come, what it owes, and what happens when it breaks up (D-109, D-116).

The danger is not thrown with dice. It is added up from day to day; when the sum reaches one whole hit, the most exposed craft is hit.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.fleet import days
from cortexa.flight.ascent import SPIN
from cortexa.orbit import breakup, cloud, risk, upper
from cortexa.registry import events, projects
from cortexa.registry.db import Database, Tx
from cortexa.simulation import stations
from cortexa.simulation.fleet import Fleet

HEIGHTS = np.arange(200e3, 2000e3, 25e3)
SPIN_ = np.array([0, 0, SPIN["earth"]])
LEAVE, OLD = 5.0, 25.0  # years: the rule of the FCC since 29 September 2024, and the older one of the United States
STORED = 50.0  # kg of propellant left aboard that can still burst the craft
STATION = 55.0  # m: half the width of the station with its panels
NEAR = 60.0  # how much denser the fragments lie on the way of their own craft than all round the Earth, until the planes have spread


@lru_cache(maxsize=64)
def fragments(kind: str, mass: float, stage: bool, count: float, state: tuple[float, ...]) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], np.ndarray]:
    """The pieces of one break-up, their orbits, and the days each stays."""
    p = breakup.pieces(count, 1.6 if kind == "explosion" else 1.71, mass, stage, kind == "collision")
    s = np.array(state)
    o = cloud.orbits(s[:3], s[3:] + np.cross(SPIN_, s[:3]), p["dv"])
    return p, o, cloud.stays(o["low"], o["high"], p["am"])


def alive(c: dict[str, Any], day: float) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray], np.ndarray]:
    p, o, left = fragments(c["kind"], float(c["mass"]), bool(c["stage"]), float(c["count"]), tuple(c["fixed"]))
    return p, o, p["stands_for"] * ((left > day - float(c["day"])) & (o["low"] > 100e3))


def thicker(clouds: list[dict[str, Any]], day: float) -> np.ndarray:
    """Fragments of the owner's own break-ups in each cubic kilometre, over the heights."""
    out = np.zeros(len(HEIGHTS))
    for c in clouds:
        _, o, w = alive(c, day)
        if w.sum() > 0:
            out += cloud.dense(o["low"], o["high"], w, HEIGHTS)
    return out


def around(low: float, high: float, clouds: list[dict[str, Any]], day: float, own: np.ndarray | None = None) -> tuple[float, float]:
    """What flies on such an orbit in each cubic kilometre: the usual, and what the owner has added."""
    h = np.linspace(low, high, 9)
    extra = own if own is not None else thicker(clouds, day)
    return float(risk.background(h / 1000).mean()), float(np.interp(h, HEIGHTS, extra).mean())


def adrift(low: float, high: float) -> float:
    """What cannot steer on such an orbit, in each cubic kilometre: only that can hit something, or has to be dodged by a station."""
    return float(risk.loose(np.linspace(low, high, 9) / 1000).mean())


class Skies:
    def __init__(self, db: Database, fleet: Fleet) -> None:
        self.db, self.fleet = db, fleet

    # -- what is there -----------------------------------------------------------------------------------------------------------------
    def _mine(self, project: str | None) -> list[dict[str, Any]]:
        return [c for c in self.fleet.listing(project) if c["body"] == "earth" and c.get("orbit")]

    def _row(self, c: dict[str, Any], clouds: list[dict[str, Any]], day: float, own: np.ndarray) -> dict[str, Any]:
        low, high = float(c["orbit"]["low_m"]), float(c["orbit"]["high_m"])
        usual, more = around(low, high, clouds, day, own)
        area, radius = risk.wide(c["parts"])
        loose = adrift(low, high)
        ratio = float(risk.background(np.array((low + high) / 2000), 0.01)) / max(float(risk.loose(np.array((low + high) / 2000))), 1e-30)
        dry, wet = sum(float(p["dry_kg"]) for p in c["parts"]), sum(float(p["propellant_kg"]) for p in c["parts"])
        since = float(c.get("day") or 0.0)
        for x in clouds:  # those that flew along with it are in its way from the first day
            _, o, w = alive(x, day)
            band = cloud.band(o)
            if w.sum() and band and day - float(x["day"]) < band and abs(float(np.median(o["tilt"])) - float(c["orbit"]["inclination_deg"])) < 1.0 and x["craft"].split(".")[0] == c["flight"]:
                more *= 1 + (NEAR - 1) * max(0.0, 1 - (day - float(x["day"])) / band)
        years = (day - since) / 365.25
        stays = c.get("stays") or {"days": 1e6, "least": True}
        return {"id": c["id"], "name": c["name"], "low_m": low, "high_m": high, "inclination_deg": c["orbit"]["inclination_deg"], "day": since, "dry_kg": round(dry), "propellant_kg": round(wet), "area_m2": round(area, 1),
                "moves": round(risk.moves(usual + more, radius + 0.5), 2), "moves_before": round(risk.moves(usual, radius + 0.5), 2), "hit_year": risk.hits(loose + more, area), "harm_year": risk.hits((loose + more) * max(ratio - 1, 0), area),
                "burst_year": risk.BURSTS if wet > STORED and years < risk.CALM else 0.0, "harmed": c.get("harmed"), "rules": self._rules(low, high, dry, wet, stays)}

    @staticmethod
    def _rules(low: float, high: float, dry: float, wet: float, stays: dict[str, Any]) -> list[dict[str, Any]]:
        years = float(stays["days"]) / 365.25
        out = []
        if low < 2000e3:
            state = "kept" if years <= LEAVE and not stays.get("least") else "late" if years <= OLD and not stays.get("least") else "broken"
            out.append({"id": "leave", "state": state, "text": f"It comes down by itself after {'more than ' if stays.get('least') else 'about '}{years:,.1f} years." if years < 90 else "It stays for a hundred years and more.", "rule": "FCC, for satellites launched after 29 September 2024: gone within 5 years after the end of the mission; before that 25 years"})
        out.append({"id": "empty", "state": "kept" if wet <= STORED else "broken", "text": "Its tanks are empty." if wet <= STORED else f"{wet:,.0f} kg of propellant are aboard. As long as they are, it can burst.", "rule": "US Government Orbital Debris Mitigation Standard Practices, 2019: stored energy is used up or let out at the end"})
        if low < 2000e3 and dry > 0:
            area = 0.07 * 60 * (dry / 0.45359237) ** 0.52 * 0.3048**2
            people = 14.5 * area / 1e6  # the mean of the whole Earth, sea and land
            out.append({"id": "ground", "state": "kept" if people <= 1e-4 else "broken", "text": f"If it comes down without control, one casualty is to be expected in {1 / max(people, 1e-12):,.0f} such cases; allowed is one in 10,000.", "rule": "NASA-STD-8719.14: casualty risk of a re-entry without control at most 1 in 10,000"})
        return out

    def view(self, project: str | None) -> dict[str, Any]:
        self.settle()
        mine = self._mine(project)
        with self.db.begin() as tx:
            day = days.now(tx)
            clouds = tx.rows("cloud", order="day")
            sums = projects.get_setting(tx, "sky_sums", {})
        own = thicker(clouds, day)
        rows = [self._row(c, clouds, day, own) for c in mine]
        others = []
        for id in stations.known():
            c = stations.craft(id)
            u, m = around(c["orbit"]["low_m"], c["orbit"]["high_m"], clouds, day, own)
            others.append({"name": c["parts"][0]["name"], "km": round((c["orbit"]["low_m"] + c["orbit"]["high_m"]) / 2000), "count": 1, "thicker": round(m / u, 4) if u else 0.0, "moves_before": round(risk.moves(adrift(c["orbit"]["low_m"], c["orbit"]["high_m"]), STATION), 1), "moves": round(risk.moves(adrift(c["orbit"]["low_m"], c["orbit"]["high_m"]) + m, STATION), 1), "crewed": True})
        for name, km, _, n, area in risk.SHELLS:
            _, m = around(km * 1000.0, km * 1000.0 + 1, clouds, day, own)
            u = risk.others(name, km)
            r = math.sqrt(area / math.pi) + 0.5
            acts = risk.ACTS["starlink" if name == "Starlink" else "agency"]
            others.append({"name": name, "km": km, "count": n, "thicker": round(m / u, 4) if u else 0.0, "moves_before": round(risk.moves(u, r, acts) * n), "moves": round(risk.moves(u + m, r, acts) * n), "crewed": False})
        return {"day": day, "craft": rows, "others": others, "sums": {k: float(sums.get(k, 0.0)) for k in ("hit", "harm", "burst")}, "clouds": [self._brief(c, day) for c in reversed(clouds)],
                "dense": {"km": (HEIGHTS / 1000).tolist(), "usual": risk.background(HEIGHTS / 1000).tolist(), "own": own.tolist()}, "sources": {"population": f"{risk.tracked()['source']}, {risk.tracked()['state'][:11]}; {risk.ESA}", "model": breakup.MODEL, "air": upper.STANDARD}}

    @staticmethod
    def _brief(c: dict[str, Any], day: float) -> dict[str, Any]:
        _, o, w = alive(c, day)
        return {"id": c["id"], "name": c["name"], "day": c["day"], "kind": c["kind"], "why": c["why"], "count": round(float(c["count"])), "left": round(float(w.sum())), "band_days": cloud.band(o)}

    # -- a break-up ----------------------------------------------------------------------------------------------------------------------
    def _craft(self, tx: Tx, id: str) -> dict[str, Any]:
        c = self.fleet.craft(tx, id)
        if c["craft"]["world"] != "earth" or not c["craft"].get("fixed"):
            raise CortexaError("Fragments are followed around the Earth only.")
        return c

    def what(self, id: str, kind: str, other_kg: float = 1.0, others: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """What would happen. Nothing is changed."""
        with self.db.begin() as tx:
            c = self._craft(tx, id)
            day = days.now(tx)
            clouds = tx.rows("cloud", order="day")
        self._able(c, kind)
        x = self._made(c, kind, other_kg)
        x["day"] = day
        p, o, w = alive(x, day)
        before, after = thicker(clouds, day), thicker([*clouds, x], day)
        same = []
        for m in others or self._mine(None):
            if m["id"] != id:
                u, a = around(m["orbit"]["low_m"], m["orbit"]["high_m"], clouds, day, before)
                _, b = around(m["orbit"]["low_m"], m["orbit"]["high_m"], clouds, day, after)
                _, r = risk.wide(m["parts"])
                same.append({"name": m["name"], "moves_before": round(risk.moves(u + a, r + 0.5), 2), "moves": round(risk.moves(u + b, r + 0.5), 2)})
        for s in stations.known():
            k = stations.craft(s)["orbit"]
            u, a = around(k["low_m"], k["high_m"], clouds, day, before)
            _, b = around(k["low_m"], k["high_m"], clouds, day, after)
            same.append({"name": stations.craft(s)["parts"][0]["name"], "thicker": round((u + b) / (u + a), 3), "moves_before": round(risk.moves(adrift(k["low_m"], k["high_m"]) + a, STATION), 1), "moves": round(risk.moves(adrift(k["low_m"], k["high_m"]) + b, STATION), 1)})
        for name, km, _, n, area in risk.SHELLS:
            _, a = around(km * 1000.0, km * 1000.0 + 1, clouds, day, before)
            u = risk.others(name, km)
            _, b = around(km * 1000.0, km * 1000.0 + 1, clouds, day, after)
            r, acts = math.sqrt(area / math.pi) + 0.5, risk.ACTS["starlink" if name == "Starlink" else "agency"]
            same.append({"name": name, "moves_before": round(risk.moves(u + a, r, acts) * n), "moves": round(risk.moves(u + b, r, acts) * n)})
        cm = breakup.sizes(kind, x["mass"])[2]["count"]
        t = cloud.told(p, o)
        pick = np.linspace(0, len(o["period"]) - 1, min(len(o["period"]), 400)).astype(int)
        pick = pick[(o["low"][pick] > 0) & (o["high"][pick] < 6000e3)]
        wet = sum(float(q["propellant_kg"]) for q in c["craft"]["parts"])
        gas = [{"m": m, "pa": round(3 * wet * 3.0e6 / (4 * math.pi * m**3) / 3, 4)} for m in (100, 1000, 10000)]  # the energy of the mixed propellant, spread through a ball
        return {"name": c["name"], "kind": kind, "whole": x["whole"], "sizes": breakup.sizes(kind, x["mass"]), **t, "near": [{"m": m, "hits": round(cm * 10 / (4 * math.pi * m * m), 5)} for m in (100, 1000, 10000)], "gas": gas if kind == "explosion" else [],
                "propellant_kg": round(wet), "others": same, "gabbard": {"period": np.round(o["period"][pick] / 60, 2).tolist(), "high": np.round(o["high"][pick] / 1000).tolist(), "low": np.round(o["low"][pick] / 1000).tolist()},
                "model": breakup.MODEL, "air": upper.STANDARD}

    @staticmethod
    def _able(c: dict[str, Any], kind: str) -> None:
        if kind == "explosion" and sum(float(p["propellant_kg"]) for p in c["craft"]["parts"]) <= STORED:
            raise CortexaError("Its tanks are empty: nothing aboard could burst it. Something can still strike it.")

    @staticmethod
    def _made(c: dict[str, Any], kind: str, other_kg: float) -> dict[str, Any]:
        parts = c["craft"]["parts"]
        dry = max(sum(float(p["dry_kg"]) for p in parts), 1.0)
        stage = any(str(p.get("look")) in ("stage", "service", "tank") or p.get("from_rocket") for p in parts) and dry > 1500
        if kind == "explosion":
            mass, count, whole = dry, breakup.explosion(breakup.SMALL), True
        else:
            whole = breakup.shatters(other_kg, dry, risk.CLOSING * 1000)
            mass = dry + other_kg if whole else other_kg * risk.CLOSING**2
            count = breakup.collision(breakup.SMALL, mass)
        return {"craft": c["id"], "name": c["name"], "kind": kind, "mass": round(mass, 1), "stage": int(stage), "count": round(count, 1), "fixed": [float(v) for v in c["craft"]["fixed"]], "whole": whole}

    def happen(self, tx: Tx, id: str, project: str, kind: str, why: str, other_kg: float = 1.0, day: float | None = None) -> str:
        """It breaks up. That cannot be taken back."""
        c = self._craft(tx, id)
        self._able(c, kind)
        x = self._made(c, kind, other_kg)
        if id in projects.get_setting(tx, "fleet_retired", []):
            raise CortexaError("That craft is no longer there.")
        whole = x.pop("whole")
        cloud_id = new_id()
        tx.insert("cloud", id=cloud_id, project_id=project, day=days.now(tx) if day is None else day, why=why, created_at=now_iso(), **x)
        if whole:
            projects.set_setting(tx, "fleet_retired", [*projects.get_setting(tx, "fleet_retired", []), id])
        else:
            self._harm(tx, id, "Struck by a fragment; it no longer answers.")
        events.record(tx, "orbit.broken", project_id=project, name=x["name"], count=round(x["count"]), why=why)
        return cloud_id

    @staticmethod
    def _harm(tx: Tx, id: str, text: str) -> None:
        projects.set_setting(tx, "fleet_harmed", {**projects.get_setting(tx, "fleet_harmed", {}), id: text})

    # -- the sums ------------------------------------------------------------------------------------------------------------------------
    def settle(self) -> list[str]:
        """Adds up the danger of the days that have passed, and lets happen what has reached one whole."""
        with self.db.begin() as tx:
            now, sums = days.now(tx), dict(projects.get_setting(tx, "sky_sums", {}))
            clouds = tx.rows("cloud", order="day")
        last = float(sums.get("day", 0.0))
        if now <= last:
            return []
        told: list[str] = []
        mine = self._mine(None)
        with self.db.begin() as tx:
            own = thicker(clouds, last)
            rows = [(c, self._row(c, clouds, last, own)) for c in mine]
            gone: set[str] = set()  # nothing happens twice to one craft on the same day
            for key, field in (("hit", "hit_year"), ("harm", "harm_year"), ("burst", "burst_year")):
                part = [(c, r, float(r[field]) * max(now - max(last, float(r["day"])), 0.0) / 365.25) for c, r in rows if not (key == "harm" and r["harmed"])]
                total = float(sums.get(key, 0.0)) + sum(x for *_, x in part)
                part = [x for x in part if x[2] > 0 and x[0]["id"] not in gone]
                if total >= 1 and part:
                    c, r, _ = max(part, key=lambda x: x[2])
                    gone.add(c["id"])
                    if key == "harm":
                        self._harm(tx, c["id"], "Struck by a fragment of one to ten centimetres; it no longer answers.")
                        events.record(tx, "orbit.harmed", project_id=c["project_id"], name=c["name"])
                    else:
                        self.happen(tx, c["id"], c["project_id"], "collision" if key == "hit" else "explosion", "Struck by a fragment longer than ten centimetres" if key == "hit" else "It burst: propellant had been left aboard", 1.0, now)
                    told.append(c["name"])
                    total -= 1
                sums[key] = total
            sums["day"] = now
            projects.set_setting(tx, "sky_sums", sums)
        return told

    # -- the picture ---------------------------------------------------------------------------------------------------------------------
    def places(self, id: str, days_after: float) -> dict[str, Any]:
        """Where up to 1,500 fragments of a cloud are so long after the break-up, along the axes of the Earth. Their planes drift; after weeks only their orbits are known, not their places."""
        with self.db.begin() as tx:
            c = tx.need("cloud", id)
        return self.spread(c, days_after)

    @staticmethod
    def spread(c: dict[str, Any], days_after: float) -> dict[str, Any]:
        p, o, left = fragments(c["kind"], float(c["mass"]), bool(c["stage"]), float(c["count"]), tuple(c["fixed"]))
        s = np.array(c["fixed"], float)
        ok = np.flatnonzero((left > days_after) & (o["low"] > 120e3) & (o["high"] < 30000e3))[:1500]
        r, v = s[:3], s[3:] + np.cross(SPIN_, s[:3]) + p["dv"][ok]
        t = days_after * 86400.0
        a, e = o["a"][ok], o["e"][ok]
        h = np.cross(np.broadcast_to(r, v.shape), v)
        hn = h / np.linalg.norm(h, axis=1)[:, None]
        size = float(np.linalg.norm(r))
        ev = np.cross(v, h) / cloud.GM - r / size
        en = ev / np.maximum(np.linalg.norm(ev, axis=1), 1e-12)[:, None]
        q = np.cross(hn, en)
        f0 = np.arctan2((r * q).sum(1), (r * en).sum(1))
        e0 = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(f0 / 2), np.sqrt(1 + e) * np.cos(f0 / 2))
        m = e0 - e * np.sin(e0) + np.sqrt(cloud.GM / a**3) * t
        big = m.copy()
        for _ in range(12):
            big = big - (big - e * np.sin(big) - m) / (1 - e * np.cos(big))
        x = a[:, None] * ((np.cos(big) - e)[:, None] * en + (np.sqrt(1 - e * e) * np.sin(big))[:, None] * q)
        turn = np.radians(cloud.drift(a, e, o["tilt"][ok]) * days_after)  # of the plane, against the stars
        own = float(np.median(turn)) if len(turn) else 0.0  # the craft that broke stands still in this world; its fragments are shown beside where it would be
        ang = turn - own
        y = np.stack([x[:, 0] * np.cos(ang) - x[:, 1] * np.sin(ang), x[:, 0] * np.sin(ang) + x[:, 1] * np.cos(ang), x[:, 2]], 1)
        return {"places": np.round(y, -2).ravel().tolist(), "shown": len(ok), "count": round(float((p["stands_for"] * ((left > days_after) & (o["low"] > 120e3))).sum()))}
