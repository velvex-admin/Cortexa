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
from cortexa.flight.voyage import EQUATOR, NAMES
from cortexa.industry.register import register
from cortexa.registry import assets, projects
from cortexa.registry.db import Database, Tx
from cortexa.registry.store import BlobStore
from cortexa.simulation import stations, verify
from cortexa.simulation.fleet import Fleet
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

LOW = {"earth": 12e3, "moon": 14e3, "mars": 25e3}  # no mountain reaches higher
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
    most = ((e or {}).get("figures", {}).get("payload_leo_kg") or {}).get("value")
    if not most or rocket.get("ship") or plan.get("resume") or (plan.get("pad") or {}).get("world") != "earth":
        return []
    load = sum(float(c.get("dry_kg") or 0) + float(c.get("propellant_kg") or 0) for c in plan.get("craft") or []) or float(plan.get("payload_kg") or 0)
    if load <= 1.01 * most:
        return []
    return [f"{e['name']} carries {load:,.0f} kg here. Its makers state at most {most:,.0f} kg to a low orbit. The calculation allows more, because figures of its stages are outside estimates and nothing is held back; the published limit is the better guide."]


class Flights:
    def __init__(self, db: Database, store: BlobStore, jobs: Supervisor, astro: Astronomy, environment: Environment, fleet: Fleet, datasets: Path) -> None:
        self.db, self.store, self.jobs, self.astro, self.environment, self.fleet, self.datasets = db, store, jobs, astro, environment, fleet, datasets
        jobs.register("flight", Kind(python_worker("flight"), timeout=1200, needs_mb=450, finish=self._finish))
        jobs.register("reference", Kind(python_worker("flight"), timeout=1200, needs_mb=300, finish=self._checked))

    # -- asking for one ----------------------------------------------------------------------------------------------------
    def fly(self, *, project_id: str, plan: dict[str, Any], et: float | None = None, parent_id: str | None = None, mission_id: str | None = None) -> str:
        """`plan` names things (a rocket of the register, a pad, a craft in orbit); here they are looked up and written out in full."""
        with self.db.begin() as tx:
            tx.need("project", project_id)
            full, lock, uses = self._look_up(tx, plan)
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
        setup = {"plan": plan, "et": start, "uses": uses, "arrangement": frozen.ARRANGEMENT, "payload_kg": sum(float(p.get("dry_kg") or 0) + float(p.get("propellant_kg") or 0) for p in full["craft"]) if full.get("craft") else full.get("payload_kg")}
        inputs = {"kind": "flight", "datasets": str(self.datasets), "start_et": start, "plan": full, "record": {"lock": lock, "setup": setup, "parent_id": parent_id, "mission_id": mission_id}}
        return self.jobs.submit("flight", title, inputs, project_id=project_id)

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
            full["craft"].append(dict(part))
        if plan.get("resume"):
            c = self.fleet.craft(tx, str(plan["resume"]))
            uses.append(c["id"])
            full["resume"] = c["craft"]
            lock["vehicle"] = {"name": c["name"], "craft": c["id"]}
        else:
            full["rocket"], lock["vehicle"] = self._rocket(tx, plan.get("rocket") or {})
            pad = self.place(tx, plan.get("pad") or {})
            full["pad"] = pad
            lock["site"] = {"id": pad.get("site"), "name": pad["name"], "body": pad["world"], "latitude": pad["latitude"], "longitude": pad["longitude"], "elevation": pad["height"],
                            "place": pad.get("place"), "pad": pad.get("pad")}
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
        return full, lock, uses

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
            out = {"entry": e, "engines": engines}
            lock = {"name": e["name"], "register": e["id"], "fingerprint": digest(e)} | ({"without": off} if off else {})
        else:
            raise CortexaError("Choose a rocket.")
        if keep := {str(int(k)): float(v) for k, v in (spec.get("keep") or {}).items()}:
            out["keep"], lock["keep_kg"] = keep, keep
        if ship := spec.get("ship"):  # the last stage is itself a craft that goes on
            out["ship"] = lock["ship"] = {k: v for k, v in ship.items() if k in ("name", "look", "dry_kg", "least", "model", "basis")}
        if spec.get("fault"):
            out["fault"] = {"stage": int(spec["fault"].get("stage", 0)), "share": float(spec["fault"].get("share", 0.5))}
        return out, lock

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
            if p.get("pad"):
                pad = next((x for x in e.get("pads", []) if x["id"] == p["pad"]), None)
                if pad is None or "lat" not in pad:
                    raise CortexaError(f"The position of that pad at {e['name']} is not known.")
                out |= {"pad": pad["id"], "name": pad["name"], "latitude": pad["lat"], "longitude": pad["lon"]}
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
        if out["height"] is None:
            g = self.environment.ground(out["world"], out["latitude"], out["longitude"])
            out["height"] = round(g["height"], 1) if g else 0.0
        return out

    # -- filing it ------------------------------------------------------------------------------------------------------------
    def _finish(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        spec = json.loads((folder / "job.json").read_text())
        i, rec = spec["inputs"], spec["inputs"]["record"]
        f = (result or {}).get("flight") if state == "succeeded" else None
        warnings: list[str] = []
        if f:
            outcome, summary = result["outcome"], result["summary"]  # type: ignore[index]
            struck = self.under_ground(f) if f["ok"] else ""
            if struck:
                outcome, summary, f["ok"], f["why"], f["kind"] = "exceeds_limit", struck, False, struck, "ground"
            warnings = [*f["notes"], *overload(i["plan"]), *(f"{p['seen']} {p['text'].replace('lies within', 'does not lie within', 1)}" for p in gates.points({"lock": rec["lock"], "setup": rec["setup"]}, f) if p["state"] == "open")]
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
                    tx, **common, warnings=warnings, outcome=outcome, summary=summary, files=self._attach(tx, {"flight.json": f, "plan.json": i["plan"]}),
                    metrics={"headline": headline(f, rec["setup"]), "orbit": f.get("orbit") and {k: v for k, v in f["orbit"].items() if k != "path"}, "marks": f["marks"], "steps": [f["steps_done"], len(i["plan"]["steps"])],
                             "left": [{"name": k, **v} for k, v in f["left"].items()] if f["ok"] else []},
                    event=("flight.flown", {"body": body, "body_name": self.astro.body(body).name, "site": site["name"] if site else NAMES[body], "site_id": site["id"] if site else None, "vehicle": rec["lock"]["vehicle"]["name"]}))
            tx.update("job", id, experiment_id=row["id"])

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
            return self.fly(project_id=e["project_id"], plan=plan, et=e["setup"]["et"], parent_id=experiment_id, mission_id=e["mission_id"])
        full = json.loads(self.store.read(e["files"]["plan.json"]))
        lock = {k: v for k, v in e["lock"].items() if k != "kernels"} | {"kernels": self.astro.proven()}
        inputs = {"kind": "flight", "datasets": str(self.datasets), "start_et": e["setup"]["et"], "plan": full, "record": {"lock": lock, "setup": e["setup"], "parent_id": experiment_id, "mission_id": e["mission_id"]}}
        return self.jobs.submit("flight", e["title"], inputs, project_id=e["project_id"])

    # -- the comparison with real flights -----------------------------------------------------------------------------------------
    def compare(self) -> str:
        """Textbook examples and real flights, calculated on this computer. Only when all agree do results count as checked."""
        return self.jobs.submit("reference", "Comparison with real flights", {"kind": "reference", "datasets": str(self.datasets)})

    def _checked(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        cases = (result or {}).get("cases") if state == "succeeded" else None
        books = verify.run()
        with self.db.begin() as tx:
            v = projects.get_setting(tx, "verification", {})
            if v.get("program") != __version__:
                v = {"program": __version__}
            v |= {"flight": bool(cases) and all(c["agrees"] for c in cases or []) and all(b["ok"] for b in books), "flight_results": books, "flight_cases": cases or [],
                  "flight_problem": "" if cases else (result or {}).get("message") or "The comparison did not finish.", "at": now_iso()}
            projects.set_setting(tx, "verification", v)


def headline(f: dict[str, Any], setup: dict[str, Any]) -> dict[str, Any]:
    """The figures that are compared from flight to flight."""
    out: dict[str, Any] = {}
    if r := f.get("rocket"):
        out |= {"liftoff_mass": r["mass_kg"], "payload_kg": r["payload_kg"], "ideal_speed": r["ideal_ms"], "thrust_to_weight": r["push"]}
    if c := f.get("climb"):
        out |= {"margin": c["margin_ms"], "propellant_left": c["margin_kg"], "max_q": c["peak_q"], "max_g": c["peak_g"], "climb_s": c["seconds"], **{f"loss_{k}": v for k, v in c["losses"].items() if k != "ideal"}}
    if f["ledger"]:
        out |= {"burns": len(f["ledger"]), "burnt_speed": round(sum(x["speed_ms"] for x in f["ledger"]), 1), "burnt_kg": round(sum(x["burnt_kg"] for x in f["ledger"]), 1)}
    if e := f["marks"].get("entry"):
        out |= {"entry_speed": e["speed_ms"], "entry_slope": e["slope_deg"], "entry_g": e["peak_g"]}
    if p := f["marks"].get("landing"):
        out |= {k: v for k, v in (("touch_speed", p.get("speed_ms")), ("miss", p.get("miss_m")), ("landing_spare", p.get("spare_kg"))) if v is not None}
    out["took_s"] = f["took_s"]
    return {k: v for k, v in out.items() if not isinstance(v, float) or math.isfinite(v)}
