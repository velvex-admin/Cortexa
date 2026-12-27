"""One flight from its plan to its end, or the comparison with real flights, in a process of its own (D-07, D-83)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.environment import reference as worlds
from cortexa.flight import plan, reference
from cortexa.safety import judge, near, windows
from cortexa.workers.harness import Job, Refused, main
from cortexa.workers.worlds import opened


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    try:
        if i["kind"] == "reference":
            with opened(job) as (astro, env):
                places = worlds.cases(env, lambda f, text: job.progress(0.15 * f, text))
                flights = reference.cases(astro, lambda f, text: job.progress(0.15 + 0.85 * f, text))
            return {"cases": [c.as_dict() for c in flights], "places": [c.as_dict() for c in places]}
        astro = Astronomy(Path(i["datasets"]))
        try:
            f = plan.fly(astro, i["start_et"], i["plan"], job.progress)
            outcome, summary = plan.summary(f, i["plan"])
            if f.get("fall"):
                way = f["fall"].pop("way")
                f["fall"]["near"] = near.beside(way, i["plan"]["safety"].get("near") or [])
                f["fall"]["litter"] = windows.share(way, i["plan"]["safety"].get("litter"))
                f["safety"] = judge.look(f, i["plan"])
                if f["kind"] in plan.GONE:
                    f["debris"] = judge.debris(f, i["plan"])
            return {"flight": f, "outcome": outcome, "summary": summary}
        finally:
            astro.close()
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


if __name__ == "__main__":
    main(work)
