"""The second mind for the owner's machines and inventions: asks a process of its own, files what it says (D-127)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.jsonio import digest
from cortexa.experiments import records
from cortexa.industry.register import register
from cortexa.laboratory import machine
from cortexa.laboratory.blocks import PROCESSES
from cortexa.mind.principles import PRINCIPLES
from cortexa.proving import ledger
from cortexa.proving.judges import judge, trusted, usable
from cortexa.registry.db import Database, Tx
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

INVENTS = "From the goal backwards: every block that can give what is wanted, then what the new block wants in its turn, up to five blocks deep; sized for the least weight, tried on eight built ones in thought"
METHOD = "Differences of calculations; 28 principles joined to the machine, each sized by the search of D-91, tried on eight built ones in thought"
ASSUMPTIONS = ["A machine is asked to reach each goal with a tenth to spare, 1 % for a temperature.", "What nobody knows about a machine is taken as wide as under Built: 5 %, and 25 % in a block that nobody has shown."]
LIMITS = ["It joins blocks that are known here. An idea that lies outside them it cannot have.", "It judges by the calculation and by an estimated weight. Cost, safety and whether something can be built at all are not weighed.", "Reactions are those of the textbooks. Whether one runs in a given apparatus is for a test to say.",
          "Each figure is a calculation of Cortexa and carries all its limits.", "Not approved by anyone and not certified."]


class Mind:
    def __init__(self, db: Database, jobs: Supervisor, datasets: Path, horizons: Path) -> None:
        self.db, self.jobs, self.datasets, self.horizons = db, jobs, datasets, horizons
        jobs.register("mind", Kind(python_worker("mind"), timeout=1800, needs_mb=500, finish=self._finish, environment={"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}))

    def think(self, id: str) -> str:
        return self._ask(id, "think")

    def invent(self, id: str) -> str:
        return self._ask(id, "invent")

    def _experience(self, tx: Tx, project: str) -> dict[str, list[int]]:
        """What earlier thoughts of this world have shown of each block: how often it was in a proposal that held, and in one that did not (D-130)."""
        out: dict[str, list[int]] = {}
        for t in tx.rows("experiment", project_id=project, kind="mind"):
            for f in t["metrics"].get("thought", {}).get("found", []):
                for k in {a.get("equation") or a["kind"] for a in f["added"]}:
                    row = out.setdefault(k, [0, 0])
                    row[0 if f["holds"] and f["held"] >= f["tries"] - 1 else 1] += 1
        return out

    def _ask(self, id: str, how: str) -> str:
        with self.db.begin() as tx:
            r = tx.need("machine", id)
            tests = sum(1 for t in tx.rows("experiment", project_id=r["project_id"], kind="principle") if t["lock"]["machine_id"] == id)
            knows = self._experience(tx, r["project_id"])
        if not r["draft"]["goals"]:
            raise CortexaError("Say first what the machine is for: without a goal there is nothing to think about.")
        a = machine.answer(r["draft"])
        if a["lacks"] and (how == "think" or r["draft"]["processes"]) or a["never"]:
            raise CortexaError((a["lacks"] or a["never"])[0]["text"])
        return self.jobs.submit("mind", f"{r['name']}: " + ("the second mind invents" if how == "invent" else "second mind"), {"plan": r["draft"], "tests": tests, "how": how, "knows": knows, "record": {"lock": {"machine_id": id, "digest": digest(r["draft"]), "how": how}}}, project_id=r["project_id"])

    def think_of(self, version_id: str) -> str:
        """The same for a saved version of an invention."""
        with self.db.begin() as tx:
            v, row, _ = ledger.version(tx, version_id)
        trusted(row["kind"])
        kind = judge(row["kind"]).KIND
        values, leave, _ = usable(judge(row["kind"]), v["choices"]["values"])
        ask = {"kind": kind.id, "values": values, "origins": v["choices"]["origins"], "leave": list(leave), "unknown": [f.id for f in kind.missing(kind.clean(v["choices"]["values"]))]}
        lock = {"invention_id": row["id"], "version_id": v["id"], "version": v["number"], "digest": v["digest"]}
        return self.jobs.submit("mind", f"{v['name']}, version {v['number']}: second mind", {"datasets": str(self.datasets), "horizons": str(self.horizons), "ask": ask, "record": {"lock": lock}}, project_id=row["project_id"])

    def of_version(self, version_id: str) -> dict[str, Any] | None:
        with self.db.begin() as tx:
            _, row, _ = ledger.version(tx, version_id)
            rows = [t for t in tx.rows("experiment", order="created_at", desc=True, project_id=row["project_id"], kind="mind") if t["lock"].get("version_id") == version_id and t["metrics"].get("read")]
        if not rows:
            return None
        e, known = rows[0], register()
        read = e["metrics"]["read"]
        read["changes"] = [c | {"real": {"id": c["real"], "name": known.get(c["real"])["name"]} if c["real"] else None} for c in read["changes"]]
        return {"id": e["id"], "created_at": e["created_at"], "summary": e["assessment"]["summary"], "limits": e["assessment"]["limits"], "read": read}

    def take_of(self, experiment_id: str, number: int) -> dict[str, Any]:
        """Puts one of the changes into the draft of the invention."""
        with self.db.begin() as tx:
            e = tx.need("experiment", experiment_id)
            changes = e["metrics"].get("read", {}).get("changes", []) if e["kind"] == "mind" and "version_id" in e["lock"] else []
            if not 0 <= number < len(changes):
                raise CortexaError("There is no such change.")
            c = changes[number]
            ledger.change(tx, e["lock"]["invention_id"], values={c["id"]: c.get("option") or c["to"]}, source=f"Proposed by the second mind for version {e['lock']['version']}")
            return ledger.full(tx, e["lock"]["invention_id"])

    def _finish(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        i = json.loads((folder / "job.json").read_text())
        if "ask" in i["inputs"]:
            return self._read(id, state, result, i)
        done = result if state == "succeeded" and result and result.get("thought") else None
        found = done["thought"]["found"] if done else []
        good = any(f["holds"] for f in found)
        with self.db.begin() as tx:
            job = tx.need("job", id)
            row = records.create(tx, project_id=job["project_id"], kind="mind", title=i["title"], lock=i["inputs"]["record"]["lock"], setup={"plan": i["inputs"]["plan"]}, execution={"method": INVENTS if i["inputs"].get("how") == "invent" else METHOD, "job": id, "state": state},
                                 metrics={"headline": {"calculations": done["thought"]["count"] + done["read"]["count"], "ideas": done["thought"]["looked"]}, "read": done["read"], "thought": done["thought"]} if done else {"headline": {}},
                                 outcome=("within_limits" if good or not found else "exceeds_limit") if done else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"),
                                 summary=done["thought"]["text"] if done else (result or {}).get("message", ""), fidelity="L0", evidence="E1" if done else "E0", assumptions=ASSUMPTIONS, limits=LIMITS)
            tx.update("job", id, experiment_id=row["id"])

    def _read(self, id: str, state: str, result: dict[str, Any] | None, i: dict[str, Any]) -> None:
        r = (result or {}).get("read") if state == "succeeded" else None
        with self.db.begin() as tx:
            job = tx.need("job", id)
            row = records.create(tx, project_id=job["project_id"], kind="mind", title=i["title"], lock=i["inputs"]["record"]["lock"], setup={}, execution={"method": "Differences of calculations on the planned day and in the worst cases", "job": id, "state": state},
                                 metrics={"headline": {"calculations": r["count"]}, "read": r} if r else {"headline": {}}, outcome=("within_limits" if all(g["met"] for g in r["goals"]) else "exceeds_limit") if r else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"),
                                 summary=r["text"] if r else (result or {}).get("message", ""), fidelity="L1", evidence="E1" if r else "E0", assumptions=["Each value is moved by a tenth to see what it decides, and to the ends of its range to see what is only assumed."], limits=[LIMITS[1], *LIMITS[2:]])
            tx.update("job", id, experiment_id=row["id"])

    def latest(self, machine_id: str) -> dict[str, Any] | None:
        with self.db.begin() as tx:
            r = tx.need("machine", machine_id)
            rows = [t for t in tx.rows("experiment", order="created_at", desc=True, project_id=r["project_id"], kind="mind") if t["lock"].get("machine_id") == machine_id and t["metrics"].get("thought")]
        return self.shown(rows[0], digest(r["draft"])) if rows else None

    def shown(self, e: dict[str, Any], now: str) -> dict[str, Any]:
        """With the entries of the register that use the same principles."""
        known = register()
        out = {"id": e["id"], "created_at": e["created_at"], "same": e["lock"]["digest"] == now, "summary": e["assessment"]["summary"], "assumptions": e["assessment"]["assumptions"], "limits": e["assessment"]["limits"], "read": e["metrics"]["read"], "thought": e["metrics"]["thought"], "how": e["lock"].get("how", "think")}
        out["thought"]["found"] = [{k: v for k, v in f.items() if k != "plan"} | {"principles": [p | {"real": [{"id": i, "name": known.get(i)["name"]} for i in p["real"]]} for p in f.get("principles", [])]} for f in out["thought"]["found"]]
        return out

    def take(self, experiment_id: str, number: int) -> dict[str, Any]:
        with self.db.begin() as tx:
            e = tx.need("experiment", experiment_id)
        found = e["metrics"].get("thought", {}).get("found", []) if e["kind"] == "mind" else []
        if not 0 <= number < len(found):
            raise CortexaError("There is no such proposal.")
        f = found[number]
        return {"plan": f["plan"], "name": " and ".join(p["name"].lower() for p in f.get("principles", [])) or ", ".join(dict.fromkeys(a["name"].lower() for a in f["added"] if a["kind"] in PROCESSES))[:48] or "other sizes", "from": e["lock"]["machine_id"]}


def principles() -> list[dict[str, Any]]:
    return [{"id": p.id, "name": p.name, "says": p.says, "real": list(p.real)} for p in PRINCIPLES]
