"""Ranges, repetition and export: each runs in a process of its own (D-90)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from cortexa.core.errors import CortexaError, NotFound
from cortexa.evidence import book, content, ranges, repeat
from cortexa.evidence.dossier import plain
from cortexa.experiments import records
from cortexa.gaps import craft_trial, trial
from cortexa.operating.service import Operations
from cortexa.proving import ledger, sealed, trials
from cortexa.proving.judges import judge, trusted, usable
from cortexa.registry import projects
from cortexa.registry.db import Database, Tx
from cortexa.registry.store import BlobStore
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

LARGEST_FILE = 60 * 1024 * 1024


class Evidence:
    def __init__(self, db: Database, store: BlobStore, jobs: Supervisor, proving: trials.Trials, operations: Operations, datasets: Path, horizons: Path, searching: Callable[[], list[dict[str, Any]]], mars: Callable[[], list[dict[str, Any]]] = lambda: []) -> None:
        self.mars = mars
        self.db, self.store, self.jobs, self.proving, self.operations, self.datasets, self.horizons, self.searching = db, store, jobs, proving, operations, datasets, horizons, searching
        jobs.register("ranges", Kind(python_worker("evidence"), timeout=1800, needs_mb=300, finish=self._ranged))
        jobs.register("export", Kind(python_worker("evidence"), timeout=3600, needs_mb=600))
        jobs.register("recheck", Kind(python_worker("evidence"), timeout=3600, needs_mb=600))

    # -- comparisons ----------------------------------------------------------------------------------------------------------
    def _verification(self, tx: Tx) -> dict[str, Any]:
        return projects.get_setting(tx, "verification", {})

    def cases(self, tx: Tx) -> list[dict[str, Any]]:
        return book.comparisons(self._verification(tx), self.operations.cases(), self.searching(), [*trial.cases(), *craft_trial.cases()], self.mars())

    def book(self) -> dict[str, Any]:
        with self.db.begin() as tx:
            v = self._verification(tx)
        return book.whole(v, self.operations.cases(), self.searching(), [*trial.cases(), *craft_trial.cases()], self.mars())

    def trust(self, version_id: str) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            v, row, found = ledger.version(tx, version_id)
            return content.trust_of(judge(row["kind"]), v, found, self.cases(tx))

    # -- ranges ------------------------------------------------------------------------------------------------------------------
    def spans(self, version_id: str, wide: dict[str, float] | None = None) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            v, row, _ = ledger.version(tx, version_id)
        j = judge(row["kind"])
        return [asdict(s) for s in ranges.inputs(j, j.KIND.clean(v["choices"]["values"]), v["choices"]["origins"], wide)]

    def range(self, version_id: str, wide: dict[str, float]) -> str:
        """The planned day and every worst case at the place, for all combinations."""
        with self.db.begin() as tx:
            v, row, _ = ledger.version(tx, version_id)
        trusted(row["kind"])
        j = judge(row["kind"])
        values, leave, said = usable(j, v["choices"]["values"])
        known = {f.id: f for f in j.KIND.fields}
        for id, w in wide.items():
            if id not in known or not 0 <= w <= 100:
                raise CortexaError("A range lies between 0 and 100.")
        without = tuple(f.id for f in j.KIND.missing(j.KIND.clean(v["choices"]["values"])))
        spans = ranges.inputs(j, values, v["choices"]["origins"], wide, without)
        day = [trials.Case("The planned day at the place", self.proving.today(j, values), values)]
        cases = [sealed.seal(trials.replace(c, leave=(*c.leave, *leave))) for c in (*day, *self.proving.worst(j, values))]
        lock = {"invention_id": row["id"], "version_id": v["id"], "version": v["number"], "digest": v["digest"], "step": "ranges"}
        inputs = {"what": "ranges", "kind": row["kind"], "spans": [asdict(s) for s in spans], "record": {"lock": lock, "setup": {"wide": wide, "said": said, "place": values.get("place")}}}
        return self.jobs.submit("ranges", f"{v['name']}, version {v['number']}: ranges", inputs, project_id=row["project_id"], files={sealed.FILE: sealed.write(cases)})

    def _ranged(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        i = json.loads((folder / "job.json").read_text())
        rec, kind, r = i["inputs"]["record"], i["inputs"]["kind"], (result or {}).get("ranges") if state == "succeeded" else None
        j = judge(kind)
        with self.db.begin() as tx:
            job = tx.need("job", id)
            kept = {sealed.FILE: self.store.put(tx, (folder / sealed.FILE).read_bytes(), "application/gzip")} if r else {}
            row = records.create(
                tx, project_id=job["project_id"], kind="ranges", title=i["title"], lock=rec["lock"], setup={"step": "Ranges", **rec["setup"]}, execution={"method": j.METHOD, "job": id, "state": state}, files=kept,
                metrics={"headline": {"combinations": r["combinations"], "holds": min(c["holds"] for c in r["cases"])}, **r} if r else {"headline": {}, "cases": []},
                outcome=r["outcome"] if r else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"), summary=r["summary"] if r else (result or {}).get("message", ""),
                fidelity="L1", evidence="E1" if r else "E0", assumptions=[*ranges.ASSUMPTIONS, *j.ASSUMPTIONS], limits=[*ranges.LIMITS, *rec["setup"]["said"], *j.LIMITS],
                event=("invention.tested", {"step": "ranges", "version": rec["lock"]["version"]}) if r else None)
            tx.update("job", id, experiment_id=row["id"])

    # -- export ----------------------------------------------------------------------------------------------------------------------
    def export(self, what: str, id: str) -> str:
        """Everything about one result in one file. It is calculated again first; the file says what came out."""
        if what not in content.MAKERS:
            raise CortexaError("That cannot be exported.")
        astro = self.operations.env.astro
        with self.db.begin() as tx:
            c = content.MAKERS[what](tx, self.store.read, id, self.cases(tx), astro.proven())
            project = ledger.version(tx, id)[1]["project_id"] if what == "invention" else tx.need("experiment", id)["project_id"]
        inputs = {"what": "export", "datasets": str(self.datasets), "horizons": str(self.horizons), "name": plain(c["title"])}
        return self.jobs.submit("export", f"{c['title']}: file for others", inputs, project_id=project, files={repeat.CONTENT: json.dumps(c, allow_nan=False).encode()})

    def file(self, job_id: str) -> tuple[str, bytes]:
        with self.db.begin() as tx:
            job = tx.need("job", job_id)
        made = sorted((self.jobs.runs / job["id"] / "outputs").glob("*.zip")) if job["kind"] == "export" else []
        if not made:
            raise NotFound("This file is not there. Export it again.")
        return made[0].name, made[0].read_bytes()

    # -- a file from someone else ----------------------------------------------------------------------------------------------------
    def check(self, body: bytes) -> str:
        c = repeat.unpack(body)
        inputs = {"what": "check", "datasets": str(self.datasets), "horizons": str(self.horizons)}
        return self.jobs.submit("recheck", f"{str(c.get('title', 'A file'))[:80]}: calculated again", inputs, files={"given.zip": body})

    def checked(self, job_id: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            job = tx.need("job", job_id)
        f = self.jobs.runs / job["id"] / "result.json"
        if job["kind"] != "recheck" or not f.exists():
            raise NotFound("There is no result of this check.")
        return json.loads(f.read_text())
