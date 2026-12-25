"""Completing real things with open parts: what the page shows, what is kept, and the full test in a process of its own (D-92, D-93)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from cortexa.astro import frozen
from cortexa.completing.kinds import KINDS, Kind, Look, kind_of
from cortexa.core.errors import CortexaError
from cortexa.experiments import records
from cortexa.gaps import ledger
from cortexa.gaps import ranges as G
from cortexa.gaps.stages import Slot, told
from cortexa.industry.register import register
from cortexa.registry.db import Database, Tx
from cortexa.simulation.jobs import Kind as Work
from cortexa.simulation.jobs import Supervisor, python_worker
from cortexa.simulation.trials import Trials

OUTCOME = {"agrees": "within_limits", "doubtful": "within_limits", "contradicts": "exceeds_limit", "nothing": "insufficient_data", "unsettled": "not_converged"}


class Completing:
    def __init__(self, db: Database, jobs: Supervisor, trials: Trials, datasets: Path, horizons: Path) -> None:
        self.db, self.jobs, self.trials, self.datasets, self.horizons = db, jobs, trials, datasets, horizons
        jobs.register("completion", Work(python_worker("gaps"), timeout=1800, needs_mb=300, finish=self._tested, environment={"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}))

    # -- all of them ---------------------------------------------------------------------------------------------------------------
    def overview(self, project_id: str) -> dict[str, Any]:
        r = register()
        with self.db.begin() as tx:
            mine = {c["entry"]: c for c in tx.rows("completion", project_id=project_id)}
            saved = {k: ledger.versions(tx, c["id"]) for k, c in mine.items()}
            tests = self._tests(tx, project_id)
        groups = []
        for k in KINDS.values():
            rows = []
            for x in k.things():
                filled = [s for s in x.open if s.id in (mine[x.id]["draft"]["values"] if x.id in mine else {})]
                last = next((t for t in tests if t["lock"].get("entry") == x.id), None)
                rows.append({**r.brief(x.entry), "open": len(x.open), "filled": len(filled), "estimates": len([s for s in x.slots if s.state == "estimate"]), "versions": len(saved.get(x.id, [])),
                             "latest": {"id": v[-1]["id"], "number": v[-1]["number"]} if (v := saved.get(x.id)) else None, "last": last["metrics"].get("verdict") if last else None})
            groups.append({"id": k.id, "name": k.group, "word": k.word, "rows": sorted(rows, key=lambda x: (not x["filled"] and not x["versions"], not x["open"], x["open"], x["name"])), "left_out": k.left_out()})
        return {"groups": groups}

    @staticmethod
    def _tests(tx: Tx, project_id: str) -> list[dict[str, Any]]:
        return tx.rows("experiment", order="created_at", desc=True, project_id=project_id, kind="completion")

    # -- one of them -----------------------------------------------------------------------------------------------------------------
    def form(self, project_id: str, entry: str, values: dict[str, float] | None = None) -> dict[str, Any]:
        """Everything about one thing. `values`: figures that are being tried and are not kept."""
        k, x = self._open(entry)
        with self.db.begin() as tx:
            d = ledger.draft(tx, project_id, entry)
            row = ledger.row(tx, project_id, entry)
            versions = ledger.versions(tx, row["id"]) if row else []
            tests = [t for t in self._tests(tx, project_id) if t["lock"].get("entry") == entry]
        used = ledger.clean(x, values) if values is not None else d["values"]
        look = k.look(x, used, tests)
        a = look.ranges
        ranges = {r.slot.id: r for r in a.ranges}
        left = len([s for s in x.open if s.id not in used])
        cures = k.cures(x, used, tests) if look.word == "contradicts" or (left and a.tried and a.blocked) else []
        pieces = [{"count": 1, **p} for p in k.pieces(x)]
        return {"entry": register().brief(x.entry), "kind": k.id, "words": {"thing": k.word, "group": k.group, "whole": k.whole, "parts": k.parts_word, "use": k.use, "method": k.method}, "said": k.said(x), "stages": pieces,
                "slots": [self._slot(k, x, s, used, d["from"], ranges.get(s.id), look) for s in x.slots], "left": left, "facts": [f.as_dict() for f in look.facts], "verdict": look.word, "summary": look.text,
                "blocked": a.blocked if a.tried else "", "ignored": list(look.ignored), "variants": {"left": a.left, "tried": a.tried}, "suggestion": a.version, "cures": cures,
                "versions": [{"id": v["id"], "number": v["number"], "message": v["message"], "created_at": v["created_at"], "values": v["choices"]["values"], "from": v["choices"]["from"], "same": v["choices"]["values"] == used} for v in versions],
                "tests": [{"id": t["id"], "version_id": t["lock"].get("version_id"), "version": t["lock"].get("version"), "created_at": t["created_at"], "summary": t["assessment"]["summary"], "outcome": t["outcome"],
                           **{q: t["metrics"].get(q) for q in ("verdict", "facts", "loads", "steps", "notes", "series", "place", "figures")}} for t in tests],
                "pad": k.place(x), "trust": k.trust(), "limits": k.limits, "assumptions": k.assumptions}

    @staticmethod
    def _slot(k: Kind, x: Any, s: Slot, used: dict[str, float], origins: dict[str, str], r: G.Range | None, look: Look | None) -> dict[str, Any]:
        given = (x.stages[s.stage].figures if hasattr(x, "stages") else x.parts[s.stage].figures if hasattr(x, "parts") else x.entry["figures"]).get(s.key) if s.stage >= 0 else None
        before = (look.before.get(s.id) if look else None) or k.prior(x, s)
        v = used.get(s.id)
        narrowed = 0.0 if r is None or r.low is None or not r.high or before.high <= before.low else max(0.0, 1 - math.log(r.high / r.low) / math.log(before.high / before.low))
        return {"id": s.id, "stage": s.stage, "key": s.key, "name": s.name, "unit": s.unit, "state": s.state, "value": v, "text": told(v, s.key) if v is not None else "", "from": origins.get(s.id, "") if v is not None else "",
                "estimate": told(float(given["value"]), s.key) if given and given.get("value") is not None else "", "note": (given or {}).get("note", ""),
                "ever": [before.low, before.high], "ever_text": [told(G.neat(before.low), s.key), told(G.neat(before.high), s.key)], "why": before.why,
                "left": [r.low, r.high] if r and r.low is not None else None, "left_text": [told(G.neat(r.low), s.key), told(G.neat(float(r.high or 0)), s.key)] if r and r.low is not None else None,
                "sure": [r.from_, r.to] if r and r.from_ is not None else None, "told": round(narrowed, 2) if r else None}

    def options(self, project_id: str, entry: str, slot_id: str, values: dict[str, float]) -> dict[str, Any]:
        """What could fill one place, with everything else as it is."""
        k, x = self._open(entry)
        slot = x.slot(slot_id)
        if slot is None:
            raise CortexaError(f"This {k.word} has no such open part.")
        used = ledger.clean(x, values)
        with self.db.begin() as tx:
            tests = [t for t in self._tests(tx, project_id) if t["lock"].get("entry") == entry]
        rng, offered = k.offer(x, slot, used, tests, self.trials.shelf())
        return {"slot": self._slot(k, x, slot, used, {}, rng, None), "options": [o.as_dict() for o in offered], "trust": k.trust_row(x, slot, used)}

    @staticmethod
    def _open(entry: str) -> tuple[Kind, Any]:
        k = kind_of(entry)
        x = k.read(entry)
        if not x.slots:
            raise CortexaError(f"Nothing is open in this {k.word}: every figure that the calculations need is published.")
        return k, x

    # -- keeping and testing ------------------------------------------------------------------------------------------------------------
    def keep(self, project_id: str, entry: str, values: dict[str, float], origins: dict[str, str]) -> None:
        _, x = self._open(entry)
        with self.db.begin() as tx:
            ledger.keep(tx, project_id, entry, ledger.clean(x, values), origins)

    def commit(self, project_id: str, entry: str, message: str) -> dict[str, Any]:
        _, x = self._open(entry)
        with self.db.begin() as tx:
            return ledger.commit(tx, project_id, x, message)

    def test(self, version_id: str) -> str:
        with self.db.begin() as tx:
            v, row = ledger.version(tx, version_id)
        k, x = self._open(row["entry"])
        name = x.entry["name"]
        lock = {"entry": x.id, "version_id": v["id"], "version": v["number"], "digest": v["digest"], "vehicle": {"name": name, "register": x.id}}
        inputs = {"kind": k.id, "entry": x.id, "values": v["choices"]["values"], "number": v["number"], "datasets": str(self.datasets), "horizons": str(self.horizons), "moment": frozen.ARRANGEMENT, **k.inputs(x),
                  "record": {"lock": lock, "setup": {"values": v["choices"]["values"], "from": v["choices"]["from"]}}}
        return self.jobs.submit("completion", f"{name}, completed, version {v['number']}: test against what is published", inputs, project_id=row["project_id"])

    def _tested(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        spec = json.loads((folder / "job.json").read_text())
        rec, r = spec["inputs"]["record"], (result or {}).get("completion") if state == "succeeded" else None
        k = KINDS[spec["inputs"].get("kind", "rocket")]
        headline: dict[str, Any] = {}
        if r:
            if "leo" in r["loads"]:
                headline["payload_kg"] = round(r["loads"]["leo"])
            if r.get("spare_ms") is not None:
                headline["spare_ms"] = round(r["spare_ms"])
        with self.db.begin() as tx:
            job = tx.need("job", id)
            row = records.create(
                tx, project_id=job["project_id"], kind="completion", title=spec["title"], lock=rec["lock"], setup=rec["setup"], execution={"method": k.method, "job": id, "state": state},
                metrics={"headline": headline, "kind": k.id, **r} if r else {"headline": {}},
                outcome=OUTCOME[r["verdict"]] if r else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"), summary=r["summary"] if r else (result or {}).get("message", ""),
                fidelity="L1", evidence="E1" if r else "E0", assumptions=k.assumptions, limits=k.limits, warnings=[f["means"] for f in r["facts"] if f["state"] == "doubtful"] + r["notes"] if r else [],
                event=("completion.tested", {"version": rec["lock"]["version"], "entry": rec["lock"]["entry"]}) if r else None)
            tx.update("job", id, experiment_id=row["id"])

    # -- used elsewhere --------------------------------------------------------------------------------------------------------------------
    def as_invention(self, version_id: str) -> dict[str, Any]:
        """A completed suit in the terms of the proving ground, so that the owner can develop it further there."""
        from cortexa.completing import suit_full, suits

        with self.db.begin() as tx:
            v, row = ledger.version(tx, version_id)
        k, x = self._open(row["entry"])
        if k.id != "suit":
            raise CortexaError("Only suits go to the proving ground.")
        values = suit_full.described(x, v["choices"]["values"])
        _, where = suit_full.place(x)
        world = {"body": where["body"], "place": where["place"], "lat": where["lat"], "lon": where["lon"]} if where else {}
        published = {f.id: x.basis(f.register) for f in suits.fields() if f.register and x.value(f.register) is not None}
        return {"name": f"{x.entry['name']}, completed", "values": {a: b for a, b in values.items() if a != "strength"} | world, "published": published, "entered": [f.id for f in suits.fields() if f"0.{f.register}" in v["choices"]["values"]],
                "number": v["number"], "project_id": row["project_id"], "entry": x.id}
