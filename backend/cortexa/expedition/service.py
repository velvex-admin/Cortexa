"""The owner's expeditions: plans that can be changed, and journeys that cannot (D-128)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from cortexa.astro.frozen import EARTH_DAY
from cortexa.core.errors import CortexaError
from cortexa.core.fixed import scatter, share
from cortexa.core.ids import new_id, now_iso
from cortexa.core.jsonio import digest
from cortexa.environment.provider import Environment
from cortexa.expedition import people, plan
from cortexa.expedition.run import vars_of  # noqa: F401
from cortexa.experiments import records
from cortexa.faults import rule
from cortexa.flight.aboard import STORM
from cortexa.registry import events, projects
from cortexa.registry.db import Database, Tx
from cortexa.simulation.jobs import Kind, Supervisor, python_worker

WIDTH = {"air": 0.20, "push": 0.015, "dry": 0.06, "plant": 0.25, "eats": 0.10, "bones": 0.40}  # half widths of what nobody knows beforehand
NAMES = {"air": "Density of the air on the day of the landing", "push": "Specific impulse of the engines", "dry": "Weight of the empty stages", "plant": "Output of the plant on Mars", "eats": "Stores that a person uses", "bones": "Loss of bone"}
OUTBURSTS = 4 / 71  # great outbursts of the Sun a year: 1956, 1960, 1972 and 1989 in 71 years
DUSTY = (180.0, 330.0)  # seasons in which dust has covered the whole planet, about every third year
METHOD = "Orbits between the real places of the planets, the masses from the end backwards, the landing and the climb step by step"
ASSUMPTIONS = ["Each journey is the orbit round the Sun that joins the two planets in the time asked for; the pull of each planet is counted by itself.", "Empty weights follow the propellant or the size by one share each.",
               f"The dose follows the usual round of the Sun ({people.SUN_FROM}). The next rounds are a forecast: nobody can promise them.",
               "The landers and the plant are sent ahead. They are counted by what they must bring, not flown one by one.", f"What nobody knows beforehand lies within these widths, by a fixed rule: air ± 20 %, engines ± 1.5 %, empty weights ± 6 %, plant ± 25 %, stores ± 10 %. All are assumptions."]
LIMITS = ["Accidents, faults of machines and mistakes are not calculated here; for the months on the ground run a base under Operate.", "Steering, winds at the landing, stones, and what the engines dig out of the ground are not calculated.",
          "How people bear years in such ships, and what a third of the Earth's weight does to them, nobody knows.", "Braking in the air of Mars into an orbit, burns halfway between the planets, and filling the ship in orbit are not calculated.", "The return of the capsule through the air of the Earth is judged by its speed alone.",
          "No agency has approved such a plan. It is not certified by anyone."]


class Expeditions:
    def __init__(self, db: Database, jobs: Supervisor, environment: Environment, datasets: Path, horizons: Path) -> None:
        self.db, self.jobs, self.env, self.datasets, self.horizons = db, jobs, environment, datasets, horizons
        jobs.register("expedition", Kind(python_worker("expedition"), timeout=600, needs_mb=500, finish=self._planned))
        jobs.register("expedition-sent", Kind(python_worker("expedition"), timeout=600, needs_mb=500, finish=self._sent))

    def cases(self) -> list[dict[str, Any]]:
        """Compared once after each update, in the background with the flights: the steered landings take a while. Until then there are none."""
        with self.db.begin() as tx:
            return list(projects.get_setting(tx, "verification", {}).get("mars_cases") or [])

    def about(self) -> dict[str, Any]:
        return {"plan": plan.KIND.as_dict(), "begin": [{"id": k, "name": o["name"], "about": o["about"]} for k, o in plan.OUTLINES.items()], "trust": self.cases(), "assumptions": ASSUMPTIONS, "limits": LIMITS,
                "unknown": [{"name": NAMES[k], "half": w} for k, w in WIDTH.items()]}

    # -- plans ----------------------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def _of(tx: Tx, project: str, id: str, kind: str) -> list[dict[str, Any]]:
        return [e for e in tx.rows("experiment", order="created_at", desc=True, project_id=project, kind=kind) if e["lock"].get("expedition_id") == id]

    def listing(self, project: str) -> list[dict[str, Any]]:
        with self.db.begin() as tx:
            out = []
            for r in tx.rows("expedition", order="updated_at", desc=True, project_id=project):
                p, s = self._of(tx, project, r["id"], "expedition"), self._of(tx, project, r["id"], "expedition-sent")
                out.append({"id": r["id"], "name": r["name"], "state": r["state"], "crew": r["draft"]["crew"], "stay": r["draft"]["stay"], "place": r["draft"].get("place"), "verdict": p[0]["verdict"] if p else None, "sent": len(s)})
            return out

    def create(self, project: str, name: str, begin: str) -> str:
        if begin not in plan.OUTLINES:
            raise CortexaError("There is no such plan to begin from.")
        with self.db.begin() as tx:
            tx.need("project", project)
            now, name = now_iso(), " ".join(name.split())[:80] or plan.OUTLINES[begin]["name"]
            row = tx.insert("expedition", id=new_id(), project_id=project, name=name, aim="", draft=plan.begin(begin), state="active", created_at=now, updated_at=now)
            events.record(tx, "expedition.begun", project_id=project, subject_type="expedition", subject_id=row["id"], name=name)
        return row["id"]

    def full(self, id: str) -> dict[str, Any]:
        with self.db.begin() as tx:
            r = tx.need("expedition", id)
            plans, sent = self._of(tx, r["project_id"], id, "expedition"), self._of(tx, r["project_id"], id, "expedition-sent")
        done = next((p for p in plans if p["metrics"].get("result")), None)
        now = digest(r["draft"])
        return {"id": id, "project_id": r["project_id"], "name": r["name"], "state": r["state"], "values": r["draft"], "digest": now, "lacking": [f.name for f in plan.KIND.missing(r["draft"])],
                "result": done["metrics"]["result"] if done else None, "same": bool(done) and done["lock"]["digest"] == now, "result_id": done["id"] if done else None,
                "sent": [{"id": s["id"], "created_at": s["created_at"], "verdict": s["verdict"], "outcome": s["outcome"], "summary": s["assessment"]["summary"], "purpose": s["purpose"], "guess": s["setup"]["guess"], "same": s["lock"]["digest"] == now, **{k: s["metrics"].get(k) for k in ("sent", "right", "true", "sums")}} for s in sent if s["metrics"].get("sent")]}

    def change(self, id: str, *, name: str | None = None, values: dict[str, Any] | None = None, state: str | None = None) -> None:
        new: dict[str, Any] = {"updated_at": now_iso()}
        if name is not None:
            if not name.strip():
                raise CortexaError("The expedition needs a name.")
            new["name"] = " ".join(name.split())[:80]
        if state in ("active", "archived"):
            new["state"] = state
        if values is not None:
            new["draft"] = plan.KIND.clean(values)
        with self.db.begin() as tx:
            tx.need("expedition", id)
            tx.update("expedition", id, **new)

    # -- calculated ---------------------------------------------------------------------------------------------------------------------------
    def _where(self, v: dict[str, Any]) -> dict[str, Any]:
        """The ground, and the season in which they land, on the clock of the expedition."""
        start = self.env.astro.et(EARTH_DAY)
        ground = self.env.ground("mars", v["lat"], v["lon"])
        return {"datasets": str(self.datasets), "horizons": str(self.horizons), "start": start, "ground": float(ground["height"]) if ground else -2500.0, "season": self.env.astro.season("mars", start + (v["wait"] + v["go"]) * 86400.0)}

    def calculate(self, id: str) -> str:
        with self.db.begin() as tx:
            r = tx.need("expedition", id)
        v = r["draft"]
        lacks = [f.name.lower() for f in plan.KIND.missing(v)]
        if lacks:
            raise CortexaError("Still empty: " + ", ".join(lacks) + ".")
        if v["down"] > v["crew"]:
            raise CortexaError("More people cannot land than fly.")
        return self.jobs.submit("expedition", r["name"], {"what": "plan", "values": v, **self._where(v), "record": {"lock": {"expedition_id": id, "digest": digest(v)}}}, project_id=r["project_id"])

    def _planned(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        i = json.loads((folder / "job.json").read_text())
        r = (result or {}).get("expedition") if state == "succeeded" else None
        with self.db.begin() as tx:
            job = tx.need("job", id)
            row = records.create(tx, project_id=job["project_id"], kind="expedition", title=i["title"], lock=i["inputs"]["record"]["lock"], setup={"plan": i["inputs"]["values"]}, execution={"method": METHOD, "job": id, "state": state},
                                 metrics={"headline": {"days": r["days"], "checks": len(r["checks"])}, "result": r} if r else {"headline": {}}, outcome=r["outcome"] if r else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"),
                                 summary=r["summary"] if r else (result or {}).get("message", ""), fidelity="L0", evidence="E1" if r else "E0", assumptions=ASSUMPTIONS, limits=LIMITS)
            tx.update("job", id, experiment_id=row["id"])

    # -- sent ---------------------------------------------------------------------------------------------------------------------------------------
    @staticmethod
    def nature(key: str, id: str, number: int, season: float) -> dict[str, Any]:
        """What is true, by a fixed rule (D-108). Each journey narrows what the next one does not know."""
        calm = (1 + number) ** -0.5
        out: dict[str, Any] = {k: 1 + w * scatter(key, "expedition", id, str(number), k) / 1.645 * (1.0 if k in ("air", "eats", "bones") else calm) for k, w in WIDTH.items()}
        out["storm"] = DUSTY[0] < season < DUSTY[1] and share(key, "dust", id, str(number)) < 1 / 3
        return out

    def send(self, id: str, guess: str, remark: str) -> str:
        f = self.full(id)
        if not f["result"] or not f["same"]:
            raise CortexaError("Calculate the plan as it stands first.")
        if f["result"]["outcome"] != "within_limits":
            raise CortexaError("This plan does not hold. Nobody is sent out on a plan that fails on paper.")
        v = f["values"]
        with self.db.begin() as tx:
            key = rule.key(tx)
            before = [e["metrics"]["sums"] for e in tx.rows("experiment", project_id=f["project_id"], kind="expedition-sent") if e["metrics"].get("sums")]
        where, number = self._where(v), len(f["sent"])
        ill = f["result"]["danger"]
        sums = {k: [sum(b[k][1] - b[k][0] for b in before), 0.0] for k in ("sun", "ill", "death")}
        for k, x in (("sun", OUTBURSTS * (v["go"] + v["back"]) / 365.25), ("ill", ill[1]), ("death", ill[2])):
            sums[k][1] = sums[k][0] + x
        return self.jobs.submit("expedition-sent", f"{f['name']}, journey {number + 1}", {"what": "send", "values": v, "planned": f["result"], "nature": self.nature(key, id, number, where["season"]), **where,
                                                                                         "record": {"lock": {"expedition_id": id, "digest": f["digest"], "number": number + 1}, "guess": guess, "remark": remark, "sums": sums}}, project_id=f["project_id"])

    def _sent(self, id: str, state: str, result: dict[str, Any] | None, folder: Path) -> None:
        i = json.loads((folder / "job.json").read_text())["inputs"]
        title = json.loads((folder / "job.json").read_text())["title"]
        r, rec, v = (result or {}).get("sent") if state == "succeeded" else None, i["record"], i["values"]
        if r:
            self._rare(r, v, rec["sums"])
        with self.db.begin() as tx:
            job = tx.need("job", id)
            good = bool(r) and r["outcome"] == "within_limits"
            row = records.create(tx, project_id=job["project_id"], kind="expedition-sent", title=title, purpose=rec["remark"], lock=rec["lock"], setup={"plan": v, "guess": rec["guess"]}, execution={"method": METHOD, "job": id, "state": state},
                                 metrics={"headline": {"days": round(r["days"])}, "sent": r, "right": (rec["guess"] == "holds") == good, "sums": rec["sums"], "true": [{"id": k, "name": NAMES[k], "share": i["nature"][k]} for k in (("plant",) if r["summary"].startswith("The crew stays") else WIDTH)]} if r else {"headline": {}},
                                 outcome=r["outcome"] if r else (result or {}).get("outcome") or records.JOB_TO_OUTCOME.get(state, "unclassified_failure"), summary=r["summary"] if r else (result or {}).get("message", ""),
                                 fidelity="L0", evidence="E0", assumptions=ASSUMPTIONS, limits=LIMITS, event=("expedition.sent", {"expedition_id": rec["lock"]["expedition_id"]}) if r else None)
            tx.update("job", id, experiment_id=row["id"])

    @staticmethod
    def _rare(r: dict[str, Any], v: dict[str, Any], sums: dict[str, list[float]]) -> None:
        """Rare harm is added up over all expeditions; when a sum passes a whole number, it happens (D-109)."""
        if r["outcome"] not in ("within_limits", "exceeds_limit") or r["summary"].startswith("The crew stays"):
            return
        def hits(k: str) -> bool:
            return int(sums[k][1]) > int(sums[k][0])
        day = v["wait"] + v["go"] + v["stay"] + v["back"] / 2
        if hits("sun"):
            r["log"].append({"day": round(day), "text": f"A great outburst of the Sun, one of four in 71 years. Each of them receives {STORM[0]} mSv more behind the stores, {STORM[1]} without them.", "level": "bad"})
        if hits("ill"):
            r["log"].append({"day": round(v["wait"] + v["go"] + v["stay"] * 0.6), "text": "One of them falls gravely ill. From the space station a crew would now fly home; here only the ship's own medicine helps.", "level": "bad"})
        if hits("death"):
            r["log"].append({"day": round(v["wait"] + v["go"] + v["stay"] * 0.7), "text": "One of the crew dies of an illness.", "level": "bad"})
            r["outcome"], r["summary"] = "crew_lost", "One of the crew dies of an illness on the way. The others come home."
        r["log"].sort(key=lambda x: x["day"])
        r["danger"] = {k: round(s[1] - int(s[0]), 3) for k, s in sums.items()} | {"death_chance": people.chance(sums["death"][1] - sums["death"][0])}
