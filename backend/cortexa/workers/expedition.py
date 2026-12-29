"""An expedition to Mars, calculated in a process of its own (D-07, D-128)."""

from __future__ import annotations

from typing import Any

from cortexa.expedition import run, travel
from cortexa.workers.harness import Job, main
from cortexa.workers.worlds import opened


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    v = i["values"]
    with opened(job) as (astro, _):
        sky = travel.Skies(astro, i["start"])
        if i["what"] == "plan":
            r = run.calculate(v, sky, i["ground"], i["season"], job.progress)
            job.progress(0.95, "What each day of departure costs")
            r["costs"] = travel.costs(sky, v["stay"], v["orbit"], v["ends"], v["begins"])
            return {"expedition": r}
        n = run.Nature(**i["nature"])
        return {"sent": run.send(v, i["planned"], sky, i["ground"], i["season"], n, job.progress)}


if __name__ == "__main__":
    main(work)
