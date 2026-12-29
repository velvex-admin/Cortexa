"""The second mind at work, in a process of its own (D-07, D-127)."""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.mind import invent, inventions, thinking
from cortexa.search.run import Held
from cortexa.workers.harness import Job, Refused, main
from cortexa.workers.worlds import opened


def work(job: Job) -> dict[str, Any]:
    if "ask" in job.inputs:
        try:
            with opened(job) as (_, env):
                return {"read": inventions.read(Held(env), job.inputs["ask"], job.progress)}
        except CortexaError as e:
            raise Refused("invalid_input", e.message) from e
    m = job.inputs["plan"]
    job.progress(0.01, "It reads the machine")
    if job.inputs.get("how") == "invent":
        knows = job.inputs.get("knows", {})

        def order(kind: str, _want: str, _sign: int) -> float:  # with little experience the opinion stays near the middle
            good, bad = knows.get(kind, (0, 0))
            return (good + 1) / (good + bad + 2)
        return {"read": thinking.read(m, job.inputs.get("tests", 0)) if m["processes"] else {"ready": False, "text": "An empty sheet.", "goals": [], "test": None, "count": 0}, "thought": invent.invent(m, job.progress, order=order)}
    return {"read": thinking.read(m, job.inputs.get("tests", 0)), "thought": thinking.propose(m, job.progress, seconds=thinking.LONGEST)}


if __name__ == "__main__":
    main(work)
