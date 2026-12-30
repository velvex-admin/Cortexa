"""Sites, what stands on them, and the holdings counted from both (D-49)."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import Conflict, CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.core.worlds import WORLDS
from cortexa.registry import assets, events, kept
from cortexa.registry.db import Tx


def claim(
    tx: Tx, *, project_id: str, name: str, body: str, body_name: str, latitude: float, longitude: float,
    elevation: float | None, frame: str, seeded: bool = False,
) -> dict[str, Any]:
    tx.need("project", project_id)
    name = name.strip()
    if not name:
        raise CortexaError("A site needs a name.")
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise CortexaError("That position is not on the map.")
    s = tx.insert(
        "site", id=new_id(), project_id=project_id, name=name, body=body, latitude=latitude, longitude=longitude,
        elevation=elevation, frame=frame, state="held", claimed_at=now_iso(), released_at=None,
    )
    events.record(tx, "site.claimed", project_id=project_id, subject_type="site", subject_id=s["id"], name=name,
                  body=body, body_name=body_name, latitude=latitude, longitude=longitude, seeded=seeded)
    return s


def rename(tx: Tx, id: str, name: str) -> dict[str, Any]:
    s = tx.need("site", id)
    if name.strip() and name.strip() != s["name"]:
        tx.update("site", id, name=name.strip())
        events.record(tx, "site.renamed", project_id=s["project_id"], subject_type="site", subject_id=id,
                      before=s["name"], name=name.strip())
    return tx.need("site", id)


def release(tx: Tx, id: str) -> dict[str, Any]:
    s = tx.need("site", id)
    if s["state"] == "held":
        tx.update("site", id, state="released", released_at=now_iso())
        events.record(tx, "site.released", project_id=s["project_id"], subject_type="site", subject_id=id,
                      name=s["name"], body=s["body"])
    return tx.need("site", id)


def install(
    tx: Tx, *, site_id: str, version_id: str, name: str, east: float, north: float, heading: float,
    slope: float | None, body_name: str, lift: float = 0.0, replaces_id: str | None = None, seeded: bool = False,
) -> dict[str, Any]:
    s = tx.need("site", site_id)
    if s["state"] != "held":
        raise Conflict("That site is no longer yours; claim it again first.")
    v = tx.need("asset_version", version_id)
    i = tx.insert(
        "installation", id=new_id(), site_id=site_id, version_id=version_id, name=name, east=east, north=north,
        heading=heading % 360, lift=lift, slope=slope, state="standing", replaces_id=replaces_id, installed_at=now_iso(),
        removed_at=None,
    )
    events.record(
        tx, "structure.updated" if replaces_id else "structure.installed", project_id=s["project_id"],
        subject_type="installation", subject_id=i["id"], name=name, site=s["name"], site_id=site_id,
        body=s["body"], body_name=body_name, version_id=version_id, version_number=v["number"], seeded=seeded,
    )
    return i


def remove(tx: Tx, id: str, quiet: bool = False) -> dict[str, Any]:
    i = tx.need("installation", id)
    s = tx.need("site", i["site_id"])
    if i["state"] == "standing":
        tx.update("installation", id, state="removed", removed_at=now_iso())
        if not quiet:
            events.record(tx, "structure.removed", project_id=s["project_id"], subject_type="installation",
                          subject_id=id, name=i["name"], site=s["name"], body=s["body"])
    return tx.need("installation", id)


def move(tx: Tx, id: str, *, east: float, north: float, heading: float, slope: float | None, lift: float = 0.0) -> dict[str, Any]:
    i = tx.need("installation", id)
    if i["state"] != "standing":
        raise Conflict("That structure has been removed.")
    tx.update("installation", id, east=east, north=north, heading=heading % 360, slope=slope, lift=lift)
    s = tx.need("site", i["site_id"])
    events.record(tx, "structure.moved", project_id=s["project_id"], subject_type="installation", subject_id=id,
                  name=i["name"], east=east, north=north, heading=heading)
    return tx.need("installation", id)


def held(tx: Tx) -> list[dict[str, Any]]:
    """The owner's sites on the worlds there are, without those of projects that are put away."""
    away = {p["id"] for p in tx.rows("project", status="archived")}
    return [s for s in tx.rows("site", order="claimed_at", state="held") if s["body"] in WORLDS and s["project_id"] not in away]


def standing(tx: Tx, site_id: str | None = None) -> list[dict[str, Any]]:
    """Structures now standing, each with its design's figures and display file."""
    rows = tx.sql(
        """SELECT i.*, a.name AS asset_name, a.id AS asset_id, a.kind, a.hangar_key, a.origin, v.number, v.properties,
             (SELECT blob_hash FROM version_file f WHERE f.version_id=v.id AND f.role='display') AS display,
             (SELECT max(number) FROM asset_version w WHERE w.asset_id=a.id) AS latest_number
           FROM installation i JOIN asset_version v ON v.id=i.version_id JOIN asset a ON a.id=v.asset_id
           JOIN site s ON s.id=i.site_id
           WHERE i.state='standing' AND s.state='held' AND (:site IS NULL OR i.site_id=:site)
           ORDER BY i.installed_at""",
        site=site_id,
    )
    here = {s["id"] for s in held(tx)}
    rows = [r for r in rows if r["site_id"] in here]
    known: dict[str, int] = {}
    for r in rows:
        if r["origin"] == "hangar":
            if r["version_id"] not in known:
                known[r["version_id"]] = assets.newest_like(tx, r["version_id"])["number"]
            r["latest_number"] = known[r["version_id"]]
    return rows


def holdings(tx: Tx) -> dict[str, Any]:
    """Derived, never stored: everything the owner has, counted per world."""
    places = held(tx)
    on = {s["id"]: s["body"] for s in places}
    per: dict[str, dict[str, int]] = {}
    for s in places:
        per.setdefault(s["body"], {"sites": 0, "structures": 0})["sites"] += 1
    for r in tx.rows("installation", state="standing"):
        if r["site_id"] in on:
            per[on[r["site_id"]]]["structures"] += 1
    flights = tx.sql("""SELECT count(*) AS n FROM experiment e JOIN project p ON p.id=e.project_id
                        WHERE e.kind IN ('flight','launch') AND p.status!='archived'""")[0]["n"]
    return {"sites": len(places), "structures": sum(p["structures"] for p in per.values()), "flights": flights, "worlds": per, "places": places,
            "away": [{k: s[k] for k in ("id", "name", "body", "latitude", "longitude", "claimed_at", "project_id", "project")} for s in kept.places(tx.c.connection.driver_connection) if s["away"] and not s["gone"]]}
