"""Designs and their immutable versions (D-06, D-22). A version is never changed, only followed."""

from __future__ import annotations

import json
from typing import Any

from cortexa.core.errors import Conflict, CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.registry import events
from cortexa.registry.db import Tx
from cortexa.registry.store import BlobStore

MEDIA = {
    ".glb": "model/gltf-binary", ".json": "application/json", ".step": "model/step", ".stp": "model/step",
    ".brep": "application/octet-stream", ".stl": "model/stl", ".py": "text/x-python", ".gltf": "model/gltf+json",
}


def media_type(path: str) -> str:
    return MEDIA.get(path[path.rfind("."):].lower(), "application/octet-stream")


def create(
    tx: Tx, *, name: str, kind: str, origin: str, project_id: str | None, hangar_key: str | None = None,
    source: str = "",
) -> dict[str, Any]:
    if not name.strip():
        raise CortexaError("A design needs a name.")
    a = tx.insert("asset", id=new_id(), project_id=project_id, name=name.strip(), kind=kind, origin=origin,
                  hangar_key=hangar_key, source=source, created_at=now_iso())
    if origin != "hangar":
        events.record(tx, "asset.created" if origin == "owner" else "asset.imported", project_id=project_id,
                      subject_type="asset", subject_id=a["id"], name=a["name"], design_kind=kind)
    return a


def commit(
    tx: Tx, store: BlobStore, *, asset_id: str, parent_id: str | None, asset_class: str,
    recipe: dict[str, Any] | None, properties: dict[str, Any], stamp: dict[str, Any],
    files: dict[str, tuple[str, bytes]], message: str = "", derived_from_id: str | None = None,
) -> dict[str, Any]:
    """Save a version. `files` maps a path to (role, content)."""
    asset = tx.need("asset", asset_id)
    if parent_id and tx.need("asset_version", parent_id)["asset_id"] != asset_id:
        raise Conflict("That version belongs to another design.")
    number = tx.sql("SELECT coalesce(max(number),0)+1 AS n FROM asset_version WHERE asset_id=:a", a=asset_id)[0]["n"]
    hashes = {path: (role, store.put(tx, data, media_type(path))) for path, (role, data) in files.items()}
    manifest = digest({"files": {p: h for p, (_, h) in sorted(hashes.items())}, "properties": properties})
    v = tx.insert(
        "asset_version", id=new_id(), asset_id=asset_id, number=number, parent_id=parent_id,
        derived_from_id=derived_from_id, message=message, asset_class=asset_class, recipe=recipe,
        properties=properties, stamp=stamp, manifest_hash=manifest, created_at=now_iso(),
    )
    for path, (role, h) in hashes.items():
        tx.insert("version_file", version_id=v["id"], path=path, role=role, blob_hash=h)
    if asset["origin"] != "hangar":
        events.record(tx, "version.saved", project_id=asset["project_id"], subject_type="asset", subject_id=asset_id,
                      name=asset["name"], version_id=v["id"], number=number, message=message)
    return v


def versions(tx: Tx, asset_id: str) -> list[dict[str, Any]]:
    out = tx.rows("asset_version", order="number", asset_id=asset_id)
    ids = [v["id"] for v in out]
    labels: dict[str, list[str]] = {}
    for r in tx.rows("version_label", order="created_at", version_id=ids):
        labels.setdefault(r["version_id"], []).append(r["label"])
    files: dict[str, list[dict[str, Any]]] = {}
    for f in tx.rows("version_file", version_id=ids):
        files.setdefault(f["version_id"], []).append({"path": f["path"], "role": f["role"], "hash": f["blob_hash"]})
    used = {
        r["version_id"]: r["n"]
        for r in tx.sql("SELECT version_id, count(*) AS n FROM installation WHERE state='standing' GROUP BY version_id")
    }
    return [{**v, "labels": labels.get(v["id"], []), "files": files.get(v["id"], []), "standing": used.get(v["id"], 0)}
            for v in out]


def latest(tx: Tx, asset_id: str) -> dict[str, Any] | None:
    v = tx.sql("SELECT id FROM asset_version WHERE asset_id=:a ORDER BY number DESC LIMIT 1", a=asset_id)
    return tx.need("asset_version", v[0]["id"]) if v else None


def _sizes(v: dict[str, Any]) -> dict[str, Any]:
    return {k: p.get("value") for k, p in ((v.get("recipe") or {}).get("parameters") or {}).items()}


