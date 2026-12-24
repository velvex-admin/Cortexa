"""Sets up launches and journeys, and files their results as permanent records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cortexa import __version__
from cortexa.astro import frozen
from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError
from cortexa.environment.provider import Environment, duration
from cortexa.experiments import records
from cortexa.registry import assets, projects
from cortexa.registry.db import Database, Tx
from cortexa.registry.store import BlobStore
from cortexa.simulation.flight.ascent import Rocket
from cortexa.simulation.flight.run import low_orbit
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

LAUNCH_ASSUMPTIONS = [
    "The rocket is treated as a single point with mass, thrust and drag.",
    "Air is the average for the height; no wind or weather.",
    "Drag follows a generic curve for slender rockets.",
    "Engines run at full power until a stage is empty.",
]
LIMITS = ["Steering errors, heating and bending are not considered.",
          "Results are for study and comparison inside Cortexa, not for real launches."]
JOURNEY_ASSUMPTIONS = [
    "Both ends are low circular orbits; launch and landing are separate.",
    "Burns are instant. Between burns only the central body pulls on the ship.",
    "Positions of the worlds come from NASA ephemerides.",
]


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


class Flights:
    def __init__(self, db: Database, store: BlobStore, jobs: Supervisor, astro: Astronomy, environment: Environment,
                 datasets: Path) -> None:
        self.db, self.store, self.jobs, self.astro, self.environment, self.datasets = db, store, jobs, astro, environment, datasets
        jobs.register("launch", Kind(python_worker("flight"), timeout=180, needs_mb=250, finish=self._finish))
        jobs.register("journey", Kind(python_worker("flight"), timeout=300, needs_mb=300, finish=self._finish))

    # -- launches -----------------------------------------------------------------
    def launch(self, *, site_id: str, version_id: str, et: float, payload_kg: float | None = None,
               altitude_m: float | None = None, inclination_deg: float | None = None, parent_id: str | None = None,
               mission_id: str | None = None, fault: dict[str, Any] | None = None, cargo_version_id: str | None = None) -> str:
        with self.db.begin() as tx:
            site = tx.need("site", site_id)
            v = tx.need("asset_version", version_id)
            facts = v["properties"].get("facts", {})
            lock = {"vehicle": version_lock(tx, version_id)}
            if cargo_version_id:
                lock["cargo"] = version_lock(tx, cargo_version_id)
                aboard = tx.need("asset_version", cargo_version_id)["properties"].get("facts", {}).get("mass_kg")
                payload_kg = float(aboard) if aboard else payload_kg
        if not facts.get("stages"):
            raise CortexaError("That design has no engine figures, so it cannot fly.")
        Rocket.from_facts(facts, payload_kg)  # checks the figures are all there
        fault = _fault(fault, facts["stages"])
        body = site["body"]
        c = self.astro.constants(body)
        snapshot = self.environment.report(body, site["latitude"], site["longitude"],
                                           frozen.ground_time(self.astro, body, et, site["longitude"]), full=False)
        lock |= {
            "site": {k: site[k] for k in ("id", "name", "body", "latitude", "longitude", "elevation", "frame")},
            "environment": snapshot.as_dict(), "kernels": self.astro.proven(),
        }
        setup = {"et": et, "utc": self.astro.utc(et),
                 "payload_kg": facts["payload_kg"] if payload_kg is None else payload_kg,
                 "altitude_m": altitude_m or low_orbit(body, c["equatorial_radius"])[1], "inclination_deg": inclination_deg,
                 "fault": fault, "arrangement": frozen.ARRANGEMENT}
        inputs = {
            "kind": "launch", "body": {"id": body, **c}, "vehicle": facts, "rotation": self.astro.rotation(body, et).tolist(),
            "site": {"latitude": site["latitude"], "longitude": site["longitude"], "elevation": site["elevation"] or 0.0},
            "payload_kg": setup["payload_kg"], "altitude_m": setup["altitude_m"], "inclination_deg": inclination_deg, "mishap": fault,
            "record": {"lock": lock, "setup": setup, "parent_id": parent_id, "mission_id": mission_id,
                       "body_name": self.astro.body(body).name, "facts": {k: facts.get(k) for k in ("stages",)}},
        }
        return self.jobs.submit("launch", f"{lock['vehicle']['name']} from {site['name']}", inputs, project_id=site["project_id"])

    # -- journeys -------------------------------------------------------------------
    def journey(self, *, project_id: str, origin: str, target: str, version_id: str | None = None,
                payload_kg: float | None = None, parent_id: str | None = None, mission_id: str | None = None) -> str:
        a, b = self.astro.body(origin), self.astro.body(target)
        if origin == target:
            raise CortexaError("Choose two different worlds.")
        with self.db.begin() as tx:
            tx.need("project", project_id)
        lock: dict[str, Any] = {"kernels": self.astro.proven()}
        earliest_et = self.astro.et(frozen.ARRANGEMENT)
        # from the standing arrangement the Moon and Mars are left for at once; the way home from Mars waits for its real window
        span_s = None if origin == "mars" and target == "earth" else 3 * 86400.0
        ship = None
        if version_id:
            with self.db.begin() as tx:
                facts = tx.need("asset_version", version_id)["properties"].get("facts", {})
                lock["vehicle"] = version_lock(tx, version_id)
            if not facts.get("stages"):
                raise CortexaError("That design has no engine figures, so it cannot fly.")
            ship = {"speed": Rocket.from_facts(facts, payload_kg).ideal_speed(),
                    "payload_kg": facts["payload_kg"] if payload_kg is None else payload_kg}
        setup = {"origin": origin, "target": target, "earliest_et": earliest_et, "earliest_utc": self.astro.utc(earliest_et),
                 "ship": ship, "arrangement": frozen.ARRANGEMENT}
        inputs = {"kind": "journey", "origin": origin, "target": target, "earliest_et": earliest_et, "span_s": span_s,
                  "datasets": str(self.datasets),
                  "record": {"lock": lock, "setup": setup, "parent_id": parent_id, "mission_id": mission_id,
                             "names": [a.name, b.name]}}
        return self.jobs.submit("journey", f"{a.name} to {b.name}", inputs, project_id=project_id)

    # -- filing the result ----------------------------------------------------------------
    def _finish(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        spec = json.loads((folder / "job.json").read_text())
        i, rec = spec["inputs"], spec["inputs"]["record"]
        launch = i["kind"] == "launch"
        with self.db.begin() as tx:
            job = tx.need("job", id)
            common: dict[str, Any] = {
                "project_id": job["project_id"], "kind": i["kind"], "title": spec["title"], "lock": rec["lock"],
                "setup": rec["setup"], "fidelity": "L1", "evidence": evidence(tx, "flight"), "parent_id": rec["parent_id"],
                "mission_id": rec["mission_id"], "execution": {"solver": "Cortexa flight", "job": id, "state": state},
                "assumptions": LAUNCH_ASSUMPTIONS if launch else JOURNEY_ASSUMPTIONS, "limits": LIMITS,
                "site_id": rec["lock"]["site"]["id"] if launch else None,
            }
            if state != "succeeded" or not result:
                outcome = (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure")
                row = records.create(tx, **common, metrics={"headline": {}}, outcome=outcome,
                                     summary=(result or {}).get("message", ""))
            elif launch:
                row = self._file_launch(tx, common, rec, result["flight"])
            else:
                row = self._file_journey(tx, common, rec, result["journey"])
            tx.update("job", id, experiment_id=row["id"])

    def _attach(self, tx: Tx, name: str, data: Any) -> dict[str, str]:
        blob = self.store.put(tx, json.dumps(data, separators=(",", ":")).encode(), "application/json")
        return {name: blob}

    def _file_launch(self, tx: Tx, common: dict[str, Any], rec: dict[str, Any], f: dict[str, Any]) -> dict[str, Any]:
        head: dict[str, Any] = {"boost": f["ground_speed"], "liftoff_mass": f["liftoff_mass"], "ideal_speed": f["ideal_speed"],
                                "thrust_to_weight": f["thrust_to_weight"], "payload_kg": rec["setup"]["payload_kg"]}
        if f["impossible"]:
            summary = f["impossible"]
        else:
            head |= {"margin": f["margin"], "max_q": f["max_q"], "max_g": f["max_g"], "duration": f["duration"],
                     "propellant_left": f["propellant_left"], **{f"loss_{k}": v for k, v in f["losses"].items()}}
            km = rec["setup"]["altitude_m"] / 1000
            summary = (f"Reaches a {km:.0f} km orbit with {f['margin']:,.0f} m/s to spare" if f["reached"]
                       else "No path was found, although the rocket still had propellant. That is a limit of this calculation, not of the rocket"
                       if f.get("gave_up") else f"Falls short of orbit by about {-f['margin']:,.0f} m/s")
            if m := f.get("mishap"):
                summary = _tell(m, rec["facts"]["stages"], summary)
        body = rec["lock"]["site"]["body"]
        early = (f.get("steering") or {}).get("first_stage_burnt")
        notes = [f"The first stage was let go with {(1 - early) * 100:.0f}% of its propellant unused; burning it all would have thrown the rocket too high."] if early else []
        return records.create(
            tx, **common, warnings=notes, metrics={"headline": head, "orbit": f.get("orbit"), "steering": f.get("steering"), "mishap": f.get("mishap")},
            outcome="within_limits" if f["reached"] else "not_converged" if f.get("gave_up") else "exceeds_limit", summary=summary,
            files=self._attach(tx, "flight.json", f),
            event=("flight.flown", {"body": body, "body_name": rec["body_name"], "site": rec["lock"]["site"]["name"],
                                    "site_id": rec["lock"]["site"]["id"], "vehicle": rec["lock"]["vehicle"]["name"]}))

    def _file_journey(self, tx: Tx, common: dict[str, Any], rec: dict[str, Any], j: dict[str, Any]) -> dict[str, Any]:
        ship, need = rec["setup"]["ship"], j["first_burn"] + j["second_burn"]
        head = {"first_burn": j["first_burn"], "second_burn": j["second_burn"], "total": need, "flight_s": j["flight_s"]}
        leave, arrive = self.astro.utc(j["depart_et"]), self.astro.utc(j["arrive_et"])
        summary = f"Leave {day(leave)}, arrive {day(arrive)}: {duration(j['flight_s'])}"
        outcome = "within_limits"
        if ship:
            head |= {"ship_speed": ship["speed"], "margin": ship["speed"] - need}
            if ship["speed"] < need:
                outcome = "exceeds_limit"
                summary = f"The ship is {need - ship['speed']:,.0f} m/s short of what the trip needs"
            else:
                summary += f", with {ship['speed'] - need:,.0f} m/s to spare"
        return records.create(
            tx, **common, outcome=outcome, summary=summary, files=self._attach(tx, "journey.json", j),
            metrics={"headline": head, "depart_utc": leave, "arrive_utc": arrive, "depart_et": j["depart_et"], "arrive_et": j["arrive_et"]},
            event=("transfer.planned", {"origin": j["origin"], "target": j["target"], "target_name": rec["names"][1],
                                        "origin_name": rec["names"][0]}))

    def repeat(self, experiment_id: str, *, newest: bool, overrides: dict[str, Any]) -> str:
        """Fly it again: with exactly the same things, or with the newest version of the vehicle."""
        with self.db.begin() as tx:
            e = tx.need("experiment", experiment_id)
            vehicle = e["lock"].get("vehicle")
            version = vehicle["version_id"] if vehicle else None
            if newest and vehicle:
                version = assets.newest_like(tx, vehicle["version_id"])["id"]
        s = e["setup"]
        if e["kind"] == "launch":
            return self.launch(site_id=overrides.get("site_id") or e["site_id"], version_id=version, et=overrides.get("et") or s["et"],
                               payload_kg=overrides.get("payload_kg", s["payload_kg"]), altitude_m=overrides.get("altitude_m", s["altitude_m"]),
                               inclination_deg=overrides.get("inclination_deg", s["inclination_deg"]), parent_id=experiment_id,
                               mission_id=e["mission_id"], fault=s.get("fault"), cargo_version_id=(e["lock"].get("cargo") or {}).get("version_id"))
        if e["kind"] == "journey":
            return self.journey(project_id=e["project_id"], origin=s["origin"], target=s["target"], version_id=version,
                                payload_kg=(s["ship"] or {}).get("payload_kg"), parent_id=experiment_id, mission_id=e["mission_id"])
        raise CortexaError("This kind of test is repeated from its own page.")


def _fault(f: dict[str, Any] | None, stages: list[dict[str, Any]]) -> dict[str, Any] | None:
    """A failure the owner has chosen to test: one engine of one stage stops part of the way through its burn."""
    if not f:
        return None
    stage, share = int(f.get("stage", 0)), float(f.get("share", 0.5))
    if not 0 <= stage < len(stages) or not 0.01 <= share <= 0.99:
        raise CortexaError("Choose a stage of this rocket and a moment within its burn for the engine to stop.")
    return {"kind": "engine_out", "stage": stage, "share": share}


def _tell(m: dict[str, Any], stages: list[dict[str, Any]], otherwise: str) -> str:
    """What the chosen failure led to."""
    name = stages[m["stage"]].get("name", "The rocket")
    rest = "no engine was left" if not m["left"] else "one engine was left" if m["left"] == 1 else f"{m['left']} engines carried on"
    return f"Chosen failure: one engine of {name[0].lower() + name[1:]} stops {m['t']:.0f} s after lift-off; {rest}. {otherwise}"


def day(iso: str) -> str:
    """2026-12-29T... as 29 December 2026."""
    y, m, d = iso[:10].split("-")
    months = "January February March April May June July August September October November December".split()
    return f"{int(d)} {months[int(m) - 1]} {y}"
