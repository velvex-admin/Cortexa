"""Asks for a search, keeps its answer, and puts a proposal into the draft of the invention (D-91)."""

from __future__ import annotations

import json
from dataclasses import asdict
from itertools import product
from pathlib import Path
from typing import Any

from cortexa.core.errors import Conflict, CortexaError
from cortexa.experiments import records
from cortexa.proving import ledger
from cortexa.proving.judges import judge, trusted, usable
from cortexa.proving.ladder import THIN
from cortexa.registry.db import Database, Tx
from cortexa.search import parts as P
from cortexa.search import reference, run
from cortexa.search.problem import axes
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

METHOD = "Differential evolution over the sizes, for every combination of parts; conditions by the rule of Deb; unfavourable combinations added as cases until the design holds in 95 of 100"
ASSUMPTIONS = [
    "Each part weighs what its size times one figure gives. Fittings, cases and cables between the parts are not counted unless that figure contains them.",
    "Whatever the search did not change stays as it is in this version.",
    "Every proposal must hold in all tests of the ladder that need no choice of a facility: laboratory, conditions, the place in all seasons, and the full test sequence.",
]
LIMITS = [
    "A search uses every weakness of the calculations. What they do not contain, it does not see: read the limits of the calculations before you trust a proposal.",
    "It finds the best design among those that it may try. It does not invent a new principle.",
    "It is not proven that no better design exists. The same question always gives the same answer.",
    "A proposal has not been tested. Save it as a version; it begins at the bottom of the ladder like any other.",
]


