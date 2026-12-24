"""Trying things out before trusting them: engine burns, squeezed tanks, and what they and every flight teach (D-73).

How likely something fails is a rule of this game, not a prediction: an untried engine driven near its limit fails often,
every good burn makes it a little safer, and every failure removes its cause. The thrust and the times are calculated.
"""

from __future__ import annotations

import json
import random
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.jsonio import digest
from cortexa.experiments import records
from cortexa.registry import projects
from cortexa.registry.db import Database, Tx
from cortexa.registry.store import BlobStore
from cortexa.rocketry import engines, rockets

LUCK = random.SystemRandom()
WHY = {
    "none": ["A weld in the chamber wall opened", "The injector let too much fuel to one side and burnt through"],
    "simple": ["A turbine blade came off", "The flame flickered, then shook the chamber apart", "A bearing of the pump ran dry"],
    "strong": ["The oxygen pump caught fire", "The preburner ran too hot and melted its turbine", "The flame howled and shook the chamber apart", "A seal between the pumps gave way"],
}
BODY_WHY = ["A weld between two tank rings opened", "The wall buckled under the load from above", "The joint between the stages tore"]
ASSUMED = ["Thrust and times follow from the engine's own figures.", "One good burn teaches a little; a failure teaches more, because its cause is then removed."]
LIMITS = ["How likely a failure is, is a rule of this game (illustrative), not a prediction for a real engine."]


def body_key(f: dict[str, Any], spec: dict[str, Any]) -> str:
    """A tank test speaks only for this very body."""
    return digest({"metal": spec["metal"], "margin": round(spec["margin"], 3), "wide": round(spec["diameter"], 3),
                   "tanks": [round(s["tank_m"], 2) for s in f["stages"]]})[:16]


def history(tx: Tx) -> dict[str, dict[str, float]]:
    """What has been seen of every engine and every body so far: good burns and failures, on the stand and in flight."""
    out: dict[str, dict[str, float]] = {}

    def add(key: str, good: float, bad: float, flight: bool) -> None:
        h = out.setdefault(key, {"good": 0.0, "bad": 0.0, "flights": 0.0})
        h["good"] += good
        h["bad"] += bad
        h["flights"] += flight

    for e in tx.sql("SELECT kind, metrics FROM experiment WHERE kind IN ('trial', 'launch')"):
        m = e["metrics"] if isinstance(e["metrics"], dict) else json.loads(e["metrics"])
        for k, (good, bad) in (m.get("learned") or {}).items():
            add(k, good, bad, e["kind"] == "launch")
    return out


def engine_risk(seen: dict[str, dict[str, float]], e: dict[str, Any]) -> float:
    h = seen.get(e["key"], {"good": 0, "bad": 0})
    ready = any(engines.key(r) == e["key"] for r in engines.READY)
    return engines.risk(e["untried"], h["good"] + (25 if ready else 0), h["bad"])


def body_risk(seen: dict[str, dict[str, float]], key: str, start: float) -> float:
    h = seen.get(key, {"good": 0, "bad": 0})
    return max(0.0004, start * 0.02, start * 0.3 ** h["good"] * 0.4 ** h["bad"])


