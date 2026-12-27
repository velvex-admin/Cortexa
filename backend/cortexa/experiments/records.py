"""The permanent record of every flight, stress test and trial (D-37)."""

from __future__ import annotations

import platform
from typing import Any

from cortexa import __version__
from cortexa.core.ids import new_id, now_iso
from cortexa.registry import events
from cortexa.registry.db import Tx

# outcome class -> (verdict, what is said when there is nothing more specific)
OUTCOMES: dict[str, tuple[str, str]] = {
    "within_limits": ("holds", "Holds under these assumptions"),
    "exceeds_limit": ("fails", "Fails under these assumptions"),
    "destroyed": ("fails", "The rocket was lost"),
    "crew_lost": ("fails", "The rocket and its crew were lost"),
    "not_allowed": ("no_answer", "This flight may not be made"),
    "invalid_input": ("no_answer", "Something is missing or cannot be used"),
    "insufficient_data": ("no_answer", "Not enough data to run this honestly"),
    "mesh_failure": ("no_answer", "The shape could not be divided up well enough"),
    "not_converged": ("no_answer", "The calculation did not settle; there is no result"),
    "numerical_instability": ("no_answer", "The numbers ran away; there is no result"),
    "unvalidated_approximation": ("no_answer", "Outside the range this method was checked for"),
    "unclassified_failure": ("no_answer", "It stopped for a reason Cortexa does not recognise"),
    "refused": ("no_answer", "This computer does not have the free memory for it"),
    "cancelled": ("no_answer", "Cancelled"),
    "timed_out": ("no_answer", "It took too long and was stopped"),
    "lost": ("no_answer", "Cortexa or the computer stopped while it was running"),
}

JOB_TO_OUTCOME = {"cancelled": "cancelled", "timed_out": "timed_out", "refused": "refused", "failed": "unclassified_failure",
                  "lost": "lost"}


def machine() -> dict[str, Any]:
    return {"system": platform.platform(), "processor": platform.machine(), "python": platform.python_version()}


def create(
    tx: Tx, *, project_id: str, kind: str, title: str, lock: dict[str, Any], setup: dict[str, Any],
    execution: dict[str, Any], metrics: dict[str, Any], outcome: str, summary: str, fidelity: str, evidence: str,
    assumptions: list[str], limits: list[str], warnings: list[str] | None = None, site_id: str | None = None,
    mission_id: str | None = None, parent_id: str | None = None, files: dict[str, str] | None = None,
    event: tuple[str, dict[str, Any]] | None = None, purpose: str = "",
) -> dict[str, Any]:
    verdict, plain = OUTCOMES[outcome]
    row = tx.insert(
        "experiment", id=new_id(), project_id=project_id, kind=kind, title=title, purpose=purpose, site_id=site_id,
        mission_id=mission_id, lock=lock, setup=setup,
        execution={"program": __version__, "machine": machine(), **execution}, metrics=metrics,
        assessment={
            "summary": summary or plain, "assumptions": assumptions, "limits": limits, "warnings": warnings or [],
            "uncertainty": "not characterised", "review": "none; Cortexa is a personal sandbox",
        },
        fidelity=fidelity, evidence=evidence, outcome=outcome, verdict=verdict, parent_id=parent_id, created_at=now_iso(),
    )
    for path, blob in (files or {}).items():
        tx.insert("experiment_file", experiment_id=row["id"], path=path, blob_hash=blob)
    if event:
        events.record(tx, event[0], project_id=project_id, subject_type="experiment", subject_id=row["id"], title=title,
                      verdict=verdict, summary=row["assessment"]["summary"], **event[1])
    return row


BRIEF = ("id", "project_id", "kind", "title", "site_id", "mission_id", "outcome", "verdict", "fidelity", "evidence",
         "parent_id", "created_at")


def listing(tx: Tx, **where: Any) -> list[dict[str, Any]]:
    rows = tx.rows("experiment", order="created_at", desc=True, **{k: v for k, v in where.items() if v})
    return [{**{k: r[k] for k in BRIEF}, "summary": r["assessment"]["summary"],
             "headline": r["metrics"].get("headline", {}), "lock": r["lock"]} for r in rows]


def get(tx: Tx, id: str) -> dict[str, Any]:
    row = tx.need("experiment", id)
    row["files"] = {f["path"]: f["blob_hash"] for f in tx.rows("experiment_file", experiment_id=id)}
    return row


def compare(tx: Tx, ids: list[str]) -> dict[str, Any]:
    """Two or more attempts side by side, saying plainly which inputs differ."""
    runs = [tx.need("experiment", i) for i in ids]

    def flat(d: Any, prefix: str = "") -> dict[str, Any]:
        out: dict[str, Any] = {}
        if isinstance(d, dict):
            for k, v in d.items():
                out |= flat(v, f"{prefix}.{k}" if prefix else k)
        elif not isinstance(d, list):
            out[prefix] = d
        return out

    def table(pick: Any) -> list[dict[str, Any]]:
        cols = [flat(pick(r)) for r in runs]
        keys = sorted(set().union(*cols))
        return [{"key": k, "values": [c.get(k) for c in cols], "same": len({str(c.get(k)) for c in cols}) == 1} for k in keys]

    return {
        "runs": [{k: r[k] for k in BRIEF} | {"summary": r["assessment"]["summary"]} for r in runs],
        "inputs": [t for t in table(lambda r: {"with": r["lock"], "set": r["setup"]}) if not t["same"]],
        "results": table(lambda r: r["metrics"].get("headline", {})),
    }
