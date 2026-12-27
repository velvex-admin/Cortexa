"""What the owner's flights have left in orbit or on the ground (D-75, D-83).

Every flight that succeeds writes down what remains: parts, propellant, orbit or place. A later flight can use it; then the newer state
counts. A flight that is set aside gives back what it had used. Nothing in the records is ever changed.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError, NotFound
from cortexa.fleet import days
from cortexa.flight import decay, orbits
from cortexa.flight.ascent import SPIN
from cortexa.flight.sky import gm
from cortexa.registry import projects
from cortexa.registry.db import Database, Tx

MOST = 120


def aged(parts: list[dict[str, Any]], waited: float) -> list[dict[str, Any]]:
    """The parts of a craft after so many days in space: from very cold tanks a share boils away each day, whether they are full or not (D-114)."""
    out = []
    for p in parts:
        gone = min(float(p.get("boils") or 0) * max(float(p.get("tank_kg") or 0), float(p["propellant_kg"])) * max(waited, 0.0), float(p["propellant_kg"]))
        out.append(p | {"propellant_kg": round(float(p["propellant_kg"]) - gone, 2)} if gone > 0 else p)
    return out


class Fleet:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._rings: dict[str, list[list[float]]] = {}

    def _counted(self, tx: Tx, project_id: str | None) -> tuple[list[dict[str, Any]], set[str]]:
        """The flights that count, the newest first, and the craft that later ones have used. If two have used the same craft, the newer counts."""
        aside = set(projects.get_setting(tx, "flights_aside", []))
        away = {p["id"] for p in tx.rows("project", status="archived")}
        every = [e for e in tx.rows("experiment", order="created_at", desc=True, kind="flight")
                 if (e["verdict"] == "holds" or e["metrics"].get("left") or e["metrics"].get("gone")) and e["id"] not in aside and e["project_id"] not in away and (project_id is None or e["project_id"] == project_id)]
        flights, used = [], set[str]()
        for e in every:
            mine = set(e["setup"].get("uses", []))
            if not mine & used:
                flights.append(e)
                used |= mine
        return flights, used

    def listing(self, project_id: str | None = None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        with self.db.begin() as tx:
            flights, used = self._counted(tx, project_id)
            gone = set(projects.get_setting(tx, "fleet_retired", []))
            names = projects.get_setting(tx, "fleet_names", {})
            harmed = projects.get_setting(tx, "fleet_harmed", {})
            now = days.now(tx)
            for e in flights:
                real = set(e["lock"].get("stations", {}))
                for i, c in enumerate(e["metrics"].get("left", [])):
                    c = c | {"parts": aged(c["parts"], now - float(e["setup"].get("day") or 0.0))} if not c.get("ground") else c
                    id = f"{e['id']}.{i}"
                    if id in used or id in gone or {p["name"] for p in c["parts"]} <= real:
                        continue
                    row = {"id": id, "flight": e["id"], "title": e["title"], "name": names.get(id) or self._name(e, c), "project_id": e["project_id"], "day": e["setup"].get("day", 0.0), "body": c["world"], "parts": c["parts"],
                           "mass_kg": round(sum(p["dry_kg"] + p["propellant_kg"] for p in c["parts"]), 1)}
                    if id in harmed:
                        row["harmed"] = harmed[id]
                    if c.get("ground"):
                        g = c["ground"]
                        row |= {"ground": {"lat": g["latitude"], "lon": g["longitude"], "height": g["height"]}}
                    else:
                        o = c["orbit"]
                        row |= {"orbit": {k: o[k] for k in ("low_m", "high_m", "inclination_deg", "period_s")}, "path": self.ring(id, c)}
                        if c["world"] == "earth" and o["low_m"] < 1000e3:
                            row["stays"] = decay.stays(o, c["parts"])
                    out.append(row)
                    if len(out) >= MOST:
                        return out
        return out

    @staticmethod
    def _name(e: dict[str, Any], c: dict[str, Any]) -> str:
        if c["name"]:
            return str(c["name"])
        parts = [p["name"] for p in c["parts"]]
        return parts[-1] if parts[-1] != "Cargo" else f"Cargo of {e['title']}"

    def ring(self, id: str, c: dict[str, Any]) -> list[list[float]]:
        """One turn of its orbit along the axes of its world, from where it stands. The world stands still, so it does too."""
        if id not in self._rings:
            s = np.array(c["fixed"], float)
            v = s[3:] + np.cross([0, 0, SPIN[c["world"]]], s[:3])
            ring = orbits.kepler(gm(c["world"]), s[:3], v, np.linspace(0, c["orbit"]["period_s"], 181)[:-1])
            self._rings[id] = np.round(ring, 0).tolist()
        return self._rings[id]

    def craft(self, tx: Tx, id: str) -> dict[str, Any]:
        """One craft as a new flight needs it."""
        flight, _, number = id.partition(".")
        e = tx.get("experiment", flight)
        left = e["metrics"].get("left", []) if e and e["kind"] == "flight" else []
        if not number.isdigit() or int(number) >= len(left):
            raise NotFound("That craft is not known.")
        c = left[int(number)]
        if not c.get("ground"):
            c = c | {"parts": aged(c["parts"], days.now(tx) - float(e["setup"].get("day") or 0.0))}  # type: ignore[index]
        names = projects.get_setting(tx, "fleet_names", {})
        return {"id": id, "name": names.get(id) or self._name(e, c), "craft": {k: v for k, v in c.items() if k not in ("name", "orbit")}, "orbit": c.get("orbit")}

    # -- what the owner decides -------------------------------------------------------------------------------------------------
    def rename(self, id: str, name: str) -> None:
        with self.db.begin() as tx:
            self.craft(tx, id)
            names = projects.get_setting(tx, "fleet_names", {})
            projects.set_setting(tx, "fleet_names", {**names, id: name.strip()[:60]} if name.strip() else {k: v for k, v in names.items() if k != id})

    def retire(self, id: str, back: bool = False) -> None:
        """Out of sight; the record of the flight stays."""
        with self.db.begin() as tx:
            self.craft(tx, id)
            gone = [x for x in projects.get_setting(tx, "fleet_retired", []) if x != id]
            projects.set_setting(tx, "fleet_retired", gone if back else [*gone, id])

    def aside(self, flight: str, on: bool) -> None:
        """A flight set aside was only a trial: what it left does not count, and what it used is there again."""
        with self.db.begin() as tx:
            e = tx.need("experiment", flight)
            if e["kind"] != "flight":
                raise CortexaError("Only flights can be set aside.")
            if e["setup"].get("trial") and not on:
                raise CortexaError("This was a calculation beforehand. To make it count, fly it.")
            rest = [x for x in projects.get_setting(tx, "flights_aside", []) if x != flight]
            projects.set_setting(tx, "flights_aside", [*rest, flight] if on else rest)

    def counts(self, tx: Tx, flight: str) -> bool:
        return flight not in projects.get_setting(tx, "flights_aside", [])
