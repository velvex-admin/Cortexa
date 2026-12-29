"""Takes a flight plan, looks up everything it names, has it calculated, and files the result as a permanent record (D-83)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from cortexa import __version__
from cortexa.astro import frozen
from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError
from cortexa.core.ids import now_iso
from cortexa.core.jsonio import digest
from cortexa.environment.provider import Environment
from cortexa.experiments import records
from cortexa.flight import gates
from cortexa.flight import plan as plans
from cortexa.flight.ascent import SHAPE, SPIN
from cortexa.flight.gravity import field
from cortexa.flight.landing import spot
from cortexa.flight.recover import KEYS
from cortexa.campaign import depot
from cortexa.campaign.objectives import score
from cortexa.faults import rule
from cortexa.faults import service as faults
from cortexa.faults import afar
from cortexa.faults.catalogue import CAUSES, applies
from cortexa.fleet import days, launch
from cortexa.fleet.yard import Yard
from cortexa.flight.voyage import EQUATOR, NAMES
from cortexa.flight import fit as fitting
from cortexa.flight import wind
from cortexa.gaps import ledger as completions
from cortexa.gaps.stages import filled
from cortexa.gaps.stages import read as open_rocket
from cortexa.industry.register import register
from cortexa.orbit import risk
from cortexa.registry import assets, projects
from cortexa.registry.db import Database, Tx
from cortexa.registry.store import BlobStore
from cortexa.simulation import skies, stations, verify
from cortexa.simulation.fleet import Fleet
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

LOW = {"earth": 12e3, "moon": 14e3, "mars": 25e3}  # no mountain reaches higher
CAUGHT = 20.0  # metres above the ground at which the tower holds a booster by its shoulders. Assumed
CLEAR = 60.0  # metres by which a path may dip under the map before it counts: maps are coarse
NEAR = 1500.0  # metres around the pad and the landing place within which the ground belongs to the site itself


def version_lock(tx: Tx, version_id: str) -> dict[str, Any]:
    v = tx.need("asset_version", version_id)
    a = tx.need("asset", v["asset_id"])
    return {"asset_id": a["id"], "version_id": v["id"], "name": a["name"], "number": v["number"],
            "manifest_hash": v["manifest_hash"]}


def evidence(tx: Tx, area: str) -> str:
    """E1 only while this area's checks have passed on this computer with this program version."""
    v = projects.get_setting(tx, "verification", {})
    good = v.get("program") == __version__ and v.get(area) is True
    return "E1" if good else "E0"


def overload(plan: dict[str, Any]) -> list[str]:
    """The makers know their rocket better than any calculation from outside estimates."""
    rocket = plan.get("rocket") or {}
    e = rocket.get("entry")
    figures = (e or {}).get("figures", {})
    most = ((figures.get("payload_leo_reused_kg") if rocket.get("back") else None) or figures.get("payload_leo_kg") or {}).get("value")
    if not most or rocket.get("ship") or plan.get("resume") or (plan.get("pad") or {}).get("world") != "earth":
        return []
    load = sum(float(c.get("dry_kg") or 0) + float(c.get("propellant_kg") or 0) for c in plan.get("craft") or []) or float(plan.get("payload_kg") or 0)
    if load <= 1.01 * most:
        return []
    return [f"{e['name']} carries {load:,.0f} kg here. Its makers state at most {most:,.0f} kg to a low orbit. The calculation allows more, because figures of its stages are outside estimates and nothing is held back; the published limit is the better guide."]


REBUILT = 240.0  # days: the pad of New Glenn, destroyed on 28 May 2026, is to be used again in January 2027
HARMED = 8.3  # kPa (1.2 psi), at which doors and frames break in


def bare(plan: dict[str, Any]) -> dict[str, Any]:
    """The plan without what was hidden in the rocket or the craft: that stays hidden until it is found. A failure that the owner chose stays in it."""
    secret = plan.get("secret") or []
    return {k: {x: y for x, y in v.items() if x != "made" or "made" not in secret} if k == "rocket" else v for k, v in plan.items() if k != "secret" and not (k == "ill" and "ill" in secret)}


def register_rocket(lock: dict[str, Any]) -> dict[str, Any]:
    return {"entry": register().entries.get(lock["vehicle"].get("register") or "")}


