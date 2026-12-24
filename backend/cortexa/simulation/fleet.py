"""What the owner has put into orbit and left there (D-75). Read from the records of launches that reached orbit."""

from __future__ import annotations

import json
from typing import Any

from cortexa.astro.bodies import BODIES
from cortexa.registry import assets, projects
from cortexa.registry.db import Database
from cortexa.registry.store import BlobStore

MOST = 80


class Fleet:
    def __init__(self, db: Database, store: BlobStore) -> None:
        self.db, self.store = db, store
        self._paths: dict[str, dict[str, Any]] = {}

    def listing(self, project_id: str | None = None) -> list[dict[str, Any]]:
        out = []
        with self.db.begin() as tx:
            gone = set(projects.get_setting(tx, "fleet_retired", []))
            names = projects.get_setting(tx, "fleet_names", {})
            away = {p["id"] for p in tx.rows("project", status="archived")}
            for e in tx.rows("experiment", order="created_at", desc=True, kind="launch", verdict="holds"):
                if e["id"] in gone or e["project_id"] in away or e["lock"]["site"]["body"] not in BODIES or (project_id and e["project_id"] != project_id) or not e["setup"].get("payload_kg"):
                    continue
                blob = next((f["blob_hash"] for f in tx.rows("experiment_file", experiment_id=e["id"]) if f["path"] == "flight.json"), None)
                p = self._path(e["id"], blob) if blob else None
                if not p:
                    continue
                cargo = e["lock"].get("cargo")
                out.append({
                    "id": e["id"], "name": names.get(e["id"]) or (cargo["name"] if cargo else f"Cargo of {e['lock']['vehicle']['name']}"), "project_id": e["project_id"],
                    "body": e["lock"]["site"]["body"], "vehicle": e["lock"]["vehicle"]["name"], "from": e["lock"]["site"]["name"], "payload_kg": e["setup"]["payload_kg"],
                    "since_et": e["setup"]["et"] + p["after_s"], "launched_et": e["setup"]["et"], "period_s": p["seconds"], "path": p["path"], "altitude_m": e["setup"]["altitude_m"],
                    "inclination_deg": (e["metrics"].get("orbit") or {}).get("inclination_deg"), "cargo_version_id": cargo["version_id"] if cargo else None,
                    "display": assets.file_of(tx, cargo["version_id"], "display") if cargo else None,
                })
                if len(out) >= MOST:
                    break
        return out

    def _path(self, id: str, blob: str) -> dict[str, Any] | None:
        if id not in self._paths:
            f = json.loads(self.store.read(blob))
            if not f.get("orbit_path"):
                return None
            self._paths[id] = {"path": f["orbit_path"], "seconds": f["orbit_seconds"], "after_s": f["duration"] + f["coast_seconds"]}
        return self._paths[id]

    def rename(self, id: str, name: str) -> None:
        with self.db.begin() as tx:
            tx.need("experiment", id)
            names = projects.get_setting(tx, "fleet_names", {})
            projects.set_setting(tx, "fleet_names", {**names, id: name.strip()[:60]} if name.strip() else {k: v for k, v in names.items() if k != id})

    def retire(self, id: str, back: bool = False) -> None:
        """Out of sight; the record of the flight stays."""
        with self.db.begin() as tx:
            tx.need("experiment", id)
            gone = [x for x in projects.get_setting(tx, "fleet_retired", []) if x != id]
            projects.set_setting(tx, "fleet_retired", gone if back else [*gone, id])