def newest_like(tx: Tx, version_id: str) -> dict[str, Any]:
    """The newest version that continues this one. Every size of a ready-made thing is a version of its own,
    so there only one of the very same size counts as newer."""
    v = tx.need("asset_version", version_id)
    if tx.need("asset", v["asset_id"])["origin"] != "hangar":
        return latest(tx, v["asset_id"]) or v
    same = [w for w in tx.rows("asset_version", asset_id=v["asset_id"], order="number", desc=True) if _sizes(w) == _sizes(v)]
    return same[0] if same else v


def file_of(tx: Tx, version_id: str, role: str) -> str | None:
    f = tx.rows("version_file", version_id=version_id, role=role)
    return f[0]["blob_hash"] if f else None


def add_label(tx: Tx, version_id: str, label: str) -> None:
    v = tx.need("asset_version", version_id)
    if not label.strip():
        raise CortexaError("The label is empty.")
    tx.insert("version_label", id=new_id(), version_id=version_id, label=label.strip(), created_at=now_iso())
    a = tx.need("asset", v["asset_id"])
    events.record(tx, "version.labelled", project_id=a["project_id"], subject_type="asset", subject_id=a["id"],
                  version_id=version_id, label=label.strip())


def save_draft(tx: Tx, asset_id: str, recipe: dict[str, Any], base_version_id: str | None) -> None:
    tx.need("asset", asset_id)
    values = {"base_version_id": base_version_id, "recipe": json.dumps(recipe), "updated_at": now_iso()}
    if tx.get("asset_draft", asset_id):
        tx.update("asset_draft", asset_id, **values)
    else:
        tx.insert("asset_draft", asset_id=asset_id, **values)


def restore_to_draft(tx: Tx, version_id: str) -> dict[str, Any]:
    """'Return to v2' starts a new draft from v2. History is never rewound."""
    v = tx.need("asset_version", version_id)
    if v["recipe"] is None:
        raise CortexaError("That version was imported and has no recipe to edit.")
    save_draft(tx, v["asset_id"], v["recipe"], version_id)
    return tx.need("asset_draft", v["asset_id"])


def where_used(tx: Tx, asset_id: str) -> dict[str, Any]:
    q = "SELECT {} FROM asset_version v {} WHERE v.asset_id=:a"
    return {
        "standing": tx.sql(
            """SELECT i.id, i.name, s.name AS site, s.id AS site_id, s.body, v.number FROM installation i
               JOIN asset_version v ON v.id=i.version_id JOIN site s ON s.id=i.site_id
               WHERE v.asset_id=:a AND i.state='standing'""", a=asset_id),
        "missions": tx.sql(
            q.format("DISTINCT m.id, m.name, v.number",
                     "JOIN mission_node n ON n.version_id=v.id JOIN mission m ON m.id=n.mission_id"), a=asset_id),
        "tests": tx.sql(
            """SELECT e.id, e.title, e.verdict FROM experiment e
               WHERE json_extract(e.lock,'$.vehicle.asset_id')=:a OR json_extract(e.lock,'$.asset.asset_id')=:a""",
            a=asset_id),
    }


def compare(tx: Tx, a_id: str, b_id: str) -> dict[str, Any]:
    a, b = tx.need("asset_version", a_id), tx.need("asset_version", b_id)

    def flat(d: Any, prefix: str = "") -> dict[str, Any]:
        out: dict[str, Any] = {}
        items = d.items() if isinstance(d, dict) else enumerate(d) if isinstance(d, list) else ()
        for k, v in items:
            key = f"{prefix}.{v['id']}" if isinstance(d, list) and isinstance(v, dict) and "id" in v else f"{prefix}.{k}"
            if isinstance(v, (dict, list)):
                out |= flat(v, key)
            else:
                out[key.lstrip(".")] = v
        return out

    def diff(x: Any, y: Any) -> list[dict[str, Any]]:
        fx, fy = flat(x or {}), flat(y or {})
        return [
            {"key": k, "before": fx.get(k), "after": fy.get(k)}
            for k in sorted(fx.keys() | fy.keys()) if fx.get(k) != fy.get(k)
        ]

    return {
        "a": {"id": a["id"], "number": a["number"]}, "b": {"id": b["id"], "number": b["number"]},
        "recipe": diff(a["recipe"], b["recipe"]), "properties": diff(a["properties"], b["properties"]),
        "display": [file_of(tx, a_id, "display"), file_of(tx, b_id, "display")],
    }
