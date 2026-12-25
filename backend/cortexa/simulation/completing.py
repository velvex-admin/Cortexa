"""Rockets with open parts: what the page shows, what is kept, and the full test in a process of its own (D-92)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.experiments import records
from cortexa.gaps import facts as F
from cortexa.gaps import ledger, options, trial
from cortexa.gaps import ranges as G
from cortexa.gaps.pads import pads
from cortexa.gaps.quick import most
from cortexa.gaps.stages import NAMES, Rocket, Slot, every, read, told
from cortexa.industry.register import FIGURES, register
from cortexa.registry.db import Database, Tx
from cortexa.simulation.jobs import Kind, Supervisor, python_worker
from cortexa.simulation.trials import Trials

METHOD = "Climb of the completed rocket to every orbit with a published payload, compared with what is published of the whole rocket"
ASSUMPTIONS = [
    "The rocket flies to its end; nothing is kept back for a return.",
    "Where the register names no mass for the nose, 72 kg for each square metre of its width are taken, as in Falcon 9.",
    "The transfer to the geostationary height is one burn of the last stage from a low orbit in the plane of the pad.",
]
LIMITS = [
    "A published fact can prove a part wrong. It cannot prove one right: other parts may agree with the same facts just as well.",
    "How often a false part goes unnoticed is measured on rockets whose parts are known, and stands on the page. For empty masses it is most of the time.",
    "What the parts are made of, how they are joined and whether they would survive the flight is not calculated.",
    "The register never changes. A completed rocket is yours, not the real one.",
]
OUTCOME = {"agrees": "within_limits", "doubtful": "within_limits", "contradicts": "exceeds_limit", "nothing": "insufficient_data", "unsettled": "not_converged"}


class Completing:
    def __init__(self, db: Database, jobs: Supervisor, trials: Trials) -> None:
        self.db, self.jobs, self.trials = db, jobs, trials
        jobs.register("completion", Kind(python_worker("gaps"), timeout=1800, needs_mb=300, finish=self._tested, environment={"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}))

    # -- all of them ---------------------------------------------------------------------------------------------------------------
    def overview(self, project_id: str) -> dict[str, Any]:
        r = register()
        with self.db.begin() as tx:
            mine = {c["entry"]: c for c in tx.rows("completion", project_id=project_id)}
            saved = {k: ledger.versions(tx, c["id"]) for k, c in mine.items()}
            tests = self._tests(tx, project_id)
        out = []
        for x in every(r):
            if x.entry.get("air_launched") or not x.slots:
                continue
            filled = [s for s in x.open if s.id in (mine[x.id]["draft"]["values"] if x.id in mine else {})]
            last = next((t for t in tests if t["lock"].get("entry") == x.id), None)
            out.append({**r.brief(x.entry), "open": len(x.open), "filled": len(filled), "estimates": len([s for s in x.slots if s.state == "estimate"]), "versions": len(saved.get(x.id, [])), "latest": {"id": v[-1]["id"], "number": v[-1]["number"]} if (v := saved.get(x.id)) else None, "last": last["metrics"].get("verdict") if last else None})
        return {"rockets": sorted(out, key=lambda x: (not x["filled"] and not x["versions"], not x["open"], x["open"], x["name"]))}

    @staticmethod
    def _tests(tx: Tx, project_id: str) -> list[dict[str, Any]]:
        return tx.rows("experiment", order="created_at", desc=True, project_id=project_id, kind="completion")

    # -- one of them -----------------------------------------------------------------------------------------------------------------
    def form(self, project_id: str, entry: str, values: dict[str, float] | None = None) -> dict[str, Any]:
        """Everything about one rocket. `values`: figures that are being tried and are not kept."""
        rocket = self._open(entry)
        with self.db.begin() as tx:
            d = ledger.draft(tx, project_id, entry)
            row = ledger.row(tx, project_id, entry)
            versions = ledger.versions(tx, row["id"]) if row else []
            tests = [t for t in self._tests(tx, project_id) if t["lock"].get("entry") == entry]
        used = ledger.clean(rocket, values) if values is not None else d["values"]
        lat, without = G.latitude(rocket, pads()), G.consistent(rocket, G.latitude(rocket, pads()))
        offset, exact = self._offset(tests)
        a = G.explore(rocket, used, lat, offset=offset, without=without, exact=exact)
        ranges = {r.slot.id: r for r in a.ranges}
        before = G.priors(rocket)
        x = G.one(rocket, used, lat)
        found: list[F.Fact] = []
        if x is not None:
            loads = {k: float(most(x, k, offset)[0]) for k in F.orbits(rocket, lat) or ["leo"]}
            found = F.judge(rocket, x, loads, used, exact=exact)
            for f in found:
                if exact and f.id in F.NAMES:
                    f.name = f"{F.NAMES[f.id][1]}, first estimate"
        left = len([s for s in rocket.open if s.id not in used])
        word, text = F.verdict(found, left)
        cures = self._cures(rocket, used, lat, offset, without, exact) if word == "contradicts" or (left and a.tried and a.blocked) else []
        r = register()
        stages = []
        for i, s in enumerate(rocket.stages):
            known = [{"key": k, "name": NAMES.get(k, FIGURES.get(k, (k, ""))[0]), "text": told(float(f["value"]), k), "basis": f["basis"], "note": f.get("note", ""), "source": r.sources.get(f.get("source", ""), {}).get("title", "")}
                     for k, f in s.figures.items() if f.get("value") is not None and rocket.slot(f"{i}.{k}") is None]
            stages.append({"name": s.name, "role": s.role, "count": s.count, "engines": s.engines, "engine": r.entries[s.engine]["name"] if s.engine in r.entries else "", "engine_id": s.engine, "propellants": s.propellants, "known": known,
                           "share": (s.value("propellant_kg") or used.get(f"{i}.propellant_kg") or (ranges[f"{i}.propellant_kg"].middle if f"{i}.propellant_kg" in ranges else None) or 0.0)})
        slots = [self._slot(s, used, d["from"], ranges.get(s.id), before[s.id], rocket) for s in rocket.slots]
        pad = self._pad(rocket)
        return {"entry": r.brief(rocket.entry), "figures": r.full(entry)["figures"], "height_m": rocket.whole("height_m"), "diameter_m": rocket.whole("diameter_m") or used.get("rocket.diameter_m"), "stages": stages, "slots": slots, "left": left,
                "facts": [f.as_dict() for f in found], "verdict": word, "summary": text, "blocked": a.blocked if a.tried else "", "ignored": list(without), "variants": {"left": a.left, "tried": a.tried}, "suggestion": a.version, "cures": cures,
                "versions": [{"id": v["id"], "number": v["number"], "message": v["message"], "created_at": v["created_at"], "values": v["choices"]["values"], "from": v["choices"]["from"], "same": v["choices"]["values"] == used} for v in versions],
                "tests": [{"id": t["id"], "version_id": t["lock"].get("version_id"), "version": t["lock"].get("version"), "created_at": t["created_at"], "summary": t["assessment"]["summary"], "outcome": t["outcome"], **{k: t["metrics"].get(k) for k in ("verdict", "facts", "loads")}} for t in tests],
                "pad": pad, "trust": trial.told(), "limits": LIMITS, "assumptions": ASSUMPTIONS}

    @staticmethod
    def _cures(rocket: Rocket, used: dict[str, float], lat: float, offset: float, without: tuple[str, ...], exact: bool) -> list[dict[str, Any]]:
        """Which single part could be changed so that nothing contradicts the rocket any more, and to what: the next step on the way."""
        out = []
        for s in rocket.slots:
            if s.id not in used:
                continue
            others = {k: v for k, v in used.items() if k != s.id}
            a = G.explore(rocket, others, lat, offset=offset, without=without, exact=exact, free=(s.id, *(x.id for x in rocket.open if x.id not in used)), many=1024)
            r = next(x for x in a.ranges if x.slot.id == s.id)
            if r.low is not None and r.high is not None and not r.low * 0.999 <= used[s.id] <= r.high * 1.001:
                out.append({"slot": s.id, "name": s.name, "stage": rocket.stages[s.stage].name if s.stage >= 0 else "", "now": told(used[s.id], s.key), "low": told(G.neat(r.low), s.key), "high": told(G.neat(r.high), s.key), "middle": G.neat(r.middle or r.low),
                            "way": "less" if used[s.id] > r.high else "more"})
        return out

    @staticmethod
    def _offset(tests: list[dict[str, Any]]) -> tuple[float, bool]:
        """What the last full test of this rocket showed beyond the quick estimate. It holds for its neighbours too."""
        last = next((t for t in tests if (t["metrics"].get("loads") or {}).get("leo")), None)
        return (float(last["metrics"].get("offset") or 0.0), True) if last else (0.0, False)

    @staticmethod
    def _slot(s: Slot, used: dict[str, float], origins: dict[str, str], r: G.Range | None, before: G.Prior, rocket: Rocket) -> dict[str, Any]:
        given = rocket.stages[s.stage].figures.get(s.key) if s.stage >= 0 else None
        v = used.get(s.id)
        return {"id": s.id, "stage": s.stage, "key": s.key, "name": s.name, "unit": s.unit, "state": s.state, "value": v, "text": told(v, s.key) if v is not None else "", "from": origins.get(s.id, "") if v is not None else "",
                "estimate": told(float(given["value"]), s.key) if given and given.get("value") is not None else "", "note": (given or {}).get("note", ""),
                "ever": [before.low, before.high], "ever_text": [told(G.neat(before.low), s.key), told(G.neat(before.high), s.key)], "why": before.why,
                "left": [r.low, r.high] if r and r.low is not None else None, "left_text": [told(G.neat(r.low), s.key), told(G.neat(float(r.high or 0)), s.key)] if r and r.low is not None else None,
                "sure": [r.from_, r.to] if r and r.from_ is not None else None, "told": round(r.told, 2) if r else None}

    def options(self, project_id: str, entry: str, slot_id: str, values: dict[str, float]) -> dict[str, Any]:
        """What could fill one place, with everything else as it is."""
        rocket = self._open(entry)
        slot = rocket.slot(slot_id)
        if slot is None:
            raise CortexaError("This rocket has no such open part.")
        used = ledger.clean(rocket, values)
        lat = G.latitude(rocket, pads())
        with self.db.begin() as tx:
            offset, exact = self._offset([t for t in self._tests(tx, project_id) if t["lock"].get("entry") == entry])
        rng, offered = options.offer(rocket, slot, used, lat, own=self.trials.shelf(), without=G.consistent(rocket, lat), offset=offset, exact=exact)
        return {"slot": self._slot(slot, used, {}, rng, G.priors(rocket)[slot.id], rocket), "options": [o.as_dict() for o in offered], "trust": next((r for r in trial.told()["rows"] if r["key"] == slot.key), None)}

    @staticmethod
    def _open(entry: str) -> Rocket:
        rocket = read(entry)
        if rocket.entry["kind"] != "rocket" or not rocket.stages:
            raise CortexaError("The register names no stages for this rocket.")
        if rocket.entry.get("air_launched"):
            raise CortexaError(f"{rocket.entry['name']} starts from an aircraft high in the air. Cortexa calculates starts from the ground only.")
        if not rocket.slots:
            raise CortexaError("Nothing is open in this rocket: every figure that a flight needs is published.")
        return rocket

    @staticmethod
    def _pad(rocket: Rocket) -> dict[str, Any]:
        own = [p for p in pads() if rocket.id in p["rockets"]]
        return min(own, key=lambda p: abs(p["lat"])) if own else {"name": "a place at 28.6° north", "at": "no pad is published", "lat": G.PLACE, "lon": -80.6}

    # -- keeping and testing ------------------------------------------------------------------------------------------------------------
    def keep(self, project_id: str, entry: str, values: dict[str, float], origins: dict[str, str]) -> None:
        rocket = self._open(entry)
        with self.db.begin() as tx:
            ledger.keep(tx, project_id, entry, ledger.clean(rocket, values), origins)

    def commit(self, project_id: str, entry: str, message: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            return ledger.commit(tx, project_id, entry, message)

    def test(self, version_id: str) -> str:
        with self.db.begin() as tx:
            v, row, rocket = ledger.version(tx, version_id)
        lock = {"entry": rocket.id, "version_id": v["id"], "version": v["number"], "digest": v["digest"], "vehicle": {"name": rocket.entry["name"], "register": rocket.id}}
        return self.jobs.submit("completion", f"{rocket.entry['name']}, completed, version {v['number']}: test against the published facts", {"entry": rocket.id, "values": v["choices"]["values"], "pad": self._pad(rocket), "record": {"lock": lock, "setup": {"values": v["choices"]["values"], "from": v["choices"]["from"]}}}, project_id=row["project_id"])

    def _tested(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        spec = json.loads((folder / "job.json").read_text())
        rec, r = spec["inputs"]["record"], (result or {}).get("completion") if state == "succeeded" else None
        with self.db.begin() as tx:
            job = tx.need("job", id)
            row = records.create(
                tx, project_id=job["project_id"], kind="completion", title=spec["title"], lock=rec["lock"], setup=rec["setup"], execution={"method": METHOD, "job": id, "state": state},
                metrics={"headline": {"payload_kg": round(r["loads"]["leo"])} if "leo" in r["loads"] else {}, **r} if r else {"headline": {}},
                outcome=OUTCOME[r["verdict"]] if r else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"), summary=r["summary"] if r else (result or {}).get("message", ""),
                fidelity="L1", evidence="E1" if r else "E0", assumptions=ASSUMPTIONS, limits=LIMITS, warnings=[f["means"] for f in r["facts"] if f["state"] == "doubtful"] + r["notes"] if r else [],
                event=("completion.tested", {"version": rec["lock"]["version"], "entry": rec["lock"]["entry"]}) if r else None)
            tx.update("job", id, experiment_id=row["id"])
