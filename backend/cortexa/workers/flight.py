"""Launches and journeys, each in its own process."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.simulation.flight import run
from cortexa.workers.harness import Job, Refused, main


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    try:
        if i["kind"] == "launch":
            return {"flight": run.fly(i, job.progress)}
        astro = Astronomy(Path(i["datasets"]))
        try:
            return {"journey": run.journey(i, astro, job.progress)}
        finally:
            astro.close()
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


if __name__ == "__main__":
    main(work)
