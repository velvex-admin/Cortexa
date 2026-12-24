"""Missions: what depends on what, and what each link actually rests on (D-36)."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.registry import events
from cortexa.registry.db import Tx

STATUSES = ("satisfied", "violated", "stale", "incomplete", "assumed")
FITS = {
    "launches_from": ("vehicle", "site"), "transports": ("vehicle", "cargo"), "delivers_to": ("vehicle", "site"),
}


def create(tx: Tx, project_id: str, name: str, goal: str = "", seeded: bool = False) -> dict[str, Any]:
    tx.need("project", project_id)
    if not name.strip():
        raise CortexaError("A mission needs a name.")
    now = now_iso()
    m = tx.insert("mission", id=new_id(), project_id=project_id, name=name.strip(), goal=goal, created_at=now, updated_at=now)
    events.record(tx, "mission.created", project_id=project_id, subject_type="mission", subject_id=m["id"], name=m["name"],
                  seeded=seeded)
    return m


def save(tx: Tx, id: str, *, name: str, goal: str, nodes: list[dict[str, Any]], links: list[dict[str, Any]]) -> None:
    """Replace the plan as drawn. Results it once rested on stay in their own records."""
    m = tx.need("mission", id)
    known = {n["id"] for n in nodes}
    for d in links:
        if d["source_id"] not in known or d["target_id"] not in known:
            raise CortexaError("A link has lost one of its ends.")
    tx.sql("DELETE FROM dependency WHERE mission_id=:m", m=id)
    tx.sql("DELETE FROM mission_node WHERE mission_id=:m", m=id)
    for n in nodes:
        tx.insert("mission_node", id=n["id"], mission_id=id, kind=n["kind"], name=n["name"], site_id=n.get("site_id"),
                  version_id=n.get("version_id"), x=n.get("x", 0), y=n.get("y", 0))
    for d in links:
        want = FITS.get(d["kind"])
        kinds = {n["id"]: n["kind"] for n in nodes}
        if want and (kinds[d["source_id"]] != want[0] or kinds[d["target_id"]] not in (want[1], "facility" if want[1] == "cargo" else want[1])):
            raise CortexaError("That kind of link does not fit those two things.")
        tx.insert("dependency", id=d["id"], mission_id=id, source_id=d["source_id"], target_id=d["target_id"], kind=d["kind"],
                  requirement=d.get("requirement"), assumed=int(d.get("assumed", True)), evidence_id=None)
    tx.update("mission", id, name=name.strip() or m["name"], goal=goal, updated_at=now_iso())


def _mass(tx: Tx, d: dict[str, Any], cargo: dict[str, Any]) -> float | None:
    v = _version(tx, cargo["version_id"])
    return (d["requirement"] or {}).get("mass_kg") or (v or {}).get("properties", {}).get("facts", {}).get("mass_kg")


def _load(tx: Tx, vehicle: dict[str, Any], nodes: dict[str, Any], links: list[dict[str, Any]]) -> tuple[float, int, bool]:
    """Everything the plan puts aboard this vehicle: kilograms, how many things, and whether every mass is known."""
    masses = [_mass(tx, x, nodes[x["target_id"]]) for x in links if x["kind"] == "transports" and x["source_id"] == vehicle["id"]]
    return sum(m for m in masses if m), len(masses), all(masses)


def _version(tx: Tx, id: str | None) -> dict[str, Any] | None:
    return tx.get("asset_version", id) if id else None


def _latest_run(tx: Tx, kind: str, asset_id: str, **match: Any) -> dict[str, Any] | None:
    """The newest run with any version of this vehicle that meets every condition."""
    rows = [e for e in tx.rows("experiment", order="created_at", desc=True, kind=kind)
            if e["lock"].get("vehicle", {}).get("asset_id") == asset_id and all(m(e) for m in match.values())]
    return rows[0] if rows else None


def _goes_to(e: dict[str, Any]) -> set[str]:
    """The worlds a flight went to, beyond the one it started from."""
    out = set()
    for s in (e["setup"].get("plan") or {}).get("steps") or []:
        out |= {s["world"]} if s.get("world") else {"moon"} if s.get("do") == "around" else {"earth"} if s.get("do") == "home" else set()
    return out


def evaluate(tx: Tx, id: str) -> dict[str, Any]:
    """Work out every link's status from what is recorded. Nothing recorded is altered."""
    m = tx.need("mission", id)
    nodes = {n["id"]: n for n in tx.rows("mission_node", mission_id=id)}
    links = tx.rows("dependency", mission_id=id)
    out = [_status(tx, d, nodes[d["source_id"]], nodes[d["target_id"]], nodes, links) for d in links]
    lock = {
        "nodes": {n["id"]: {"version_id": n["version_id"], "site_id": n["site_id"]} for n in nodes.values()},
        "evidence": {s["id"]: s["evidence_id"] for s in out},
    }
    key = digest({"lock": lock, "s": [(s["id"], s["status"]) for s in out]})
    last = tx.sql("SELECT lock FROM mission_evaluation WHERE mission_id=:m ORDER BY created_at DESC LIMIT 1", m=id)
    if out and (not last or last[0]["lock"].get("digest") != key):
        tx.insert("mission_evaluation", id=new_id(), mission_id=id, lock={**lock, "digest": key},
                  statuses={s["id"]: s["status"] for s in out}, created_at=now_iso())
    history = tx.sql("SELECT id, statuses, created_at FROM mission_evaluation WHERE mission_id=:m ORDER BY created_at DESC LIMIT 20", m=id)
    return {**m, "nodes": list(nodes.values()), "links": [{**d, **s} for d, s in zip(links, out, strict=True)], "history": history}


