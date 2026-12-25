"""The full test of a completed rocket, in a process of its own (D-07, D-92)."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError, NoData
from cortexa.gaps.full import run
from cortexa.workers.harness import Job, Refused, main


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    try:
        return {"completion": run(i["entry"], i["values"], i["pad"], job.progress)}
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


if __name__ == "__main__":
    main(work)
