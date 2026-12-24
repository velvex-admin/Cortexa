"""One flight from its plan to its end, or the comparison with real flights, in a process of its own (D-07, D-83)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.flight import plan, reference
from cortexa.workers.harness import Job, Refused, main


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    try:
        astro = Astronomy(Path(i["datasets"]))
        try:
            if i["kind"] == "reference":
                return {"cases": [c.as_dict() for c in reference.cases(astro, job.progress)]}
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
