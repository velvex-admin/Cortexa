"""One flight from its plan to its end, or the comparison with real flights, in a process of its own (D-07, D-83)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.environment import reference as worlds
from cortexa.flight import plan, reference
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
            return {"flight": f, "outcome": outcome, "summary": summary}
        finally:
            astro.close()
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


if __name__ == "__main__":
    main(work)
