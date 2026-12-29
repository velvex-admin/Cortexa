"""One flight from its plan to its end, or the comparison with real flights, in a process of its own (D-07, D-83)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.environment import reference as worlds
from cortexa.expedition import reference as mars
from cortexa.flight import plan, reference
from cortexa.safety import judge, near, windows
from cortexa.workers.harness import Job, Refused, main
from cortexa.workers.worlds import opened


def flown(astro: Astronomy, start: float, p: dict[str, Any], job: Job) -> dict[str, Any]:
    f = plan.fly(astro, start, p, job.progress)
    outcome, summary = plan.summary(f, p)
    if f.get("fall"):
        way = f["fall"].pop("way")
        f["fall"]["near"] = near.beside(way, p["safety"].get("near") or [])
        f["fall"]["litter"] = windows.share(way, p["safety"].get("litter"))
        f["safety"] = judge.look(f, p)
        if f["kind"] in plan.GONE:
            f["debris"] = judge.debris(f, p)
    return {"flight": f, "outcome": outcome, "summary": summary}


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    try:
        if i["kind"] == "reference":
            with opened(job) as (astro, env):
                places = worlds.cases(env, lambda f, text: job.progress(0.15 * f, text))
                flights = reference.cases(astro, lambda f, text: job.progress(0.15 + 0.75 * f, text))
                job.progress(0.9, "Landings on Mars and ways to it")
                landings = mars.cases(astro)
            return {"cases": [c.as_dict() for c in flights], "places": [c.as_dict() for c in places], "mars": [c.as_dict() for c in landings]}
        astro = Astronomy(Path(i["datasets"]))
        try:
            out = flown(astro, i["start_et"], i["plan"], job)
            if (hidden := i["plan"].get("secret")) and (out["flight"].get("safety") or {}).get("refused"):
                # it stays on the ground, so nobody may learn from it what is wrong in the rocket or the craft that stands there: it is flown as drawn
                p = {k: v for k, v in i["plan"].items() if k != "ill" or "ill" not in hidden}
                if "made" in hidden:
                    p["rocket"] = {k: v for k, v in p["rocket"].items() if k != "made"}
                out = flown(astro, i["start_et"], p, job)
            return out
        finally:
            astro.close()
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


if __name__ == "__main__":
    main(work)