class Searches:
    def __init__(self, db: Database, jobs: Supervisor, datasets: Path, horizons: Path) -> None:
        self.db, self.jobs, self.datasets, self.horizons = db, jobs, datasets, horizons
        jobs.register("search", Kind(python_worker("search"), timeout=7200, needs_mb=500, finish=self._found, environment={"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}))

    @staticmethod
    def cases() -> list[dict[str, Any]]:
        return [c.as_dict() for c in reference.cases()]

    # -- what can be asked ------------------------------------------------------------------------------------------------------
    def form(self, version_id: str) -> dict[str, Any]:
        """What a search may change in this version, within which limits, and what each part weighs."""
        with self.db.begin() as tx:
            v, row, _ = ledger.version(tx, version_id)
        j = judge(row["kind"])
        kind, values = j.KIND, j.KIND.clean(v["choices"]["values"])
        sets = {id: [o.id for o in kind.get(id).options] for id in P.CHOICES[kind.id]}
        parts: dict[str, dict[str, Any]] = {}
        shown = {f.id: f for f in kind.shown(values)}
        for c in ([dict(zip(sets, x, strict=True)) for x in product(*sets.values())] if sets else [{}]):
            full = values | c
            full |= {f.id: f.start for f in kind.missing(full) if f.start is not None}
            here = all(values.get(k) == x for k, x in c.items())
            shown |= {f.id: f for f in kind.shown(full)}
            try:
                made = P.of(kind.id, full)
                kg = P.weigh(made, full)
            except (KeyError, TypeError):  # a value without which the mass cannot be worked out is still empty
                continue
            for p in made:
                for f in p.figures or (None,):
                    parts.setdefault(f"{p.id}/{f.source if f else ''}", {"id": p.id, "name": p.name, "sizes": list(p.fields), "figure": asdict(f) if f else None, "now": here, "kg": round(kg[p.id], 3) if here else None})
        free = P.FREE.get(kind.id, {})
        priced = {s for p in parts.values() for s in p["sizes"]}
        sizes = []
        for f in kind.fields:
            if f.id not in shown or f.id in kind.aim or f.options or (f.id not in priced and f.id not in free):
                continue
            r = run.span(kind, f.id, values)
            sizes.append({"id": f.id, "name": f.name, "unit": f.unit, "now": values.get(f.id), "low": float(f"{r[0]:.3g}") if r else None, "high": float(f"{r[1]:.3g}") if r else None, "use": f.id in P.USUAL[kind.id] and r is not None,
                          "free": free.get(f.id, "") if f.id not in priced else "", "care": P.CARE.get(kind.id, {}).get(f.id, ""), "only": list(f.only) if f.only else None})
        choices = []
        for id in sets:
            f, level = kind.get(id), run.levels(kind, id)
            choices.append({"id": id, "name": f.name, "now": values.get(id), "options": [{"id": o.id, "name": o.name, "level": level[o.id], "use": values.get(id) == o.id or (o.id != "own" and (kind.id, id, o.id) not in P.APART), "apart": P.APART.get((kind.id, id, o.id), "")} for o in f.options]})
        whole = P.WHOLE.get(kind.id, ())
        return {"kind": kind.id, "sizes": sizes, "choices": choices, "parts": list(parts.values()), "whole": [kind.get(m).name for m in whole], "kg": sum(values.get(m) or 0 for m in whole) if whole else None,
                "reserve": THIN, "most": run.MOST, "assumptions": ASSUMPTIONS, "limits": LIMITS, "missing": [f.name for f in kind.missing(values)], "past": self.past(version_id)}

    def past(self, version_id: str) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            _, row, _ = ledger.version(tx, version_id)
            rows = tx.rows("experiment", order="created_at", desc=True, project_id=row["project_id"], kind="search")
        return [{"id": r["id"], "created_at": r["created_at"], "summary": r["assessment"]["summary"], "verdict": r["verdict"]} for r in rows if r["lock"].get("version_id") == version_id]

    # -- the search ---------------------------------------------------------------------------------------------------------------
    def start(self, version_id: str, *, goal: str, change: dict[str, tuple[float, float]], choices: dict[str, list[str]], figures: dict[str, float], reserve: float, most: float | None, level: int) -> str:
        with self.db.begin() as tx:
            v, row, _ = ledger.version(tx, version_id)
        trusted(row["kind"])
        reference.trusted()
        j = judge(row["kind"])
        kind = j.KIND
        values, leave, said = usable(j, v["choices"]["values"])
        known = {f.id for f in kind.fields}
        allowed = {f for c in [values, *({**values, k: o.id} for k in P.CHOICES[kind.id] for o in kind.get(k).options)] for p in P.of(kind.id, c | {f.id: f.start for f in kind.missing(c) if f.start is not None}) for f in p.fields} | set(P.FREE.get(kind.id, {}))
        for id, (low, high) in change.items():
            if id not in known or id not in allowed:
                raise CortexaError("Only sizes whose mass is known, or that something else holds back, can be searched.")
            if not low <= high:
                raise CortexaError(f"{kind.get(id).name}: the largest value lies below the smallest.")
        if not change:
            raise CortexaError("Choose at least one size that the search may change.")
        if goal not in ("mass", "spare") and goal not in change:
            raise CortexaError("What shall be least must be one of the sizes that may change.")
        for id, options in choices.items():
            if id not in P.CHOICES[kind.id] or set(options) - {o.id for o in kind.get(id).options}:
                raise CortexaError("That part cannot be chosen by a search.")
        if any(x <= 0 for x in figures.values()):
            raise CortexaError("A mass must be greater than zero.")
        run.combinations(kind, values, choices, level)
        axes(kind, values, change)
        ask = {"kind": kind.id, "values": values, "origins": v["choices"]["origins"], "change": change, "choices": choices, "figures": figures, "goal": goal, "reserve": reserve, "most": most, "level": level,
               "leave": list(leave), "unknown": [f.id for f in kind.missing(kind.clean(v["choices"]["values"]))]}
        lock = {"invention_id": row["id"], "version_id": v["id"], "version": v["number"], "digest": v["digest"], "step": "search"}
        setup = {"goal": goal, "change": change, "choices": choices, "figures": figures, "reserve": reserve, "most": most, "level": level, "place": values.get("place"), "said": said}
        return self.jobs.submit("search", f"{v['name']}, version {v['number']}: search for a better design", {"datasets": str(self.datasets), "horizons": str(self.horizons), "ask": ask, "record": {"lock": lock, "setup": setup}}, project_id=row["project_id"])

    def _found(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        i = json.loads((folder / "job.json").read_text())
        rec, j, r = i["inputs"]["record"], judge(i["inputs"]["ask"]["kind"]), (result or {}).get("search") if state == "succeeded" else None
        with self.db.begin() as tx:
            job = tx.need("job", id)
            row = records.create(
                tx, project_id=job["project_id"], kind="search", title=i["title"], lock=rec["lock"], setup={"step": "Search", **rec["setup"]}, execution={"method": METHOD, "job": id, "state": state},
                metrics={"headline": {"calculations": r["count"], "kg": (r["robust"] or r["single"] or {}).get("kg")}, **r} if r else {"headline": {}},
                outcome=r["outcome"] if r else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"), summary=r["summary"] if r else (result or {}).get("message", ""),
                fidelity="L1", evidence="E1" if r else "E0", assumptions=[*ASSUMPTIONS, *j.ASSUMPTIONS], limits=[*LIMITS, *rec["setup"]["said"], *j.LIMITS],
                event=("invention.tested", {"step": "search", "version": rec["lock"]["version"]}) if r else None)
            tx.update("job", id, experiment_id=row["id"])

    # -- the answer ------------------------------------------------------------------------------------------------------------------
    def take(self, tx: Tx, experiment_id: str, which: str) -> str:
        """Puts a proposal into the draft. It becomes a version like any other, and begins at the bottom of the ladder."""
        e = tx.need("experiment", experiment_id)
        found = e["metrics"].get(which) if e["kind"] == "search" else None
        if not found:
            raise CortexaError("This search has no such proposal.")
        id = e["lock"]["invention_id"]
        if ledger.full(tx, id)["unsaved"]:
            raise Conflict("The draft holds changes that are not saved. Save them as a version first; then take over the proposal.")
        open_ = {f.id for f in judge(tx.need("invention", id)["kind"]).KIND.missing(tx.need("invention_version", e["lock"]["version_id"])["choices"]["values"])}
        ledger.change(tx, id, values={k: x for k, x in found["values"].items() if k not in open_}, source=f"Found by a search from version {e['lock']['version']}")
        return id
