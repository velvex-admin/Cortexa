"""Stress tests of a pressurised tank (D-30). The solver is an optional pack, installed on first use."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cortexa.core.errors import CortexaError, Unavailable
from cortexa.core.settings import PROGRAM_ROOT
from cortexa.experiments import records
from cortexa.registry import projects
from cortexa.registry.db import Database
from cortexa.registry.store import BlobStore
from cortexa.simulation.jobs import Kind, Supervisor

PACK = PROGRAM_ROOT / ".pixi" / "envs" / "stress"

# Typical room-temperature values, not design allowables. Sources are named with each.
MATERIALS: dict[str, dict[str, Any]] = {
    "al-6061": {"name": "Aluminium 6061-T6", "youngs": 68.9e9, "poisson": 0.33, "yield": 276e6, "density": 2700,
                "source": "Typical values, The Aluminum Association / ASM"},
    "al-2219": {"name": "Aluminium 2219-T87", "youngs": 73.1e9, "poisson": 0.33, "yield": 395e6, "density": 2840,
                "source": "Typical values, ASM"},
    "ss-304l": {"name": "Stainless steel 304L", "youngs": 193e9, "poisson": 0.29, "yield": 210e6, "density": 8000,
                "source": "Typical values, ASM"},
    "ti-6al-4v": {"name": "Titanium Ti-6Al-4V", "youngs": 113.8e9, "poisson": 0.342, "yield": 880e6, "density": 4430,
                  "source": "Typical values, ASM"},
}


class StressTests:
    def __init__(self, db: Database, store: BlobStore, jobs: Supervisor) -> None:
        self.db, self.store, self.jobs = db, store, jobs
        self._register()

    @property
    def installed(self) -> bool:
        return (PACK / "bin" / "ccx").exists() and (PACK / "bin" / "python").exists()

    def _register(self) -> None:
        worker = Path(__file__).resolve().parents[1] / "workers" / "stress.py"
        self.jobs.register("stress", Kind(
            [str(PACK / "bin" / "python"), str(worker)], timeout=900, needs_mb=900,
            environment={"PATH": f"{PACK / 'bin'}:/usr/bin:/bin", "CONDA_PREFIX": str(PACK), "LD_LIBRARY_PATH": ""},
            finish=self._finish))

    def test_tank(self, *, project_id: str, radius: float, length: float, wall: float, pressure: float, material: str,
                  safety: float = 1.5, title: str = "Pressurised tank", parent_id: str | None = None) -> str:
        if not self.installed:
            raise Unavailable("The stress-test tools are not installed yet.")
        if material not in MATERIALS:
            raise CortexaError("Choose a material from the list.")
        if not (0.05 <= radius <= 10 and radius <= length <= 60 and 0.0005 <= wall <= radius * 0.5 and 1e3 <= pressure <= 1e8):
            raise CortexaError("Those sizes are outside what this test can do.")
        if radius / wall > 400:
            raise CortexaError("A wall that thin compared with the tank would need another method. Make it thicker.")
        with self.db.begin() as tx:
            tx.need("project", project_id)
        m = MATERIALS[material]
        setup = {"radius_m": radius, "length_m": length, "wall_m": wall, "pressure_pa": pressure, "material": material,
                 "safety_factor": safety}
        inputs = {"shape": "tank", **setup, "youngs": m["youngs"], "poisson": m["poisson"], "yield": m["yield"],
                  "record": {"setup": setup, "lock": {"material": m}, "parent_id": parent_id}}
        return self.jobs.submit("stress", title, inputs, project_id=project_id)

    def verify(self, project_id: str) -> str:
        """The benchmark this test must reproduce: a thick cylinder, Lamé's exact answer."""
        inputs = {"shape": "lame", "radius_m": 0.1, "length_m": 0.05, "wall_m": 0.1, "pressure_pa": 100e6, "youngs": 210e9,
                  "poisson": 0.3, "yield": 1e9, "safety_factor": 1.0, "record": None}
        return self.jobs.submit("stress", "Checking the stress tools", inputs, project_id=project_id)

    def _finish(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        spec = json.loads((folder / "job.json").read_text())
        i, rec = spec["inputs"], spec["inputs"]["record"]
        if rec is None:
            with self.db.begin() as tx:
                v = projects.get_setting(tx, "verification", {})
                ok = state == "succeeded" and bool(result and result["check"]["ok"])
                projects.set_setting(tx, "verification", {**v, "stress": ok, "stress_results": (result or {}).get("check")})
            return
        from cortexa.simulation.flights import evidence

        with self.db.begin() as tx:
            job = tx.need("job", id)
            files: dict[str, str] = {}
            for f in sorted((folder / "outputs").iterdir()):
                if f.suffix in (".vtu", ".json", ".inp"):
                    files[f.name] = self.store.put(tx, f, "application/json" if f.suffix == ".json" else "application/octet-stream")
            r = result or {}
            outcome = r.get("outcome") or (records.JOB_TO_OUTCOME.get(state, "unclassified_failure") if state != "succeeded" else "unclassified_failure")
            head = r.get("headline", {})
            row = records.create(
                tx, project_id=job["project_id"], kind="stress", title=spec["title"], lock=rec["lock"], setup=rec["setup"],
                execution={"solver": r.get("solver", "CalculiX"), "job": id, "state": state, "mesh": r.get("mesh")},
                metrics={"headline": head, "levels": r.get("levels")}, outcome=outcome,
                summary=r.get("summary") or r.get("message", ""), fidelity="L2",
                evidence=evidence(tx, "stress") if r.get("converged") else "E0",
                assumptions=["The wall is one even material with typical strength, not a guaranteed value.",
                             "Pressure is steady; the metal stays elastic.",
                             "The tank is a cylinder with round ends, free of supports, pipes and welds."],
                limits=["Buckling, fatigue, heat and welds are not considered.", "Not for judging real hardware."],
                files=files, parent_id=rec["parent_id"],
                event=("stress.tested", {}))
            tx.update("job", id, experiment_id=row["id"])
