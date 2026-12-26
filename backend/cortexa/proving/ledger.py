"""The owner's inventions in the database: drafts, versions, and the evidence gathered for each version."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import Conflict, CortexaError
from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.experiments import records
from cortexa.proving import ladder, models
from cortexa.proving.judges import judge, kind
from cortexa.proving.trials import BY_ID
from cortexa.registry import events
from cortexa.registry.db import Tx


def _words(text: str, what: str, most: int, need: bool = True) -> str:
    text = " ".join(text.split())
    if need and not text:
        raise CortexaError(f"{what} is missing.")
    if len(text) > most:
        raise CortexaError(f"{what} is too long; {most} characters at most.")
    return text


def create(tx: Tx, project_id: str, kind_id: str, name: str, purpose: str, model: str = "") -> dict[str, Any]:
    k = kind(kind_id)
    if model and model not in k.models:
        raise CortexaError("An invention cannot begin from this hardware.")
    tx.need("project", project_id)
    values, origins, _ = models.begin(k, model)
    now = now_iso()
    row = tx.insert("invention", id=new_id(), project_id=project_id, kind=k.id, name=_words(name, "The name", 80), purpose=_words(purpose, "The purpose", 2000, False),
                    draft={"values": values, "origins": origins, "model": model}, state="active", created_at=now, updated_at=now)
    events.record(tx, "invention.created", project_id=project_id, subject_type="invention", subject_id=row["id"], name=row["name"], begins_from=model or None)
    return row


def change(tx: Tx, id: str, *, name: str | None = None, purpose: str | None = None, values: dict[str, Any] | None = None, state: str | None = None, source: str = "You") -> dict[str, Any]:
    """Changes the draft. A value that differs from before is from then on marked as entered. `source`: by whom."""
    row = tx.need("invention", id)
    new: dict[str, Any] = {"updated_at": now_iso()}
    if name is not None:
        new["name"] = _words(name, "The name", 80)
    if purpose is not None:
        new["purpose"] = _words(purpose, "The purpose", 2000, False)
    if state is not None:
        new["state"] = state
    if values is not None:
        k = kind(row["kind"])
        before, clean = row["draft"], k.clean(values)
        origins = {f: o for f, o in before["origins"].items() if f in clean and clean[f] == before["values"].get(f)}
        for f, v in clean.items():
            if before["values"].get(f) != v:
                origins[f] = {"basis": "entered", "source": source}
        new["draft"] = {**before, "values": clean, "origins": origins}
    tx.update("invention", id, **new)
    return tx.need("invention", id)


def save(tx: Tx, id: str, message: str = "") -> dict[str, Any]:
    """A version that can never be changed again. Its evidence begins from nothing."""
    row = tx.need("invention", id)
    past = tx.rows("invention_version", order="number", desc=True, invention_id=id)
    choices = {k: row["draft"][k] for k in ("values", "origins", "model")}
    mark = digest({"name": row["name"], "purpose": row["purpose"], "values": choices["values"]})
    if past and past[0]["digest"] == mark:
        raise Conflict(f"Nothing has changed since version {past[0]['number']}.")
    v = tx.insert("invention_version", id=new_id(), invention_id=id, number=past[0]["number"] + 1 if past else 1, parent_id=past[0]["id"] if past else None,
                  message=_words(message, "The remark", 400, False), name=row["name"], purpose=row["purpose"], choices=choices, digest=mark, created_at=now_iso())
    events.record(tx, "invention.version", project_id=row["project_id"], subject_type="invention", subject_id=id, name=row["name"], number=v["number"], digest=mark)
    return v


def proofs(tx: Tx, project_id: str) -> dict[str, list[dict[str, Any]]]:
    """Every test and review of every version, and every calculation of its ranges, newest first."""
    out: dict[str, list[dict[str, Any]]] = {}
    for r in tx.rows("experiment", order="created_at", desc=True, project_id=project_id, kind=("proving", "review", "ranges")):
        out.setdefault(str(r["lock"].get("version_id")), []).append(r)
    return out


def evidence(tx: Tx, version: dict[str, Any], project_id: str) -> list[dict[str, Any]]:
    return proofs(tx, project_id).get(version["id"], [])


def _brief(tx: Tx, row: dict[str, Any], proven: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    k = kind(row["kind"])
    versions = []
    for v in tx.rows("invention_version", order="number", desc=True, invention_id=row["id"]):
        s = ladder.standing(k, v, proven.get(v["id"], []))
        versions.append({"id": v["id"], "number": v["number"], "message": v["message"], "created_at": v["created_at"], "level": s["level"], "next": s["next"]})
    return {**{x: row[x] for x in ("id", "project_id", "kind", "name", "purpose", "state", "created_at", "updated_at")}, "kind_name": k.name, "versions": versions}


def listing(tx: Tx, project_id: str) -> list[dict[str, Any]]:
    proven = proofs(tx, project_id)  # read once: with many inventions this list is long
    return [_brief(tx, r, proven) for r in tx.rows("invention", order="updated_at", desc=True, project_id=project_id)]


def full(tx: Tx, id: str) -> dict[str, Any]:
    row = tx.need("invention", id)
    k = kind(row["kind"])
    out = _brief(tx, row, proofs(tx, row["project_id"]))
    past = tx.rows("invention_version", order="number", desc=True, invention_id=id)
    mark = digest({"name": row["name"], "purpose": row["purpose"], "values": row["draft"]["values"]})
    return out | {"draft": row["draft"], "missing": [f.id for f in k.missing(row["draft"]["values"])], "parts": ladder.parts(k, row["draft"]["values"]),
                  "unsaved": not past or past[0]["digest"] != mark}


def version(tx: Tx, id: str) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    v = tx.need("invention_version", id)
    row = tx.need("invention", v["invention_id"])
    return v, row, evidence(tx, v, row["project_id"])


def keep_test(tx: Tx, v: dict[str, Any], row: dict[str, Any], step: str, result: dict[str, Any], facility: str | None, files: dict[str, str] | None = None) -> dict[str, Any]:
    s, j = BY_ID[step], judge(row["kind"])
    title = f"{v['name']}, version {v['number']}: {s.name.lower()}"
    first = result["cases"][0] if result["cases"] else {}
    return records.create(
        tx, project_id=row["project_id"], kind="proving", title=title,
        lock={"invention_id": row["id"], "version_id": v["id"], "version": v["number"], "digest": v["digest"], "step": step},
        setup={"step": s.name, "facility": facility, "place": v["choices"]["values"].get("place")}, execution={"method": j.METHOD},
        metrics={"headline": {"level": s.level, **first.get("figures", {})}, "cases": result["cases"]}, outcome=result["outcome"], summary=result["summary"],
        fidelity="L1", evidence="E1", assumptions=j.ASSUMPTIONS, limits=j.LIMITS, files=files, event=("invention.tested", {"step": step, "version": v["number"]}))


def keep_use(tx: Tx, v: dict[str, Any], row: dict[str, Any], programme: str, flight: str) -> None:
    """The invention was used on a mission of the owner's that met its requirements."""
    j = judge(row["kind"])
    records.create(
        tx, project_id=row["project_id"], kind="proving", title=f"{v['name']}, version {v['number']}: used on a mission",
        lock={"invention_id": row["id"], "version_id": v["id"], "version": v["number"], "digest": v["digest"], "step": "mission"}, setup={"step": "Mission", "facility": None, "place": v["choices"]["values"].get("place"), "programme": programme, "flight": flight},
        execution={}, metrics={"headline": {"level": 9}, "cases": []}, outcome="within_limits", summary=f"Taken along on the mission of “{programme}”, which met its requirements.", fidelity="L1", evidence="E1",
        assumptions=j.ASSUMPTIONS, limits=[*j.LIMITS, "The mission was calculated in Cortexa. Nothing was flown in reality."], event=("invention.tested", {"step": "mission", "version": v["number"]}))


def keep_review(tx: Tx, v: dict[str, Any], row: dict[str, Any], id: str, result: dict[str, Any]) -> dict[str, Any]:
    name = ladder.REVIEWS[id][0]
    passed = result["answer"] != "not ready"
    todo = [p["text"] for p in result["points"] if p["state"] != "met"]
    summary = result["answer"].capitalize() + "." + (f" {len(todo)} point{'s' if len(todo) != 1 else ''} to settle." if todo else "")
    return records.create(
        tx, project_id=row["project_id"], kind="review", title=f"{v['name']}, version {v['number']}: {name.lower()}",
        lock={"invention_id": row["id"], "version_id": v["id"], "version": v["number"], "digest": v["digest"], "step": id}, setup={"review": name}, execution={},
        metrics={"headline": {}, **result}, outcome="within_limits" if passed else "exceeds_limit", summary=summary, fidelity="L0", evidence="E0",
        assumptions=["Judged by the published rules of NASA, from the evidence recorded in Cortexa."],
        limits=["No agency and no expert has seen this. A review in Cortexa is not an approval."], event=("invention.reviewed", {"review": id, "answer": result["answer"], "version": v["number"]}))
