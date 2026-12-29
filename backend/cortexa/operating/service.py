"""Has an operation calculated in a process of its own and files the result as a permanent record (D-89)."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.jsonio import digest
from cortexa.core.fixed import share
from cortexa.environment.provider import Environment
from cortexa.experiments import records
from cortexa.faults import rule
from cortexa.operating import diagnosis, ledger, reference, verdicts
from cortexa.registry.db import Database
from cortexa.registry.store import BlobStore
from cortexa.unknown import field
from cortexa.unknown.questions import BY
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

FILE = "operation.json.gz"


def shown(plan: dict[str, Any]) -> dict[str, Any]:
    """A plan without what is hidden in it."""
    return {k: x for k, x in plan.items() if k != "nature"} | {"parts": [{**p, "values": {k: x for k, x in p["values"].items() if k not in ("soil", "soil_density")}} for p in plan["parts"]]}


class Operations:
    def __init__(self, db: Database, store: BlobStore, jobs: Supervisor, environment: Environment, datasets: Path, horizons: Path) -> None:
        self.db, self.store, self.jobs, self.env, self.datasets, self.horizons = db, store, jobs, environment, datasets, horizons
        self._cases: list[dict[str, Any]] | None = None
        jobs.register("operation", Kind(python_worker("operate"), timeout=900, needs_mb=600, finish=self._finish))
        jobs.register("cause", Kind(python_worker("operate"), timeout=900, needs_mb=600, finish=self._found))

    # -- the published cases ---------------------------------------------------------------------------------------------
    def cases(self) -> list[dict[str, Any]]:
        if self._cases is None:
            self._cases = [c.as_dict() for c in reference.cases(self.env.astro, self.env.mars)]
        return self._cases

    def trusted(self) -> None:
        wrong = [c["name"] for c in self.cases() if not c["agrees"]]
        if wrong:
            raise CortexaError("The calculation does not reproduce its published cases on this computer, so it may not judge a plan: " + "; ".join(wrong) + ".")

    # -- a run -----------------------------------------------------------------------------------------------------------------
    def _submit(self, kind: str, title: str, p: dict[str, Any], project_id: str, lock: dict[str, Any], **more: Any) -> str:
        v = p["values"]
        if self.env.horizons.known(v["body"]):
            self.env.horizons.at(v["body"], v["lat"], v["lon"])  # kept on the disk, where the worker finds it
        return self.jobs.submit(kind, title, {"what": "find" if kind == "cause" else "run", "datasets": str(self.datasets), "horizons": str(self.horizons), "plan": p, "record": {"lock": lock}, **more}, project_id=project_id)

    def run(self, id: str) -> str:
        self.trusted()
        with self.db.begin() as tx:
            row = ledger.full(tx, id)
        if row["lacking"]:
            raise CortexaError("This plan cannot be calculated yet. " + " ".join(row["lacking"]))
        lock = {"operation_id": id, "digest": digest(row["plan"]), "kernels": self.env.astro.proven(), "parts": [p["source"] for p in row["plan"]["parts"]]}
        with self.db.begin() as tx:
            key = rule.key(tx)
        return self._submit("operation", row["name"], self._natural(row["plan"], id, key), row["project_id"], lock)

    def _natural(self, p: dict[str, Any], id: str, key: str) -> dict[str, Any]:
        """The plan with what the owner cannot know: when its machines fail, and the true ground, if it is to count (D-124, D-125). The browser never receives it."""
        v = p["values"]
        if v.get("grows") != "yes":
            return p
        out = {**p, "nature": {"seed": f"{share(key, 'base', id):.12f}"}}
        if v.get("truth") != "yes":
            return out

        def true(question: str) -> float:
            return field.truth(key, v["body"], question, v["lat"], v["lon"])
        parts = []
        dark = v["body"] == "moon" and self.env.shadow.at(v["lat"], v["lon"])
        for part in p["parts"]:
            x = dict(part["values"])
            if part["kind"] == "rover":
                x["soil"] = {"friction": true("friction"), "cohesion": true("cohesion") * 1000, "stiffness": true("stiffness") / BY[(v["body"], "stiffness")].mid, "rolling": true("rolling") / 100}
            if part["kind"] == "habitat":
                x["soil_density"] = true("density") * 1000
            if v["body"] == "mars" and part["kind"] == "power" and x.get("source") == "solar":
                x["dust"] = true("dust")
            if part["kind"] == "plant":
                if x["process"] in ("ice", "sabatier") and (v["body"] == "mars" or dark):
                    x["ice"] = true("water")
                if x["process"] == "soil" and v["body"] == "moon":
                    x["yields"] = min(x["yields"] * true("yield"), 45.0)
            parts.append({**part, "values": x})
        return {**out, "parts": parts}

    def result(self, id: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            e = records.get(tx, id)
            if e["kind"] != "operation":
                raise CortexaError("That is no run of an operation.")
            found = [c for c in tx.rows("experiment", order="created_at", desc=True, project_id=e["project_id"], kind="cause", parent_id=id)]
        body = json.loads(gzip.decompress(self.store.read(e["files"][FILE]))) if FILE in e["files"] else None
        return {"id": e["id"], "operation_id": e["lock"]["operation_id"], "title": e["title"], "created_at": e["created_at"], "verdict": e["verdict"], "outcome": e["outcome"], "assessment": e["assessment"],
                "plan": shown(e["setup"]["plan"]), "result": body, "cause": found[0]["metrics"]["found"] if found and found[0]["metrics"].get("found") else None}

    def _finish(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        spec = json.loads((folder / "job.json").read_text())
        p, made = spec["inputs"]["plan"], folder / "outputs" / FILE
        done = state == "succeeded" and made.exists()
        body = json.loads(gzip.decompress(made.read_bytes())) if done else {}
        with self.db.begin() as tx:
            job = tx.need("job", id)
            files = {FILE: self.store.put(tx, made.read_bytes(), "application/gzip")} if done else {}
            v = p["values"]
            row = records.create(
                tx, project_id=job["project_id"], kind="operation", title=spec["title"], lock=spec["inputs"]["record"]["lock"], setup={"plan": p},
                execution={"solver": "Cortexa operations", "job": id, "state": state}, files=files,
                metrics={"headline": {"days": p["days"], "people": v.get("people"), "checks": len(body.get("checks", [])), "failed": sum(1 for c in body.get("checks", []) if c["passes"] is False)}},
                outcome=(result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"), summary=(result or {}).get("summary") or (result or {}).get("message", ""),
                fidelity="L1", evidence="E1" if done else "E0", assumptions=verdicts.ASSUMPTIONS, limits=verdicts.LIMITS,
                event=("operation.run", {"operation_id": spec["inputs"]["record"]["lock"]["operation_id"], "days": p["days"], "place": v.get("place")}) if done else None)
            tx.update("job", id, experiment_id=row["id"])

    # -- the search for a cause ---------------------------------------------------------------------------------------------------
    def find(self, run_id: str) -> str:
        r = self.result(run_id)
        if r["result"] is None:
            raise CortexaError("This run has no measured values.")
        # what the owner has set is a fault like any other here: the search is told of none
        p = {**r["plan"], "faults": []}
        return self._submit("cause", f"{r['title']}: search for the cause", p, self._project(run_id), {"operation_id": r["operation_id"], "run_id": run_id, "digest": digest(p)}, readings=r["result"]["readings"])

    def _project(self, run_id: str) -> str:
        with self.db.begin() as tx:
            return tx.need("experiment", run_id)["project_id"]

    def _found(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        spec = json.loads((folder / "job.json").read_text())
        lock = spec["inputs"]["record"]["lock"]
        found = (result or {}).get("found") if state == "succeeded" else None
        with self.db.begin() as tx:
            job = tx.need("job", id)
            row = records.create(
                tx, project_id=job["project_id"], kind="cause", title=spec["title"], lock=lock, setup={"plan": spec["inputs"]["plan"]}, execution={"solver": "Cortexa operations", "job": id, "state": state},
                metrics={"headline": {}, "found": found}, outcome="within_limits" if found else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"),
                summary=found["text"] if found else (result or {}).get("message", ""), fidelity="L1", evidence="E1" if found else "E0", parent_id=lock["run_id"],
                assumptions=["The instruments err by no more than the step to which each value is rounded."], limits=diagnosis.LIMITS)
            tx.update("job", id, experiment_id=row["id"])