class Flights:
    def __init__(self, db: Database, store: BlobStore, jobs: Supervisor, astro: Astronomy, environment: Environment, fleet: Fleet, yard: Yard, datasets: Path) -> None:
        self.db, self.store, self.jobs, self.astro, self.environment, self.fleet, self.yard, self.datasets = db, store, jobs, astro, environment, fleet, yard, datasets
        self.inquiries = faults.Inquiries(yard)
        self._reserved: dict[str, set[str]] = {}  # things that belong to flights still being calculated
        jobs.register("flight", Kind(python_worker("flight"), timeout=1200, needs_mb=450, finish=self._finish))
        jobs.register("reference", Kind(python_worker("flight"), timeout=1200, needs_mb=300, finish=self._checked))

    # -- asking for one ----------------------------------------------------------------------------------------------------
    def fly(self, *, project_id: str, plan: dict[str, Any], et: float | None = None, parent_id: str | None = None, mission_id: str | None = None) -> str:
        """`plan` names things (a rocket of the register, a pad, a craft in orbit); here they are looked up and written out in full."""
        if missing := plans.lacking(plan.get("steps") or []):
            raise CortexaError(missing)
        above = self.fleet.listing(project_id)[:8]
        with self.db.begin() as tx:
            tx.need("project", project_id)
            full, lock, uses = self._look_up(tx, plan)
            day = days.now(tx)
            trial = bool(plan.get("trial"))
            hidden = None
            cause = (plan.get("rocket") or {}).get("cause")
            rocket = (full.get("rocket") or {}) | ({"asset": lock["vehicle"]["asset_id"]} if lock["vehicle"].get("asset_id") else {})
            if cause and rocket:  # a failure that the owner has chosen
                stages = faults.stages_of(rocket)
                chosen = {"cause": str(cause.get("cause")), "stage": int(cause.get("stage", 0)), "at": float(cause.get("at", 0.5)), "size": float(cause.get("size", 1.0))}
                if chosen["cause"] not in CAUSES or not 0 <= chosen["stage"] < len(stages) or not applies(CAUSES[chosen["cause"]], chosen["stage"], stages, bool(full["rocket"].get("back"))):
                    raise CortexaError("That cannot go wrong in this stage of this rocket.")
                chosen["engines"] = stages[chosen["stage"]]["engines"]
                hidden = {"stages": {}, "wrong": chosen, "found": [], "stages_": stages, "type": "", "type_name": "", "chosen": True, "made": rule.made({"stages": {}, "wrong": chosen}, stages)}
                full["rocket"]["made"] = hidden["made"]
            far = self._craft(tx, plan, full, lock, bool(cause or rocket.get("fault")))
            if (at := lock.get("site")) and at["body"] == "earth" and not trial:  # only what is really flown needs its things
                self.inquiries.must_fly(tx, rocket)
                tests = [g for g in ((plan.get("things") or {}).get("guards") or []) if g in afar.TESTS]
                if tests:  # the tests before the launch take their days
                    steps = [{"name": afar.TESTS[g].name, "days": afar.TESTS[g].days, "basis": afar.TESTS[g].basis} for g in tests]
                    self.yard.begin(tx, kind="tests", title=f"Tests of {lock['vehicle']['name']} before the launch", things=[], steps=steps, project_id=project_id)
                    day = days.go(tx, day + sum(float(x["days"]) for x in steps))
                lock["things"] = launch.choose(self.yard, tx, rocket, full["rocket"].get("back"), at.get("place"), at.get("pad"), full["craft"], plan.get("things") or {}, {x for ids in self._reserved.values() for x in ids})
                if not cause and not rocket.get("fault") and (hidden := self.inquiries.build(tx, rocket, lock["things"], tests, full["rocket"].get("back"))):
                    full["rocket"]["made"] = hidden["made"]
                    lock["built"] = {"type": hidden["type"], "guards": tests, "found": [{"name": CAUSES[x["cause"]].name, "stage": hidden["stages_"][x["stage"]]["name"], "by": afar.TESTS[x["by"]].name} for x in hidden["found"]]}
            if (at := lock.get("site")) and at["body"] == "earth" and rocket:
                full["safety"] = self._around(tx, rocket, lock, full, uses, above)
        site = lock.get("site")
        world = site["body"] if site else full["resume"]["world"]
        start = self.astro.et(frozen.ARRANGEMENT)
        if world != "earth" and et is not None:  # the Moon and Mars have clocks of their own; the Earth stands
            if not start - 1.0 <= et <= start + 40 * 86400:
                raise CortexaError("That moment does not belong to the world of 31 December 2026.")
            start = et
        if site:
            snapshot = self.environment.report(world, site["latitude"], site["longitude"], frozen.ground_time(self.astro, world, start, site["longitude"]), full=False)
            lock["environment"] = snapshot.as_dict()
        lock["kernels"] = self.astro.proven()
        title = str(plan.get("name") or "").strip()[:80] or f"{lock['vehicle']['name']} from {site['name'] if site else NAMES[world]}"
        setup = {"plan": plan, "day": day, **({"trial": True} if trial else {}), "et": start, "uses": uses, "arrangement": frozen.ARRANGEMENT, "payload_kg": sum(float(p.get("dry_kg") or 0) + float(p.get("propellant_kg") or 0) for p in full["craft"]) if full.get("craft") else full.get("payload_kg")}
        if secret := [*(["made"] if hidden and not hidden.get("chosen") else []), *(["ill"] if far and not far.get("chosen") else [])]:
            full["secret"] = secret
        inputs = {"kind": "flight", "datasets": str(self.datasets), "start_et": start, "plan": full, "record": {"lock": lock, "setup": setup, "parent_id": parent_id, "mission_id": mission_id, "hidden": hidden, "far": far}}
        id = self.jobs.submit("flight", title, inputs, project_id=project_id)
        if t := lock.get("things"):
            self._reserved[id] = {x for b in t["boosters"] for x in b["ids"] if x != "new"} | {x for x in (t["pad"], t["ship"], t["capsule"]) if x}
        return id

    def _craft(self, tx: Tx, plan: dict[str, Any], full: dict[str, Any], lock: dict[str, Any], failing: bool) -> dict[str, Any] | None:
        """What is wrong with the craft itself, chosen or hidden; it goes into the plan as the step in which it acts (D-118)."""
        if ill := plan.get("ill"):
            parts, world = faults.craft_of(full)
            c = afar.CAUSES.get(str(ill.get("cause")))
            at = afar.where(c, full["steps"], parts, world) if c else []
            if c is None or not at:
                raise CortexaError("That cannot go wrong in this flight.")
            step = int(ill["step"]) if ill.get("step") in at else at[-1] if c.id in ("restart", "overrun") else at[0]
            full["ill"] = {"cause": c.id, "stage": 0, "step": step, "at": float(ill.get("at", 0.5)), "size": min(max(float(ill.get("size", 1.0)), 0.5), 1.5)}
            phases = [sorted(x) for x in afar.phases(full["steps"], {str(p.get("shell") or "") for p in parts}, world)]
            return {"wrong": full["ill"], "found": [], "chosen": True, "stage": afar.stage(full["steps"], parts, world), "phases": phases}
        if failing or plan.get("trial"):
            return None
        tests = [g for g in ((plan.get("things") or {}).get("guards") or []) if g in afar.GUARDS] if not full.get("resume") else []  # what is in orbit already cannot be tested any more
        far = self.inquiries.craft(tx, full, tests)
        if far:
            full["ill"] = far["wrong"]
            lock["afar"] = {"type": far["type"], "guards": tests, "found": [{"name": afar.CAUSES[x["cause"]].name, "stage": "The craft", "by": afar.GUARDS[x["by"]].name} for x in far["found"]]}
        return far

    def _around(self, tx: Tx, rocket: dict[str, Any], lock: dict[str, Any], full: dict[str, Any], uses: list[str], above: list[dict[str, Any]]) -> dict[str, Any]:
        """What the judgement of a launch needs to know: the stages, the record of the type, what flies above and what stands beside the pad (D-115)."""
        v = plans.rocket({k: x for k, x in rocket.items() if k != "made"}, 0.0, fairing=False)
        fuels = {s["name"]: s.get("propellants") for s in (rocket.get("entry") or {}).get("stages") or []}
        wet = [s.get("propellants") for s in (rocket.get("entry") or {}).get("stages") or [] if s.get("propellants")]
        own = [str(s.get("fuel") or "") for s in (rocket.get("facts") or {}).get("stages") or []]
        stages = [{"name": s.name, "solid": s.solid, "count": s.count, "dry_kg": round(s.dry), "propellant_kg": round(s.propellant), "burn_s": round(s.usable / max(s.flow, 1e-6), 1), "propellants": fuels.get(s.name) or (own[i] if i < len(own) else None) or (wet[0] if wet else None)} for i, s in enumerate(v.stages)]
        f = (rocket.get("entry") or {}).get("figures") or {}
        n, good = ((f.get(k) or {}).get("value") for k in ("flights", "successes"))
        waits = full.get("waiting") or {}
        meets = {str(w.get("station")) for w in (waits.values() if isinstance(waits, dict) else waits) if isinstance(w, dict) and w.get("station")} | set((lock.get("stations") or {}).values())
        near = [{"name": s["parts"][0]["name"], "crewed": True, "fixed": s["fixed"]} for id in stations.known() if id not in meets for s in [stations.craft(id)]]
        for c in above:
            if c["body"] == "earth" and c.get("orbit") and c["id"] not in uses:
                near.append({"name": c["name"], "crewed": False, "fixed": self.fleet.craft(tx, c["id"])["craft"]["fixed"]})
        at = lock["site"]
        beside: list[dict[str, Any]] = []
        site = at.get("place")
        for e in register().entries.values():
            if site is None and e["kind"] == "place" and e.get("pads") and e.get("body") == "earth" and abs(e["lat"] - at["latitude"]) < 0.6 and abs(e["lon"] - at["longitude"]) < 0.6:
                site = e["id"]  # co-ordinates beside a launch site belong to it
            for p in e.get("pads") or []:
                if "lat" in p and abs(p["lat"] - at["latitude"]) < 0.25 and abs(p["lon"] - at["longitude"]) < 0.4:
                    m = math.hypot((p["lat"] - at["latitude"]) * 111320, (p["lon"] - at["longitude"]) * 111320 * math.cos(math.radians(at["latitude"])))
                    if 60 < m < 25000:
                        beside.append({"id": f"pad:{e['id']}.{p['id']}", "name": p.get("name") or p["id"], "m": round(m)})
        litter = {"km": (skies.HEIGHTS / 1000).tolist(), "usual": risk.background(skies.HEIGHTS / 1000).tolist(), "own": skies.thicker(tx.rows("cloud", order="day"), days.now(tx)).tolist()}
        return {"litter": litter, "place": at.get("place"), "site": site, "stages": stages, "record": [n, good if good is not None else n] if n is not None else None, "flown": self.inquiries.flown(tx, faults.type_of(rocket)[0]), "near": near, "around": sorted(beside, key=lambda b: b["m"])[:8]}

    def _look_up(self, tx: Tx, plan: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
        full: dict[str, Any] = {"steps": [], "craft": [], "payload_kg": plan.get("payload_kg"), "orbit": plan.get("orbit") or {}}
        if plan.get("fairing") is not None:
            full["fairing"] = bool(plan["fairing"])
        lock: dict[str, Any] = {}
        uses: list[str] = []
        for part in plan.get("craft") or []:
            if part.get("version"):
                part, made = self._design(tx, part)
                lock.setdefault("designs", {})[part["name"]] = made
            if part.get("completion"):
                v, kept = completions.version(tx, str(part["completion"]))
                lock.setdefault("completed", {})[str(part.get("name"))] = {"entry": kept["entry"], "name": register().get(kept["entry"])["name"], "version_id": v["id"], "version": v["number"]}
            full["craft"].append(dict(part))
        if plan.get("resume"):
            c = self.fleet.craft(tx, str(plan["resume"]))
            if hurt := projects.get_setting(tx, "fleet_harmed", {}).get(c["id"]):
                raise CortexaError(f"{c['name']} cannot fly on. {hurt}")
            uses.append(c["id"])
            full["resume"] = c["craft"]
            lock["vehicle"] = {"name": c["name"], "craft": c["id"]}
        else:
            home = str((plan.get("rocket") or {}).get("register") or "").startswith("starship") and any(s.get("do") == "land" for s in plan.get("steps") or [])
            full["rocket"], lock["vehicle"] = self._rocket(tx, {**(plan.get("rocket") or {}), **({"comes_home": True} if home else {})})
            pad = self.place(tx, plan.get("pad") or {})
            full["pad"] = pad
            if back := (plan.get("rocket") or {}).get("back"):
                if plan["rocket"].get("without"):
                    raise CortexaError("A rocket flown without one of its stages cannot bring a stage back.")
                full["rocket"]["back"] = lock["vehicle"]["back"] = self._returning(back, full["rocket"], pad)
            if plan.get("wind") and plan["wind"] != "none":
                near = pad.get("place") or self._launch_site(pad)
                about = wind.site(near)
                if not about:
                    raise CortexaError("For this place no soundings of weather balloons are at hand. Choose still air, or a launch site of the register.")
                full["wind"] = {"site": near, "day": str(plan["wind"])}
                lock["wind"] = {"site": near, "day": str(plan["wind"]), "station": about["station"], "date": (about["days"].get(str(plan["wind"])) or {}).get("date")}
            lock["site"] = {"id": pad.get("site"), "name": pad["name"], "body": pad["world"], "latitude": pad["latitude"], "longitude": pad["longitude"], "elevation": pad["height"],
                            "place": pad.get("place"), "pad": pad.get("pad")}
            if pad["world"] == "earth" and (judged := self.fit(tx, plan, full)):
                if judged["state"] == "no":
                    raise CortexaError("It does not fit. " + " ".join(x["text"] for x in judged["reasons"] if x["state"] == "no") + self._where_it_fits(judged), kind="fit")
                lock["fit"] = {k: v for k, v in judged.items() if k != "load"} | {"load": judged["load"]}
        waiting = {}
        for w in plan.get("waiting") or []:
            if w.get("station"):  # a real one: it is there for every flight, and no flight uses it up
                made = stations.craft(str(w["station"]))
                name = made["parts"][0]["name"]
                lock.setdefault("stations", {})[name] = w["station"]
            else:
                c = self.fleet.craft(tx, str(w["craft"]))
                made, name = c["craft"], str(w.get("name") or c["name"])
                if c["id"] in uses:
                    raise CortexaError(f"{name} appears twice in this plan.")
                uses.append(c["id"])
            if name in waiting:
                raise CortexaError(f"{name} appears twice in this plan.")
            waiting[name] = made
        if waiting:
            full["waiting"] = waiting
        for s in plan.get("steps") or []:
            s = {k: v for k, v in s.items() if v is not None and v != ""}
            if s.get("site"):
                s["site"] = self.place(tx, s["site"])
            full["steps"].append(s)
        people = self._people(plan, full)
        if people:
            full["people"] = people | {"stations": list(lock.get("stations") or {})}
        sizes = {}
        for q in [*full["craft"], *((full.get("resume") or {}).get("parts") or [])]:
            e = register().entries.get(str(q.get("model") or "").split(".")[0])
            high, wide = ((e or {}).get("figures", {}).get(k, {}).get("value") for k in ("height_m", "width_m"))
            if e and high and wide:
                sizes[e["id"]] = {"name": e["name"], "high": high, "wide": wide}
        full["sizes"] = sizes
        full["stations"] = {e["id"]: {"name": e["name"], "lat": e["lat"], "lon": e["lon"], "network": e["owner"]} for e in register().entries.values()
                            if e.get("type") == "ground_station" and e.get("status") == "operating" and e.get("owner") in ("nasa", "esa", "cnsa")}
        return full, lock, uses

    def things(self, plan: dict[str, Any]) -> dict[str, Any]:
        """What there is to choose from for a flight that is being prepared."""
        with self.db.begin() as tx:
            rocket, lock = self._rocket(tx, {k: v for k, v in plan["rocket"].items() if k in ("version", "register", "completion", "without")})
            stages = (rocket.get("entry") or {}).get("stages") or (rocket.get("facts") or {}).get("stages") or []
            back = [{"stage": int(k), "to": to} for k, to in (plan["rocket"].get("back") or {}).items() if int(k) < len(stages)]
            pad = plan.get("pad") or {}
            return launch.offer(self.yard, tx, rocket | ({"asset": lock["asset_id"]} if lock.get("asset_id") else {}), back, pad.get("place"), pad.get("pad"), plan.get("craft") or [], bool(plan.get("crew")))

    def fits(self, plan: dict[str, Any]) -> dict[str, Any] | None:
        """The same judgement before a flight is asked for."""
        with self.db.begin() as tx:
            craft = [self._design(tx, dict(p))[0] if p.get("version") else dict(p) for p in plan.get("craft") or []]
            full = {"craft": craft, "rocket": self._rocket(tx, {k: v for k, v in plan["rocket"].items() if k in ("version", "register", "completion", "without")})[0]}
            out = self.fit(tx, plan, full)
        if out and out["state"] == "no":
            out["instead"] = self._where_it_fits(out).strip()
        return out

    # -- does it fit (D-110) ------------------------------------------------------------------------------------------------------
    def fit(self, tx: Tx, plan: dict[str, Any], full: dict[str, Any]) -> dict[str, Any] | None:
        """The payload in the usable space of the fairing. None: it flies without one."""
        if not plan.get("fairing", not any(p.get("shell") == "capsule" for p in full["craft"])) or plan.get("fairing") is False:
            return None
        rocket = full["rocket"]
        load = self._load(tx, plan, full)
        if rocket.get("entry"):
            name, there = rocket["entry"]["name"], fitting.spaces(rocket["entry"], register().fairings)
        else:
            name, there = rocket["name"], fitting.own(rocket["facts"])
        out = fitting.choose(there, load)
        if out is None:
            out = {"fairing": None, "name": name, "state": "none", "how": {}, "loads": "", "profile": None, "outer_m": None, "basis": "not_published", "note": "", "source": None,
                   "reasons": [{"check": "size", "state": "none", "text": f"Nothing is published about the space for the payload of {name}, so the size is not judged." if rocket.get("entry") else "This design was saved before version 2.15 and does not say how large the space under its nose is. Save it again under Build, then it is judged."}]}
        s = register().sources.get(out["source"] or "")
        return out | {"rocket": name, "source": {"title": s["title"], "url": s["url"]} if s else None, "load": {k: getattr(load, k) for k in ("name", "kg", "high_m", "wide_m", "deep_m", "top_m", "count", "cg_m", "lateral_hz", "axial_hz", "exact", "folded")}}

    @staticmethod
    def _load(tx: Tx, plan: dict[str, Any], full: dict[str, Any]) -> fitting.Load:
        """What stands under the fairing: as the owner states it, else as the parts are known."""
        craft = full["craft"]
        kg = sum(float(c.get("dry_kg") or 0) + float(c.get("propellant_kg") or 0) for c in craft) or float(plan.get("payload_kg") or 0)
        name = " and ".join(dict.fromkeys(str(c["name"]) for c in craft)) or "The payload"
        if size := {k: v for k, v in (plan.get("size") or {}).items() if v}:
            return fitting.Load(name=name, kg=kg, exact=True, count=int(size.get("count") or 1), **{k: float(size[k]) for k in ("high_m", "wide_m", "deep_m", "top_m", "cg_m", "lateral_hz", "axial_hz") if size.get(k)})
        r, rows = register(), []
        for c, given in zip(craft, plan.get("craft") or [], strict=False):
            if given.get("version"):  # a design of the owner's: the box around it
                box = tx.need("asset_version", str(given["version"]))["properties"].get("size_m") or [None] * 3
                rows.append((box[2], box[0], box[1], True, False))  # as it is at work, with its panels out
                continue
            e = r.entries.get(str(c.get("model") or c.get("register") or "").split(".")[0])
            of = lambda *keys, e=e: next((v for k in keys if (v := ((e or {}).get("figures", {}).get(k) or {}).get("value"))), None)  # noqa: E731
            whole = e and len(e.get("parts") or []) < 2
            rows.append((of("height_m", "length_m") if whole else None, of("width_m", "diameter_m") or c.get("diameter_m"), None, False, bool(e and e["kind"] == "ship")))
        if not rows or any(not h or not w for h, w, *_ in rows):
            return fitting.Load(name=name, kg=kg, exact=not rows)
        one = len(rows) == 1
        return fitting.Load(name=name, kg=kg, high_m=sum(float(x[0]) for x in rows), wide_m=max(float(x[1]) for x in rows), deep_m=float(rows[0][2]) if one and rows[0][2] else None,
                            exact=one and rows[0][3], folded=all(x[4] for x in rows))

    @staticmethod
    def _where_it_fits(judged: dict[str, Any]) -> str:
        """The rockets with a fairing in which it would fit and that carry its mass to a low orbit."""
        load, r = fitting.Load(**judged["load"]), register()
        good = []
        for e in r.entries.values():
            if e["kind"] != "rocket" or e["status"] in ("ended", "cancelled") or ((e["figures"].get("payload_leo_kg") or {}).get("value") or 0) < load.kg:
                continue
            a = fitting.choose(fitting.spaces(e, r.fairings), load)
            if a and a["state"] == "fits":
                good.append(e["name"])
        return f" It would fit on: {', '.join(good[:6])}." if good else " Among the rockets whose fairing is known there is none in which it would fit and that carries its mass."

    @staticmethod
    def _people(plan: dict[str, Any], full: dict[str, Any]) -> dict[str, Any] | None:
        """How many fly, and the ship they live in, with the days for which it was built."""
        parts = full["craft"] or (full.get("resume") or {}).get("parts") or []
        r = register()
        ship = next((r.entries[id] for id in (str(p.get("model") or "").split(".")[0] for p in parts) if id in r.entries and r.entries[id]["kind"] == "ship" and (r.entries[id]["figures"].get("crew") or {}).get("value")), None)
        seats = int(ship["figures"]["crew"]["value"]) if ship else 0
        crew = plan["crew"] if plan.get("crew") is not None else seats
        if not crew:
            return None
        return {"crew": crew} | ({"name": ship["name"], "days": (ship["figures"].get("endurance_days") or {}).get("value")} if ship else {})

    @staticmethod
    def _design(tx: Tx, part: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        """A design of the owner's as part of a craft: what the plan does not state is taken from the design."""
        v = tx.need("asset_version", str(part["version"]))
        lock, facts = version_lock(tx, v["id"]), v["properties"].get("facts", {})
        stages = facts.get("stages") or []
        if len(stages) > 1:
            raise CortexaError(f"{lock['name']} is a rocket of several stages. Launch it as a rocket.")
        s = stages[0] if stages else {}
        whole, fuel = float(facts.get("mass_kg") or v["properties"].get("mass_kg") or 0.0), float(s.get("propellant_kg") or 0.0)
        given = {"name": lock["name"], "dry_kg": float(s["dry_kg"]) if s.get("dry_kg") else whole - fuel, "propellant_kg": fuel, "thrust_n": s.get("thrust_vac_n"), "isp_s": s.get("isp_vac_s"),
                 "diameter_m": facts.get("diameter_m"), "look": "probe", "model": f"design.{v['id']}"}
        return given | {k: x for k, x in part.items() if x is not None and k != "version"}, lock

    @staticmethod
    def _rocket(tx: Tx, spec: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        out: dict[str, Any] = {}
        if spec.get("version"):
            v = tx.need("asset_version", str(spec["version"]))
            facts = v["properties"].get("facts", {})
            lock = version_lock(tx, v["id"])
            if not facts.get("stages"):
                raise CortexaError("That design has no engine figures, so it cannot fly.")
            out = {"facts": facts, "name": lock["name"], "version": v["id"]}
        elif spec.get("register"):
            r = register()
            e = r.get(str(spec["register"]))
            if e["kind"] != "rocket":
                raise CortexaError(f"{e['name']} is not a rocket.")
            off = [str(x) for x in spec.get("without") or []]
            if off:  # flown without its upper stage, as the rocket of Artemis III
                kept = [s for s in e.get("stages", []) if s["name"] not in off]
                if len(kept) + len(off) != len(e.get("stages", [])) or not any(s["role"] == "core" for s in kept) or any(s["role"] == "stage" for s in kept[:-1]) and off != [e["stages"][-1]["name"]]:
                    raise CortexaError("Only upper stages of this rocket can be left out, from the top downwards.")
                e = {**e, "stages": kept}
            engines = {s["engine"]: r.get(s["engine"]) for s in e.get("stages", []) if s.get("engine")}
            mine: dict[str, Any] = {}
            if spec.get("completion"):  # the owner's figures in the places that the register leaves open
                v, kept = completions.version(tx, str(spec["completion"]))
                if kept["entry"] != e["id"] or off:
                    raise CortexaError("That completed rocket belongs to another entry of the register.")
                e = filled(open_rocket(e["id"]), v["choices"]["values"])
                mine = {"completion": v["id"], "completion_number": v["number"], "entered": len(v["choices"]["values"])}
            out = {"entry": e, "engines": engines}
            lock = {"name": e["name"] + (", completed by you" if mine else ""), "register": e["id"], "fingerprint": digest(e)} | ({"without": off} if off else {}) | mine
        else:
            raise CortexaError("Choose a rocket.")
        if spec.get("bare"):  # as the figures of the register alone would have it
            out["bare"] = lock["bare"] = True
        if keep := {str(int(k)): float(v) for k, v in (spec.get("keep") or {}).items()}:
            out["keep"], lock["keep_kg"] = keep, keep
        if spec.get("comes_home") and not spec.get("ship"):  # a ship that lands is a craft of its own, not a spent stage
            spec = {**spec, "ship": {"name": "Ship", "look": "service"}}
        if ship := spec.get("ship"):  # the last stage is itself a craft that goes on
            out["ship"] = lock["ship"] = {k: v for k, v in ship.items() if k in ("name", "look", "dry_kg", "least", "model", "basis")}
            if str(spec.get("register") or "").startswith("starship"):  # how much of its cold propellant boils away is not published: the owner states it
                out["ship"]["boils"] = depot.stated(tx) / 100
        if spec.get("fault"):
            out["fault"] = {"stage": int(spec["fault"].get("stage", 0)), "share": float(spec["fault"].get("share", 0.5))}
        return out, lock

    @staticmethod
    def _launch_site(pad: dict[str, Any]) -> str | None:
        """The launch site of the register within 150 km of a place of the owner's own."""
        if pad["world"] != "earth":
            return None
        sites = [(math.hypot(e["lat"] - pad["latitude"], (e["lon"] - pad["longitude"]) * math.cos(math.radians(pad["latitude"]))) * 111.2, e["id"]) for e in register().entries.values() if e.get("type") == "launch_site"]
        far, id = min(sites)
        return id if far < 150 else None

    def _returning(self, wanted: dict[str, Any], rocket: dict[str, Any], pad: dict[str, Any]) -> list[dict[str, Any]]:
        """Which stages come back, how, and to which places. `wanted`: by the number of the stage, “pad”, “sea” or “far”."""
        entry = rocket.get("entry") or {}
        stages = entry.get("stages") or (rocket.get("facts") or {}).get("stages") or []
        known = {int(x["stage"]): x for x in entry.get("return") or []}
        out = []
        for key, to in sorted(wanted.items()):
            i = int(key)
            if to not in ("pad", "sea", "far"):
                raise CortexaError("A stage lands beside its pad, on a ship, or on land where it comes down.")
            if not 0 <= i < len(stages) - 1:
                raise CortexaError("Only stages below the last one can come back.")
            s, k = stages[i], known.get(i, {})
            wide = ((s.get("figures") or {}).get("diameter_m") or {}).get("value") or s.get("diameter_m") or s.get("wide_m") or (rocket.get("facts") or {}).get("diameter_m") or ((entry.get("figures") or {}).get("diameter_m") or {}).get("value")
            if not wide:
                raise CortexaError(f"{s.get('name') or 'That stage'}: its diameter is not known, so its fall cannot be calculated.")
            made: dict[str, Any] = {"stage": i, "to": to, "wide": float(wide), "by": k.get("by", "legs"), "way": {n: k[n] for n in KEYS if n in k} or None}
            many = int(s.get("count") or s.get("each") or 1)
            if many > 1 and to != "pad":
                raise CortexaError("Boosters that are let go side by side can only come back to land near the pad. Several ships are not calculated.")
            if to == "pad":
                if many > 2:
                    raise CortexaError("At most two boosters can land side by side.")
                made["places"] = self._landings(pad, many, made["by"] == "tower")
            out.append(made)
        return out

    def _landings(self, pad: dict[str, Any], many: int, tower: bool) -> list[dict[str, Any]]:
        """The landing places that belong to a pad: the real ones where there are any, else a spot of dry ground beside it."""
        def at(name: str, lat: float, lon: float, more: float = 0.0) -> dict[str, Any]:
            g = self.environment.ground("earth", lat, lon)
            return {"name": name, "world": "earth", "latitude": lat, "longitude": lon, "height": round((g["height"] if g else 0.0) + more, 1)}

        if tower:
            return [at(f"the tower of {pad['name']}", pad["latitude"], pad["longitude"], CAUGHT)]
        zones = [x for e in register().entries.values() if e["kind"] == "place" for x in e.get("landings") or [] if math.hypot(x["lat"] - pad["latitude"], x["lon"] - pad["longitude"]) < 0.5]
        out = [at(x["name"], x["lat"], x["lon"]) for x in zones[:many]]
        for angle in range(270, 270 + 360, 30):  # west first
            if len(out) >= many:
                break
            a, far = math.radians(angle), 600.0
            lat = pad["latitude"] + math.degrees(far * math.cos(a) / 6.371e6)
            lon = pad["longitude"] + math.degrees(far * math.sin(a) / 6.371e6 / math.cos(math.radians(pad["latitude"])))
            g = self.environment.ground("earth", lat, lon)
            if g and self.environment.cover.at(lat, lon) != "sea" and g["height"] > 0.5:
                out.append(at(f"a landing place 600 m from {pad['name']}", lat, lon))
        if len(out) < many:
            raise CortexaError("Within 600 m of this pad there is no dry ground to land on. Let the stage come down on a ship.")
        return out

    def place(self, tx: Tx, p: dict[str, Any]) -> dict[str, Any]:
        """A pad or a landing place: one of the owner's sites, a place of the register, or bare coordinates. The height is that of the map."""
        out: dict[str, Any]
        if p.get("site"):
            s = tx.need("site", str(p["site"]))
            out = {"site": s["id"], "name": s["name"], "world": s["body"], "latitude": s["latitude"], "longitude": s["longitude"], "height": s["elevation"]}
        elif p.get("place"):
            e = register().get(str(p["place"]))
            if "lat" not in e:
                raise CortexaError(f"{e['name']} is not a place.")
            out = {"place": e["id"], "name": e["name"], "world": e["body"], "latitude": e["lat"], "longitude": e["lon"], "height": None}
            if lanes := [c["azimuth_deg"] for c in e.get("corridors") or [] if c["kind"] in ("limit", "flown") and len(c.get("azimuth_deg") or []) == 2]:
                out["lanes"] = lanes  # directions in which rockets may leave, or have left so far
                out["sold"] = [c["inclination_deg"] for c in e["corridors"] if c["kind"] == "offered" and c.get("inclination_deg")]  # towards the south, both at the Cape and at Vandenberg
            if only := sorted(float(i) for c in e.get("corridors") or [] if c["kind"] == "fixed" for i in c.get("inclination_deg") or []):
                out["only"] = only  # the inclinations into which rockets may leave, and no other
            if p.get("pad"):
                pad = next((x for x in e.get("pads", []) if x["id"] == p["pad"]), None)
                if pad is None or "lat" not in pad:
                    raise CortexaError(f"The position of that pad at {e['name']} is not known.")
                out |= {"pad": pad["id"], "name": pad["name"], "latitude": pad["lat"], "longitude": pad["lon"]}
                if pad.get("works"):  # what stands beside the rocket when it leaves
                    out["works"] = [{k: w[k] for k in ("kind", "name", "e", "n", "h", "w", "basis") if k in w} for w in pad["works"] if w["kind"] in ("table", "platform", "tower", "mast")]
        else:
            try:
                lat, lon = float(p["latitude"]), float(p["longitude"])
                world = str(p.get("world") or p["body"])
            except (KeyError, TypeError, ValueError) as e:
                raise CortexaError("Choose a place.") from e
            if not (-90 <= lat <= 90 and -360 <= lon <= 360 and world in SHAPE):
                raise CortexaError("That is not a place on the Earth, the Moon or Mars.")
            name = f"{abs(lat):.3f}° {'north' if lat >= 0 else 'south'}, {abs((lon + 180) % 360 - 180):.3f}° {'east' if (lon + 180) % 360 >= 180 else 'west'}"
            out = {"name": str(p.get("name") or name)[:80], "world": world, "latitude": lat, "longitude": (lon + 180) % 360 - 180, "height": None}
        if out["world"] not in SHAPE:
            raise CortexaError("Flights go to and from the Earth, the Moon and Mars.")
        if out["height"] is None or out["world"] != "earth":
            g = self.environment.ground(out["world"], out["latitude"], out["longitude"])
            if out["height"] is None:
                out["height"] = round(g["height"], 1) if g else 0.0
            if g and out["world"] != "earth":
                out |= {"slope": round(g["slope"], 2), "over_m": round(max(90.0, 2 * g["spacing"]))}
        return out

    # -- filing it ------------------------------------------------------------------------------------------------------------
    def _finish(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        self._reserved.pop(id, None)
        spec = json.loads((folder / "job.json").read_text())
        i, rec = spec["inputs"], spec["inputs"]["record"]
        f = (result or {}).get("flight") if state == "succeeded" else None
        warnings: list[str] = []
        if f:
            outcome, summary = result["outcome"], result["summary"]  # type: ignore[index]
            struck = self.under_ground(f) if f["ok"] else ""
            if struck:
                outcome, summary, f["ok"], f["why"], f["kind"] = "exceeds_limit", struck, False, struck, "ground"
            elif (lost := f["marks"].get("lost")) and f["kind"] not in plans.GONE:
                summary += f" But {' and '.join(dict.fromkeys(lost))} does not come back: no way was found that ends softly at the landing place."
            if (judged := rec["lock"].get("fit")) and judged["state"] == "open":
                warnings += [x["text"] for x in judged["reasons"] if x["state"] == "open"]
            warnings = [*warnings, *f["notes"], *overload(i["plan"]), *(f"{p['seen']} {p['text'].replace('lies within', 'does not lie within', 1)}" for p in gates.points({"lock": rec["lock"], "setup": rec["setup"]}, f) if p["state"] == "open")]
            if refused := (f.get("safety") or {}).get("refused") or []:
                if rec["setup"].get("trial"):
                    warnings = [f"This flight may not be made. {x}" for x in refused] + warnings
                else:  # it stays on the ground: what was calculated is kept, but nothing is used and nothing is left
                    outcome, summary, rec["setup"]["trial"], rec["hidden"], rec["far"] = "not_allowed", "This flight may not be made. " + " ".join(refused), True, None, None  # the worker has flown it again as drawn, so nothing hidden is given away
                    f["left"] = {}
        hidden, read, rocket_read = rec.get("hidden"), None, None
        if f and hidden:
            read = rocket_read = self.inquiries.measure(hidden, f, bool((rec["setup"]["plan"].get("things") or {}).get("instruments") == "full"))
        far, there = rec.get("far"), None
        if f and far and (there := self.inquiries.measure_craft(far, f, bool((rec["setup"]["plan"].get("things") or {}).get("instruments") == "full"))):
            read = there
        # a failure of the craft is not one of the rocket: the rocket is asked about only if something of its own went wrong
        climbed = {**f, "ok": True, "kind": "within_limits"} if f and there else f
        due = bool(hidden and not hidden.get("chosen") and not (there and not far.get("chosen")) and self.inquiries.due(hidden, climbed, rocket_read))  # type: ignore[union-attr]
        if due:
            read = rocket_read
        with self.db.begin() as tx:
            job = tx.need("job", id)
            site = rec["lock"].get("site")
            common: dict[str, Any] = {
                "project_id": job["project_id"], "kind": "flight", "title": spec["title"], "lock": rec["lock"], "setup": rec["setup"], "fidelity": "L1", "evidence": evidence(tx, "flight"),
                "parent_id": rec["parent_id"], "mission_id": rec["mission_id"], "execution": {"solver": "Cortexa flight core", "job": id, "state": state},
                "assumptions": [*plans.ASSUMED, *(rec["setup"]["plan"].get("assumed") or [])], "limits": plans.LIMITS, "site_id": site["id"] if site else None,
            }
            if f is None:
                outcome = (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure")
                row = records.create(tx, **common, metrics={"headline": {}}, outcome=outcome, summary=(result or {}).get("message", ""))
            else:
                body = site["body"] if site else i["plan"]["resume"]["world"]
                row = records.create(
                    tx, **common, warnings=warnings, outcome=outcome, summary=summary, files=self._attach(tx, {"flight.json": f, "plan.json": bare(i["plan"]), **({"readings.json": read} if read else {})}),
                    metrics={"headline": plans.headline(f), "orbit": f.get("orbit") and {k: v for k, v in f["orbit"].items() if k != "path"}, **({"objectives": score(asked, f, i["plan"])} if (asked := rec["setup"]["plan"].get("objectives")) else {}), "marks": f["marks"], "steps": [f["steps_done"], len(i["plan"]["steps"])],
                             "left": [{"name": k, **v} for k, v in f["left"].items() if f["ok"] or hidden and (v.get("orbit") or {}).get("low_m", 0) > 120e3 or there and (v.get("ground") or (v.get("orbit") or {}).get("low_m", 0) > (120e3 if v["world"] == "earth" else 10e3))], **({"gone": True} if there and not rec["setup"].get("trial") else {})},
                    event=("flight.flown", {"body": body, "body_name": self.astro.body(body).name, "site": site["name"] if site else NAMES[body], "site_id": site["id"] if site else None, "vehicle": rec["lock"]["vehicle"]["name"]}))
                if rec["setup"].get("trial"):  # a calculation beforehand: it leaves nothing and uses nothing
                    projects.set_setting(tx, "flights_aside", [*projects.get_setting(tx, "flights_aside", []), row["id"]])
                else:
                    self._trace(tx, row["id"], rec, f, job["project_id"])
                    if there and f["kind"] == "dead":  # it flies on, and nobody hears it
                        projects.set_setting(tx, "fleet_harmed", {**projects.get_setting(tx, "fleet_harmed", {}), f"{row['id']}.0": "It has no power and does not answer."})
                    if there and not far.get("chosen"):  # type: ignore[union-attr]
                        things = rec["setup"]["plan"].get("things") or {}
                        self.inquiries.open_craft(tx, row["id"], job["project_id"], far, f, there, day=float(rec["setup"]["day"]), accepted=list(things.get("accepted") or []), guards=(rec["lock"].get("afar") or {}).get("guards") or [])  # type: ignore[arg-type]
                    elif due:
                        things = rec["setup"]["plan"].get("things") or {}
                        self.inquiries.open(tx, row["id"], job["project_id"], hidden, climbed, rocket_read, day=float(rec["setup"]["day"]), accepted=list(things.get("accepted") or []), guards=(rec["lock"].get("built") or {}).get("guards") or [])
            tx.update("job", id, experiment_id=row["id"])

    def _trace(self, tx: Tx, flight: str, rec: dict[str, Any], f: dict[str, Any], project_id: str) -> None:
        """What a flight does to the single things it used: written into their history on the day of the flight."""
        site, day = rec["lock"].get("site") or {}, float(rec["setup"].get("day", 0.0))
        if f.get("kind") == "lift":
            return  # it never left the ground
        who = rec["lock"]["vehicle"]["name"]
        plan = rec["setup"]["plan"]
        if things := rec["lock"].get("things"):
            under = launch.fairing_flies(register_rocket(rec["lock"]), bool(rec["lock"].get("fit")), launch.region(site.get("place")))
            launch.leave(self.yard, tx, flight, things, f, day=day, who=who, place=site.get("place"), project_id=project_id, crew=bool(plan.get("crew")), own_days=(plan.get("things") or {}).get("days"), under=under)
            if (burst := (f.get("debris") or {}).get("pad")) and things.get("pad"):  # it fell back on its pad and burst there
                self.yard.begin(tx, kind="repair", title="The pad is rebuilt after the explosion", things=[things["pad"]], steps=[{"name": "Cleared, examined and rebuilt", "days": REBUILT, "basis": "published"}], first=day, project_id=project_id, flight=flight, sure=True)
                for n in burst["near"]:
                    if n["kpa"] >= HARMED and str(n.get("id", "")).startswith("pad:") and n["id"] != things["pad"]:
                        self.yard.begin(tx, kind="repair", title="Examined after the explosion next to it", things=[n["id"]], steps=[{"name": "Doors, windows and pipes are examined and repaired", "days": 30.0, "basis": "estimate"}], first=day, project_id=project_id, flight=flight, sure=True)
        if uses := set(rec["setup"].get("uses") or []):
            for t in self.yard.every(tx, day).values():
                if t["kind"] == "capsule" and t.get("craft") in uses:
                    launch.capsule(self.yard, tx, t["id"], flight, f, day=day, who=who)

    def _attach(self, tx: Tx, files: dict[str, Any]) -> dict[str, str]:
        return {name: self.store.put(tx, json.dumps(data, separators=(",", ":")).encode(), "application/json") for name, data in files.items()}

    def under_ground(self, f: dict[str, Any]) -> str:
        """Does the path run through a mountain? The calculation knows a smooth world only; here it is laid over the map of heights."""
        worst: tuple[float, float, str, float, float] | None = None
        for s in f["stretches"]:
            world = s["world"]
            if s["kind"] not in ("climb", "ascent", "descent", "entry") or world not in SHAPE or not self.environment.heights.sources(world):
                continue
            p = np.array(s["path"], float)
            r = np.linalg.norm(p, axis=1)
            p = p[r < SHAPE[world][0] + LOW[world]]
            if len(p) < 2:
                continue
            ends = [np.array(s["path"][i], float) for i in ((0,) if s["kind"] in ("climb", "ascent") else (-1,))]
            p = p[np.linspace(0, len(p) - 1, min(len(p), 260)).astype(int)]
            at = np.array([spot(world, x) for x in p])
            radius = np.linalg.norm(p, axis=1)
            zero = np.array([field(world).level(x / d, SPIN[world], EQUATOR[world]) for x, d in zip(p, radius, strict=True)]) if world in EQUATOR else np.full(len(p), SHAPE[world][0])
            ground = self._ground(world, at)
            away = np.min([np.linalg.norm(p - e, axis=1) for e in ends], axis=0)
            clear = np.where(np.isfinite(ground) & (away > NEAR), radius - zero - ground, np.inf)
            k = int(np.argmin(clear))
            if clear[k] < -CLEAR and (worst is None or clear[k] < worst[0]):
                worst = float(clear[k]), float(away[k]), s["kind"], float(at[k, 0]), float(at[k, 1])
        if worst is None:
            return ""
        depth, away_m, kind, lat, lon = worst
        where = f"{away_m / 1000:,.0f} km {'after the start' if kind in ('climb', 'ascent') else 'before the landing place'}"
        return (f"The path runs {-depth:,.0f} m below the top of the ground, {where}, at {abs(lat):.2f}° {'north' if lat >= 0 else 'south'}, {abs(lon):.2f}° {'east' if lon >= 0 else 'west'}: "
                "the craft would strike the ground there. Choose another place, or another direction.")

    def _ground(self, world: str, at: np.ndarray) -> np.ndarray:
        """Heights under a path. Where the fine map cannot be reached, a coarser one stands in."""
        heights = self.environment.heights
        out = np.full(len(at), np.nan)
        for level in (9 if world == "moon" else 10, 8, 6, 5, 4, 3):
            open_ = np.isnan(out)
            if open_.any() and level <= heights.max_level(world):
                out[open_] = heights.scattered(world, at[open_, 0], at[open_, 1], level)
        return out

    # -- again ------------------------------------------------------------------------------------------------------------------
    def repeat(self, experiment_id: str, *, newest: bool, overrides: dict[str, Any]) -> str:
        """Fly it again: with exactly the same things, or with the newest version of the vehicle and of the register."""
        with self.db.begin() as tx:
            e = records.get(tx, experiment_id)
            if e["kind"] in ("launch", "journey"):
                raise CortexaError("This flight was calculated with the old method of version 2.0. Plan it anew: the old figures cannot be carried over.")
            if e["kind"] != "flight":
                raise CortexaError("This kind of test is repeated from its own page.")
            plan = {**e["setup"]["plan"], **overrides}
            if newest and (plan.get("rocket") or {}).get("version"):
                plan["rocket"] = {**plan["rocket"], "version": assets.newest_like(tx, plan["rocket"]["version"])["id"]}
        if newest or overrides or "plan.json" not in e["files"]:
            return self.fly(project_id=e["project_id"], plan={**plan, "trial": True}, et=e["setup"]["et"], parent_id=experiment_id, mission_id=e["mission_id"])
        full = json.loads(self.store.read(e["files"]["plan.json"]))
        lock = {k: v for k, v in e["lock"].items() if k not in ("kernels", "things")} | {"kernels": self.astro.proven()}
        inputs = {"kind": "flight", "datasets": str(self.datasets), "start_et": e["setup"]["et"], "plan": full, "record": {"lock": lock, "setup": {**e["setup"], "trial": True}, "parent_id": experiment_id, "mission_id": e["mission_id"]}}
        return self.jobs.submit("flight", e["title"], inputs, project_id=e["project_id"])

    # -- the comparison with real flights -----------------------------------------------------------------------------------------
    def compare(self) -> str:
        """Textbook examples and real flights, calculated on this computer. Only when all agree do results count as checked."""
        return self.jobs.submit("reference", "Comparison with real flights and measured places", {"kind": "reference", "datasets": str(self.datasets)})

    def _checked(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        cases = (result or {}).get("cases") if state == "succeeded" else None
        books = verify.run()
        with self.db.begin() as tx:
            v = projects.get_setting(tx, "verification", {})
            if v.get("program") != __version__:
                v = {"program": __version__}
            v |= {"flight": bool(cases) and all(c["agrees"] for c in cases or []) and all(b["ok"] for b in books), "flight_results": books, "flight_cases": cases or [], "place_cases": (result or {}).get("places") or [],
                  "mars_cases": (result or {}).get("mars") or [],
                  "flight_problem": "" if cases else (result or {}).get("message") or "The comparison did not finish.", "at": now_iso()}
            projects.set_setting(tx, "verification", v)
