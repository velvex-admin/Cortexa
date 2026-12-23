"""Projects and the state each one is left in (A13)."""

from __future__ import annotations

import json
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.registry import events
from cortexa.registry.db import Tx


def create(tx: Tx, name: str, description: str = "", seeded: bool = False) -> dict[str, Any]:
    name = name.strip()
    if not name:
        raise CortexaError("A project needs a name.")
    now = now_iso()
    p = tx.insert(
        "project", id=new_id(), name=name, description=description, status="active",
        seeded=int(seeded), created_at=now, updated_at=now,
    )
    events.record(tx, "project.created", project_id=p["id"], subject_type="project", subject_id=p["id"],
                  name=name, seeded=seeded)
    return p


def change(tx: Tx, id: str, **changes: Any) -> dict[str, Any]:
    before = tx.need("project", id)
    values = {k: v for k, v in changes.items() if v is not None and v != before[k]}
    if values:
        tx.update("project", id, **values, updated_at=now_iso())
        events.record(tx, "project.changed", project_id=id, subject_type="project", subject_id=id, **values)
    return tx.need("project", id)


def listing(tx: Tx) -> list[dict[str, Any]]:
    """Every project with what the dashboard shows about it."""
    out = []
    for p in tx.rows("project", order="updated_at", desc=True):
        pid = p["id"]
        counts = tx.sql(
            """SELECT
              (SELECT count(*) FROM site WHERE project_id=:p AND state='held') AS sites,
              (SELECT count(*) FROM installation i JOIN site s ON s.id=i.site_id
                 WHERE s.project_id=:p AND i.state='standing' AND s.state='held') AS structures,
              (SELECT count(*) FROM experiment WHERE project_id=:p) AS tests,
              (SELECT count(*) FROM asset_draft d JOIN asset a ON a.id=d.asset_id WHERE a.project_id=:p) AS drafts,
              (SELECT count(*) FROM job WHERE project_id=:p AND state IN ('queued','starting','running')) AS running,
              (SELECT count(*) FROM issue WHERE project_id=:p AND status='open') AS issues,
              (SELECT max(at) FROM event_log WHERE project_id=:p) AS last_activity""",
            p=pid,
        )[0]
        out.append({**p, **counts})
    return out


def save_state(tx: Tx, id: str, state: dict[str, Any]) -> None:
    tx.need("project", id)
    text = json.dumps(state, allow_nan=False)
    if tx.get("workspace_state", id):
        tx.update("workspace_state", id, state=text, updated_at=now_iso())
    else:
        tx.insert("workspace_state", project_id=id, state=text, updated_at=now_iso())


def load_state(tx: Tx, id: str) -> dict[str, Any] | None:
    row = tx.get("workspace_state", id)
    return json.loads(row["state"]) if row else None


def get_setting(tx: Tx, key: str, default: Any = None) -> Any:
    row = tx.get("setting", key)
    return json.loads(row["value"]) if row else default


def set_setting(tx: Tx, key: str, value: Any) -> None:
    text = json.dumps(value)
    if tx.get("setting", key):
        tx.update("setting", key, value=text)
    else:
        tx.insert("setting", key=key, value=text)