def _status(tx: Tx, d: dict[str, Any], a: dict[str, Any], b: dict[str, Any], nodes: dict[str, Any],
            links: list[dict[str, Any]]) -> dict[str, Any]:
    def say(status: str, why: str, evidence: dict[str, Any] | None = None) -> dict[str, Any]:
        grade = f"{evidence['fidelity']} {evidence['evidence']}" if evidence else None
        return {"id": d["id"], "status": status, "why": why, "evidence_id": evidence["id"] if evidence else None, "grade": grade}

    def fall_back(why: str) -> dict[str, Any]:
        return say("assumed", "Taken on trust") if d["assumed"] else say("incomplete", why)

    def too_light(aboard: float | None, run: dict[str, Any], how: str) -> dict[str, Any] | None:
        """A flight with an empty hold proves nothing about a full one. One that failed already fails with more."""
        total, _, _ = _load(tx, a, nodes, links)
        if aboard is None or total <= aboard * 1.001 or run["verdict"] != "holds":
            return None
        return say("stale", f"Last {how} with {aboard / 1000:,.1f} t aboard, but this plan loads {total / 1000:,.1f} t", run)

    v = _version(tx, a["version_id"])
    if d["kind"] == "launches_from":
        if not v or not b["site_id"]:
            return say("incomplete", "Choose a vehicle and a site")
        run = _latest_run(tx, "flight", v["asset_id"], site=lambda e: e["site_id"] == b["site_id"])
        if run is None:
            return fall_back("Not flown from here yet")
        if run["lock"]["vehicle"]["version_id"] != v["id"]:
            return say("stale", "Last flown with another version of the vehicle", run)
        if run["verdict"] == "no_answer":
            return say("incomplete", "The last attempt gave no answer", run)
        if short := too_light(run["setup"].get("payload_kg"), run, "flown"):
            return short
        return say("satisfied" if run["verdict"] == "holds" else "violated", run["assessment"]["summary"], run)
    if d["kind"] == "transports":
        facts = (v or {}).get("properties", {}).get("facts", {})
        mass, room = _mass(tx, d, b), facts.get("payload_kg")
        if not mass or not room:
            return fall_back("The mass of the cargo or the vehicle's capacity is not known")
        total, count, _ = _load(tx, a, nodes, links)
        return say("satisfied" if total <= room else "violated",
                   f"{mass / 1000:,.1f} t of cargo{f', {total / 1000:,.1f} t with everything else aboard' if count > 1 else ''}, room for {room / 1000:,.1f} t")
    if d["kind"] == "delivers_to":
        site = tx.get("site", b["site_id"]) if b["site_id"] else None
        if not v or not site:
            return say("incomplete", "Choose a vehicle and a site")
        homes = [nodes[x["target_id"]] for x in links if x["kind"] == "launches_from" and x["source_id"] == a["id"]]
        home = tx.get("site", homes[0]["site_id"]) if homes and homes[0]["site_id"] else None
        origin = home["body"] if home else None
        run = _latest_run(tx, "flight", v["asset_id"], target=lambda e: site["body"] in _goes_to(e), origin=lambda e: origin is None or e["lock"].get("site", {}).get("body") == origin)
        if run is None:
            return fall_back("No flight there with this vehicle yet")
        if run["lock"]["vehicle"]["version_id"] != v["id"]:
            return say("stale", "Last flown there with another version of the vehicle", run)
        if run["verdict"] == "no_answer":
            return say("incomplete", "The last attempt gave no answer", run)
        if short := too_light(run["setup"].get("payload_kg"), run, "flown there"):
            return short
        return say("satisfied" if run["verdict"] == "holds" else "violated", run["assessment"]["summary"], run)
    return fall_back("Nothing backs this up yet")
