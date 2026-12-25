"""The search over designs, in a process of its own (D-07, D-91)."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError, NoData
from cortexa.search.run import Held, Search
from cortexa.workers.harness import Job, Refused, main
from cortexa.workers.worlds import opened


def work(job: Job) -> dict[str, Any]:
    try:
        with opened(job) as (_, env):
            return {"search": Search(Held(env), job.inputs["ask"], job.progress).run()}
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


if __name__ == "__main__":
    main(work)
