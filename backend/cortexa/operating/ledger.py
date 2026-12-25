"""The owner's operations in the database: plans that can be changed, and runs that cannot."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.operating import faults
from cortexa.operating import plan as plans
from cortexa.proving.judges import JUDGES, judge
from cortexa.registry import events
from cortexa.registry.db import Tx


def _words(text: Any, most: int) -> str:
    return " ".join(str(text or "").split())[:most]


def version(tx: Tx, id: str) -> plans.Found:
    """A saved invention of the owner's, as a part of an operation."""
    v = tx.need("invention_version", id)
    row = tx.need("invention", v["invention_id"])
    k = judge(row["kind"]).KIND
    return k.id, f"{v['name']}, version {v['number']}", k.clean({**k.begin(), **v["choices"]["values"]}), (), []


def clean(tx: Tx, plan: dict[str, Any]) -> dict[str, Any]:
    return plans.clean(plan, lambda id: version(tx, id))


def create(tx: Tx, project_id: str, name: str, begin: str) -> dict[str, Any]:
    tx.need("project", project_id)
    draft = clean(tx, plans.outline(begin))
    name = _words(name, 80) or plans.OUTLINES[begin]["name"]
    now = now_iso()
    row = tx.insert("operation", id=new_id(), project_id=project_id, name=name, aim="", draft=draft, state="active", created_at=now, updated_at=now)
    events.record(tx, "operation.created", project_id=project_id, subject_type="operation", subject_id=row["id"], name=name)
    return row


def change(tx: Tx, id: str, *, name: str | None = None, aim: str | None = None, draft: dict[str, Any] | None = None, state: str | None = None) -> None:
    tx.need("operation", id)
    new: dict[str, Any] = {"updated_at": now_iso()}
    if name is not None:
        if not _words(name, 80):
            raise CortexaError("The operation needs a name.")
        new["name"] = _words(name, 80)
    if aim is not None:
        new["aim"] = str(aim).strip()[:2000]
    if state in ("active", "archived"):
        new["state"] = state
    if draft is not None:
        new["draft"] = clean(tx, draft)
    tx.update("operation", id, **new)


def runs(tx: Tx, row: dict[str, Any]) -> list[dict[str, Any]]:
    """Its runs, newest first, each with the search for a cause that was made in it."""
    every = [e for e in tx.rows("experiment", order="created_at", desc=True, project_id=row["project_id"], kind=("operation", "cause")) if e["lock"].get("operation_id") == row["id"]]
    causes: dict[str, dict[str, Any]] = {}
    for e in reversed(every):
        if e["kind"] == "cause" and e["parent_id"]:
            causes[e["parent_id"]] = e
    return [{"id": e["id"], "created_at": e["created_at"], "verdict": e["verdict"], "outcome": e["outcome"], "summary": e["assessment"]["summary"], "digest": e["lock"]["digest"],
             "days": e["setup"]["plan"]["days"], "drill": bool(e["setup"]["plan"].get("drill")), "cause": causes[e["id"]]["assessment"]["summary"] if e["id"] in causes else None}
            for e in every if e["kind"] == "operation"]


def full(tx: Tx, id: str) -> dict[str, Any]:
    row = tx.need("operation", id)
    plan = clean(tx, row["draft"])  # the register may have gained figures since it was written
    return {**{k: row[k] for k in ("id", "project_id", "name", "aim", "state", "created_at", "updated_at")}, "plan": plan, "digest": digest(plan), "lacking": plans.lacking(plan), "runs": runs(tx, row),
            "fitting": {p["id"]: [{"id": f.id, "name": f.name, "unit": f.unit, "low": f.low, "high": f.high, "usual": faults.usual(p, f), "about": f.about} for f in faults.fitting(p)] for p in plan["parts"]}}


def listing(tx: Tx, project_id: str) -> list[dict[str, Any]]:
    out = []
    for row in tx.rows("operation", order="updated_at", desc=True, project_id=project_id):
        past = runs(tx, row)
        v = row["draft"]["values"]
        out.append({**{k: row[k] for k in ("id", "name", "state", "updated_at")}, "place": v.get("place"), "body": v.get("body"), "days": row["draft"]["days"], "people": v.get("people"),
                    "last": past[0] if past else None, "runs": len(past)})
    return out


def sources(tx: Tx, project_id: str) -> list[dict[str, Any]]:
    """What a part can be: usual values, real hardware, or a saved version of an invention."""
    from cortexa.industry.register import register

    made: dict[str, list[dict[str, str]]] = {k: [] for k in JUDGES}
    for row in tx.rows("invention", order="updated_at", desc=True, project_id=project_id, state="active"):
        for v in tx.rows("invention_version", order="number", desc=True, invention_id=row["id"]):
            made[row["kind"]].append({"id": f"version:{v['id']}", "name": f"{v['name']}, version {v['number']}"})
    return [{"kind": k, "name": j.KIND.name, "about": j.KIND.about, "usual": "Usual values, which you may change",
             "real": [{"id": f"model:{m}", "name": register().get(m)["name"]} for m in j.KIND.models], "own": made[k]} for k, j in JUDGES.items()]
