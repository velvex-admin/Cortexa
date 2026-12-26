"""Works out a drive that the owner asks for, and files it as a permanent record (D-106)."""

from __future__ import annotations

import json
import math
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.environment.provider import Environment
from cortexa.experiments import records
from cortexa.industry.register import register
from cortexa.operating import drive
from cortexa.proving import ledger, models, rover
from cortexa.registry.db import Database
from cortexa.registry.store import BlobStore
from cortexa.simulation.flights import Flights

FARTHEST = 60e3  # m between beginning and end: beyond it the map would be too coarse for a rover


class Traverses:
    def __init__(self, db: Database, store: BlobStore, environment: Environment, flights: Flights) -> None:
        self.db, self.store, self.env, self.flights = db, store, environment, flights

    def about(self, project_id: str) -> dict[str, Any]:
        """The rovers that can drive, each with its usual speed and the slope it may climb."""
        out = []
        for id in drive.REAL:
            v = self._real(id)
            out.append({"id": id, "name": register().get(id)["name"], "speed": v["speed"], "climb": v["climb"], "cargo": v["cargo"], "own": False})
        with self.db.begin() as tx:
            for r in tx.rows("invention", order="updated_at", desc=True, project_id=project_id, kind="rover"):
                past = tx.rows("invention_version", order="number", desc=True, invention_id=r["id"])
                if past:
                    v = past[0]["choices"]["values"]
                    out.append({"id": past[0]["id"], "name": f"{past[0]['name']}, version {past[0]['number']}", "speed": v.get("speed"), "climb": v.get("climb"), "cargo": v.get("cargo") or 0.0, "own": True})
        return {"rovers": out, "ground": [o.as_dict() if hasattr(o, "as_dict") else {"id": o.id, "name": o.name} for o in rover.KIND.get("ground").options], "farthest_km": FARTHEST / 1000}

    @staticmethod
    def _real(id: str) -> dict[str, Any]:
        v, _, _ = models.begin(rover.KIND, id)
        usual = rover.KIND.begin()
        f = {k: x.get("value") for k, x in register().get(id)["figures"].items()}
        v = {**usual, **{k: x for k, x in v.items() if x is not None}, **rover.WORDS.get(id, {})}
        v["speed"] = drive.FASTER.get(id) or float(f["top_speed_ms"]) * 3.6
        v["climb"] = float(f.get("max_slope_deg") or v["climb"])
        v["rough"] = "apollo" if id == "apollo-lrv" else v["rough"]
        if not f.get("payload_kg"):
            v["cargo"] = 0.0
        elif id != "apollo-lrv":
            v["cargo"] = 0.0  # its tools are part of its published mass
        for k in ("track", "high"):  # not published: then falling over is not judged
            v[k] = None
        return v

    def _ground(self, body: str, a: dict[str, Any], b: dict[str, Any]) -> drive.Ground:
        radius = float(self.env.astro.constants(body)["equatorial_radius"])
        up = lambda p: np.array([math.cos(math.radians(p["latitude"])) * math.cos(math.radians(p["longitude"])), math.cos(math.radians(p["latitude"])) * math.sin(math.radians(p["longitude"])), math.sin(math.radians(p["latitude"]))])  # noqa: E731
        x, y = up(a), up(b)
        far = float(np.arccos(np.clip(x @ y, -1, 1))) * radius
        if far > FARTHEST:
            raise CortexaError(f"These places lie {far / 1000:,.0f} km apart. A drive is worked out for up to {FARTHEST / 1000:.0f} km; divide a longer one.")
        if far < 100:
            raise CortexaError("Choose two places at least 100 m apart.")
        mid = (x + y) / np.linalg.norm(x + y)
        wide = max(far * drive.ROOM, 1000.0)
        p = self.env.heights.patch(body, math.degrees(math.asin(mid[2])), math.degrees(math.atan2(mid[1], mid[0])), wide, radius, n=drive.SIDE, enough=wide / (drive.SIDE - 1) / 3)
        return drive.Ground(p["lat"], p["lon"], np.asarray(p["height"], float), wide / (drive.SIDE - 1), float(p["spacing_m"]), radius, str(p["source"]))

    def run(self, project_id: str, ask: dict[str, Any]) -> str:
        with self.db.begin() as tx:
            a, b = self.flights.place(tx, ask["begin"]), self.flights.place(tx, ask["end"])
            if str(ask["rover"]) in drive.REAL:
                id = str(ask["rover"])
                v, name, lock = self._real(id), register().get(id)["name"], {"rover": {"register": id}}
            else:
                made, _, _ = ledger.version(tx, str(ask["rover"]))
                v = {**rover.KIND.begin(), **made["choices"]["values"]}
                name, lock = f"{made['name']}, version {made['number']}", {"rover": {"version_id": made["id"], "digest": made["digest"]}}
        if a["world"] != b["world"] or a["world"] not in ("moon", "mars"):
            raise CortexaError("Beginning and end must lie on the same world, the Moon or Mars.")
        body = a["world"]
        v |= {k: ask[k] for k in ("speed", "climb", "ground", "cargo") if ask.get(k) is not None}
        g = self._ground(body, a, b)
        c = self.env.astro.constants(body)
        r = drive.plan(g, v, float(c.get("gravity") or c["gm"] / c["equatorial_radius"] ** 2), (a["latitude"], a["longitude"]), (b["latitude"], b["longitude"]))
        path = r.pop("path", None)
        title = f"{name}: {a['name']} to {b['name']}"[:160]
        short = r["ok"] and v.get("source") == "none" and r["spare_wh"] < 0
        ok = r["ok"] and not short
        said = r["why"] if not r["ok"] else (f"{r['counter_m'] / 1000:,.1f} km by its counter in {r['hours'] * drive.DETOUR:,.1f} hours of driving, with {r['energy_wh'] * drive.DETOUR:,.0f} Wh."
                                             + (f" The battery holds {v['battery']:,.0f} Wh: it does not arrive." if short else ""))
        file = {"world": body, "begin": a, "end": b, "path": path, **r}
        with self.db.begin() as tx:
            row = records.create(
                tx, project_id=project_id, kind="drive", title=title, lock=lock | {"kernels": self.env.astro.proven(), "heights": r["source"]},
                setup={"rover": {k: x for k, x in v.items() if x is not None}, "begin": a, "end": b, "world": body}, execution={"solver": "Cortexa drive"},
                metrics={"headline": {}, "drive": r | {"world": body, "battery_wh": v["battery"], "source_kind": v.get("source")}}, outcome="within_limits" if ok else "exceeds_limit", summary=said, fidelity="L1",
                evidence="E1", assumptions=drive.ASSUMED, limits=drive.LIMITS, files={"drive.json": self.store.put(tx, json.dumps(file, separators=(",", ":")).encode(), "application/json")})
        return str(row["id"])