def chances(tx: Tx, spec: dict[str, Any], f: dict[str, Any]) -> dict[str, Any]:
    """How much is known about a rocket of this design, and how likely it is to get through a flight unharmed."""
    seen = history(tx)
    rows, whole = [], 1.0
    solid = f["boosters"] and not f["boosters"]["engine"]
    lots = [(s["engine"], s["count"], f"Stage {i + 1}") for i, s in enumerate(f["stages"])]
    if f["boosters"] and not solid:
        lots.append((f["boosters"]["engine"], f["boosters"]["engines"] * f["boosters"]["count"], "Boosters"))
    for e, n, where in lots:
        p = engine_risk(seen, e)
        h = seen.get(e["key"], {"good": 0, "bad": 0})
        # one engine of many may stop without the flight being lost; a tenth of failures tears the stage apart
        fatal = p if n == 1 else p * 0.1 + (p * 0.5 if n < 4 else 0)
        whole *= (1 - fatal) ** n
        rows.append({"what": "engine", "where": where, "name": e["name"], "key": e["key"], "count": n, "risk": p, "good": h["good"], "bad": h["bad"],
                     "ready": any(engines.key(r) == e["key"] for r in engines.READY), "engine": {k: e[k] for k in ("fuel", "feed", "pressure_bar", "throat_m", "nozzle", "name")}})
    k = body_key(f, spec)
    p = body_risk(seen, k, f["breaks"])
    h = seen.get(k, {"good": 0, "bad": 0})
    rows.append({"what": "body", "where": "The whole rocket", "name": "Tanks and joints", "key": k, "count": 1, "risk": p, "good": h["good"], "bad": h["bad"], "ready": False})
    whole *= 1 - p
    if solid:
        whole *= (1 - 0.004) ** f["boosters"]["count"]
    return {"rows": rows, "flight": whole, "body_key": k}


def draw(tx: Tx, facts: dict[str, Any]) -> dict[str, Any] | None:
    """What goes wrong on this one flight, if anything does. Drawn once, then written into the record."""
    seen = history(tx)
    if LUCK.random() < body_risk(seen, facts.get("body_key", ""), facts.get("breaks", 0.0)):
        return {"kind": "breakup", "stage": 0, "share": 0.0, "why": LUCK.choice(BODY_WHY)}
    for i, s in enumerate(facts["stages"]):
        e = s.get("engine")
        n = int(s.get("engines", 1))
        p = 0.004 if not e else engine_risk(seen, e)
        for _ in range(n):
            if LUCK.random() < p:
                torn = LUCK.random() < (0.1 if e else 0.6)
                return {"kind": "explosion" if torn else "engine_out", "stage": i, "share": round(LUCK.uniform(0.03, 0.97), 3),
                        "why": LUCK.choice(WHY[e["feed"]]) if e else "The casing of a booster burnt through"}
    return None


def learned(facts: dict[str, Any], mishap: dict[str, Any] | None) -> dict[str, list[float]]:
    """What a flight tells about the engines and the body it used."""
    out: dict[str, list[float]] = {}
    last = len(facts["stages"]) if not mishap or mishap["kind"] == "engine_out" else mishap["stage"] + 1
    for i, s in enumerate(facts["stages"][:last]):
        if e := s.get("engine"):
            bad = 1.0 if mishap and mishap["stage"] == i and mishap["kind"] != "breakup" else 0.0
            old = out.get(e["key"], [0.0, 0.0])
            out[e["key"]] = [old[0] + 1.0 - bad, old[1] + bad]
    if k := facts.get("body_key"):
        out[k] = [0.0, 1.0] if mishap and mishap["kind"] == "breakup" else [1.0, 0.0]
    return out


