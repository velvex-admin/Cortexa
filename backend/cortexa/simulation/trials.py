"""Trying an engine on the stand and a rocket's body under load (D-81).

Nothing here is left to chance. A trial says what the calculation gives and which named limit is kept or broken.
"""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.jsonio import digest
from cortexa.experiments import records
from cortexa.registry import projects
from cortexa.registry.db import Database
from cortexa.registry.store import BlobStore
from cortexa.rocketry import engines, rockets

ULTIMATE = 1.4  # NASA-STD-5001B: metal structures are to hold 1.4 times the highest load expected in flight
PROOF = 1.05
STAND_LIMITS = ["Ideal rocket theory with one loss factor for each way of feeding. Cooling, vibration of the flame and wear are not calculated.",
                "A calculation is not a test of a real engine."]
BODY_LIMITS = ["The strength is the margin that was chosen for the design; welds, buckling and joints are not calculated.",
               "A calculation is not a test of a real tank."]


class Trials:
    def __init__(self, db: Database, store: BlobStore) -> None:
        self.db, self.store = db, store

    # -- the owner's own engines ----------------------------------------------------------------------------
    def shelf(self) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            own = projects.get_setting(tx, "engines", [])
        return [{"id": e["id"], "name": e["name"], "ready": ready, **engines.figures(e)}
                for e, ready in [*((r, True) for r in engines.READY), *((o, False) for o in own)]]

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
        air = e["works_at_sea"]
        thrust, isp = (e["thrust_sea_n"], e["isp_sea_s"]) if air else (e["thrust_vac_n"], e["isp_vac_s"])
        where = "at sea level" if air else "in a vacuum chamber, because its jet would break away from the nozzle in thick air"
        with self.db.begin() as tx:
            tx.need("project", project_id)
            return records.create(
                tx, project_id=project_id, kind="trial", title=f"{name} on the stand", lock={"engine": {**e, "name": name}},
                setup={"what": "engine", "seconds": seconds, "where": where}, execution={"solver": "Cortexa trials"},
                metrics={"headline": {"burnt_s": seconds, "thrust": thrust, "isp": isp, "propellant_kg": e["flow_kg_s"] * seconds}},
                outcome="within_limits", summary=f"Calculated for {seconds:.0f} s {where}: {thrust / 1000:,.0f} kN, specific impulse {isp:.0f} s",
                fidelity="L0", evidence="E0", assumptions=["Steady burning at full thrust."], limits=STAND_LIMITS, event=("engine.tried", {"engine": name}))

    def squeeze(self, *, project_id: str, name: str, spec: dict[str, Any]) -> dict[str, Any]:
        """Load the body as a test hall would: to the highest flight load, to proof load, and to the ultimate load."""
        rockets.work_out(spec)
        holds = float(spec["margin"])
        ok = holds >= ULTIMATE
        summary = (f"Designed to hold {holds:.2f} times the highest flight load; NASA-STD-5001B asks for {ULTIMATE}" if ok
                   else f"Gives way at {holds:.2f} times the highest flight load; NASA-STD-5001B asks for {ULTIMATE}")
        with self.db.begin() as tx:
            tx.need("project", project_id)
            return records.create(
                tx, project_id=project_id, kind="trial", title=f"{name}, body under load", lock={"body": {"metal": spec["metal"], "margin": holds}},
                setup={"what": "body", "margin": holds, "metal": spec["metal"]}, execution={"solver": "Cortexa trials"},
                metrics={"headline": {"load_reached": min(holds, ULTIMATE), "flight_load_held": holds >= 1, "proof_load_held": holds >= PROOF}},
                outcome="within_limits" if ok else "exceeds_limit", summary=summary, fidelity="L0", evidence="E0",
                assumptions=["The load is that of the hardest moment of a flight.", "Safety factors: NASA-STD-5001B, metal structures, prototype."],
                limits=BODY_LIMITS, event=("body.tried", {"rocket": name}))
