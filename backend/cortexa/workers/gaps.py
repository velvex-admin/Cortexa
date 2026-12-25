"""The full test of something completed by the owner, in a process of its own (D-07, D-92, D-93)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.workers.harness import Job, Refused, main


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    try:
        return {"completion": test(job, i)}
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


def test(job: Job, i: dict[str, Any]) -> dict[str, Any]:
    kind = i.get("kind", "rocket")
    if kind == "rocket":
        from cortexa.gaps.full import run

        return run(i["entry"], i["values"], i["pad"], job.progress)
    if kind == "suit":
        from cortexa.completing.suit_full import run as wear
        from cortexa.workers.worlds import opened

        with opened(job) as (_, env):
            return wear(env, i["entry"], i["values"], job.progress)
    from cortexa.gaps.craft_full import run as fly

    astro = Astronomy(Path(i["datasets"]))
    try:
        return fly(astro, astro.et(i["moment"]), i["entry"], i["values"], int(i["number"]), job.progress, i.get("station"))
    finally:
        astro.close()


if __name__ == "__main__":
    main(work)