class Trials:
    def __init__(self, db: Database, store: BlobStore) -> None:
        self.db, self.store = db, store

    # -- the owner's own engines ----------------------------------------------------------------------------
    def shelf(self) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            seen = history(tx)
            own = projects.get_setting(tx, "engines", [])
        out = []
        for e in [*({**r, "ready": True} for r in engines.READY), *({**o, "ready": False} for o in own)]:
            f = engines.figures(e)
            h = seen.get(f["key"], {"good": 0, "bad": 0})
            out.append({"id": e["id"], "name": e["name"], "ready": e["ready"], **f, "good": h["good"], "bad": h["bad"], "risk": engine_risk(seen, f)})
        return out

    def keep(self, name: str, spec: dict[str, Any], id: str | None) -> dict[str, Any]:
        name = name.strip()[:60]
        if not name:
            raise CortexaError("An engine needs a name.")
        e = engines.clean(spec)
        with self.db.begin() as tx:
            own = projects.get_setting(tx, "engines", [])
            if id and any(o["id"] == id for o in own):
                own = [{"id": id, "name": name, **e} if o["id"] == id else o for o in own]
            else:
                id = f"own-{digest([name, e, len(own)])[:10]}"
                own.append({"id": id, "name": name, **e})
            projects.set_setting(tx, "engines", own)
        return {"id": id, "name": name, **e}

    def drop(self, id: str) -> None:
        with self.db.begin() as tx:
            projects.set_setting(tx, "engines", [o for o in projects.get_setting(tx, "engines", []) if o["id"] != id])

    # -- on the stand ----------------------------------------------------------------------------------------
    def burn(self, *, project_id: str, name: str, spec: dict[str, Any], seconds: float) -> dict[str, Any]:
        e = engines.figures(spec)
        seconds = min(max(seconds, 10.0), 600.0)
        with self.db.begin() as tx:
            tx.need("project", project_id)
            seen = history(tx)
            before = engine_risk(seen, e)
            fails = LUCK.random() < before
            stop = round(LUCK.uniform(0.02, 0.98) * seconds, 1) if fails else seconds
            why = LUCK.choice(WHY[e["feed"]]) if fails else ""
            air = e["works_at_sea"]
            learnt = {e["key"]: [0.0, 1.0] if fails else [1.0, 0.0]}
            h = seen.get(e["key"], {"good": 0.0, "bad": 0.0})
            seen[e["key"]] = {"good": h["good"] + learnt[e["key"]][0], "bad": h["bad"] + learnt[e["key"]][1], "flights": 0}
            after = engine_risk(seen, e)
            thrust, isp = (e["thrust_sea_n"], e["isp_sea_s"]) if air else (e["thrust_vac_n"], e["isp_vac_s"])
            summary = (f"{why} after {stop:.0f} s of {seconds:.0f}. The cause is known now and will not come back" if fails
                       else f"Burnt for the full {seconds:.0f} s")
            return records.create(
                tx, project_id=project_id, kind="trial", title=f"{name} on the stand", lock={"engine": {**e, "name": name}},
                setup={"what": "engine", "seconds": seconds, "where": "at sea level" if air else "in a vacuum chamber"}, execution={"solver": "Cortexa trials"},
                metrics={"headline": {"burnt_s": stop, "thrust": thrust, "isp": isp, "risk_before": before, "risk": after}, "learned": learnt,
                         "failed_at": stop if fails else None},
                outcome="exceeds_limit" if fails else "within_limits", summary=summary, fidelity="L0", evidence="E0", assumptions=ASSUMED, limits=LIMITS,
                event=("engine.tried", {"engine": name}))

    def squeeze(self, *, project_id: str, name: str, spec: dict[str, Any]) -> dict[str, Any]:
        """Load the empty body with water and press until it carries what the flight will ask of it."""
        f = rockets.work_out(spec)
        with self.db.begin() as tx:
            tx.need("project", project_id)
            seen = history(tx)
            k = body_key(f, spec)
            before = body_risk(seen, k, f["breaks"])
            fails = LUCK.random() < before
            why = LUCK.choice(BODY_WHY) if fails else ""
            reached = round(LUCK.uniform(0.72, 0.99), 2) if fails else 1.0
            h = seen.get(k, {"good": 0.0, "bad": 0.0})
            seen[k] = {"good": h["good"] + (not fails), "bad": h["bad"] + fails, "flights": 0}
            after = body_risk(seen, k, f["breaks"])
            return records.create(
                tx, project_id=project_id, kind="trial", title=f"{name}, tanks under load", lock={"body": {"key": k, "metal": spec["metal"], "margin": spec["margin"]}},
                setup={"what": "body", "margin": spec["margin"], "metal": spec["metal"]}, execution={"solver": "Cortexa trials"},
                metrics={"headline": {"load_reached": reached, "risk_before": before, "risk": after}, "learned": {k: [0.0, 1.0] if fails else [1.0, 0.0]}, "failed_at": reached if fails else None},
                outcome="exceeds_limit" if fails else "within_limits",
                summary=f"{why} at {reached * 100:.0f}% of the load. That joint is stronger now" if fails else "Carried the full load of a flight",
                fidelity="L0", evidence="E0", assumptions=["The load is that of the hardest moment of a flight, times the strength margin."], limits=LIMITS,
                event=("body.tried", {"rocket": name}))
