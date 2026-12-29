"""The hash-chained record of everything that happened, and the Chronicle read from it."""

from __future__ import annotations

from typing import Any

from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.registry.db import Tx

GENESIS = "0" * 64


def record(
    tx: Tx, kind: str, *, project_id: str | None = None, subject_type: str | None = None,
    subject_id: str | None = None, **payload: Any,
) -> dict[str, Any]:
    last = tx.sql("SELECT seq, hash FROM event_log ORDER BY seq DESC LIMIT 1")
    seq, prev = (last[0]["seq"] + 1, last[0]["hash"]) if last else (1, GENESIS)
    row = {
        "seq": seq, "id": new_id(), "at": now_iso(), "kind": kind, "project_id": project_id,
        "subject_type": subject_type, "subject_id": subject_id, "payload": payload,
    }
    row["prev_hash"] = prev
    row["hash"] = digest(row)
    tx.insert("event_log", **row)
    return row


def verify_chain(tx: Tx) -> tuple[bool, str]:
    prev, expected = GENESIS, 1
    for row in tx.rows("event_log", order="seq"):
        stored = row.pop("hash")
        if row["seq"] != expected or row["prev_hash"] != prev or digest(row) != stored:
            return False, f"The record is broken at entry {row['seq']}."
        prev, expected = stored, expected + 1
    return True, f"{expected - 1} entries, unbroken."


# -- Chronicle ---------------------------------------------------------------

CHRONICLE_KINDS = (
    "project.created", "site.claimed", "site.released", "structure.installed", "structure.removed",
    "structure.updated", "asset.created", "asset.imported", "version.saved", "flight.flown",
    "transfer.planned", "stress.tested", "mission.created", "note.written",
    "invention.created", "invention.version", "invention.tested", "invention.reviewed", "completion.tested",
    "step.accepted", "step.taken", "step.withdrawn", "programme.created", "programme.reviewed",
    "operation.created", "operation.run", "day.passed", "work.begun", "service.begun", "licence.asked",
    "ground.surveyed", "invention.built", "invention.used", "machine.begun", "machine.built", "expedition.begun", "expedition.sent", "talk.begun", "inquiry.named", "inquiry.settled", "inquiry.revealed", "inquiry.closed", "thing.shipped", "boil.stated", "orbit.broken", "orbit.harmed",
)


def _firsts(rows: list[dict[str, Any]]) -> dict[int, str]:
    """Marks first times as they happened. Purely derived; nothing extra is stored."""
    seen: set[str] = set()
    out: dict[int, str] = {}

    def first(seq: int, key: str, text: str) -> None:
        if key not in seen:
            seen.add(key)
            out.setdefault(seq, text)

    for r in rows:  # oldest first
        p, s = r["payload"], r["seq"]
        if p.get("seeded"):
            continue
        match r["kind"]:
            case "site.claimed":
                first(s, "site:" + p["body"], f"First site on {p['body_name']}")
            case "structure.installed":
                first(s, "build:" + p["body"], f"First structure on {p['body_name']}")
            case "flight.flown" if p.get("verdict") == "holds":
                first(s, "orbit:" + p["body"], f"First flight to orbit from {p['body_name']}")
            case "asset.created":
                first(s, "design", "First design of your own")
            case "transfer.planned":
                first(s, "transfer:" + p["target"], f"First route to {p['target_name']}")
            case "stress.tested":
                first(s, "stress", "First stress test")
    return out


def chronicle(tx: Tx, project_id: str | None = None, limit: int = 300) -> list[dict[str, Any]]:
    rows = [r for r in tx.rows("event_log", order="seq") if r["kind"] in CHRONICLE_KINDS]
    firsts = _firsts(rows)
    if project_id:
        rows = [r for r in rows if r["project_id"] == project_id]
    return [
        {
            "id": r["id"], "at": r["at"], "kind": r["kind"], "project_id": r["project_id"],
            "subject_type": r["subject_type"], "subject_id": r["subject_id"],
            "payload": r["payload"], "first": firsts.get(r["seq"]),
        }
        for r in reversed(rows[-limit:])
    ]
