"""What the owner has completed: a draft for each rocket, lander, ship or suit, and versions that never change (D-92, D-93)."""

from __future__ import annotations

from typing import Any, Protocol

from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.gaps.stages import Slot
from cortexa.registry.db import Tx


HIGHEST = {"kg": 1e7, "N": 2e8, "s": 1000.0, "m": 30.0, "Pa": 101325.0, "kg/h": 1.0, "W": 5000.0, "Wh": 20000.0}


class Thing(Protocol):
    """Anything of the register with open parts."""

    @property
    def id(self) -> str: ...
    @property
    def open(self) -> tuple[Slot, ...]: ...
    def slot(self, id: str) -> Slot | None: ...


def clean(thing: Thing, values: dict[str, Any]) -> dict[str, float]:
    """Only figures for open places, and only sensible ones."""
    out = {}
    for id, v in values.items():
        slot = thing.slot(id)
        if slot is None:
            raise CortexaError("That figure is published, or there is no such part.")
        if v is None:
            continue
        x = float(v)
        high = HIGHEST[slot.unit]
        if not 0 < x <= high:
            raise CortexaError(f"{slot.name}: enter a figure above zero and up to {high:,.0f} {slot.unit}.")
        out[id] = x
    return out


def row(tx: Tx, project_id: str, entry: str) -> dict[str, Any] | None:
    found = tx.rows("completion", project_id=project_id, entry=entry)
    return found[0] if found else None


def draft(tx: Tx, project_id: str, entry: str) -> dict[str, Any]:
    r = row(tx, project_id, entry)
    return dict(r["draft"]) if r else {"values": {}, "from": {}}


def keep(tx: Tx, project_id: str, entry: str, values: dict[str, float], origins: dict[str, str]) -> dict[str, Any]:
    """`origins`: which recommendation a figure came from, in words."""
    tx.need("project", project_id)
    new = {"values": values, "from": {k: str(v)[:160] for k, v in origins.items() if k in values}}
    r = row(tx, project_id, entry)
    if r is None:
        return tx.insert("completion", id=new_id(), project_id=project_id, entry=entry, draft=new, created_at=now_iso(), updated_at=now_iso())
    tx.update("completion", r["id"], draft=new, updated_at=now_iso())
    return tx.need("completion", r["id"])


def versions(tx: Tx, completion_id: str) -> list[dict[str, Any]]:
    return tx.rows("completion_version", order="number", completion_id=completion_id)


def version(tx: Tx, id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """A saved version, and what it belongs to."""
    v = tx.get("completion_version", id)
    if v is None:
        raise NotFound("There is no such completed version.", id=id)
    return v, tx.need("completion", v["completion_id"])


def newest(tx: Tx, project_id: str, entry: str) -> dict[str, Any] | None:
    """The newest version of what the owner has completed, if there is one."""
    r = row(tx, project_id, entry)
    all_ = versions(tx, r["id"]) if r else []
    return all_[-1] if all_ else None


def commit(tx: Tx, project_id: str, thing: Thing, message: str) -> dict[str, Any]:
    entry = thing.id
    d = draft(tx, project_id, entry)
    missing = [s for s in thing.open if s.id not in d["values"]]
    if missing:
        raise CortexaError(f"{len(missing)} {'part is' if len(missing) == 1 else 'parts are'} still open. Fill every open part before you save a version.")
    r = row(tx, project_id, entry)
    if r is None or not d["values"]:
        raise CortexaError("Put in at least one figure of your own before you save a version.")
    old = versions(tx, r["id"])
    mark = digest({"entry": entry, "values": d["values"]})
    if old and old[-1]["digest"] == mark:
        return old[-1]
    return tx.insert("completion_version", id=new_id(), completion_id=r["id"], number=len(old) + 1, message=message.strip()[:200], choices=d, digest=mark, created_at=now_iso())
