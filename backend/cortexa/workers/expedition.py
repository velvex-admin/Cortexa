"""An expedition to Mars, calculated in a process of its own (D-07, D-128)."""

from __future__ import annotations

from typing import Any

from cortexa.expedition import run, travel, ways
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
            first = max(v["wait"] - 1200.0, 0.0) if v["wait"] > 1600 else 0.0
            r["costs"] = travel.costs(sky, v["stay"], v["orbit"], v["ends"], v["begins"], first, first + 1600.0)
            r["possible"] = ways.possible(v, sky, lambda _, m: job.progress(0.97, m))
            return {"expedition": r}
        n = run.Nature(**i["nature"])
        return {"sent": run.send(v, i["planned"], sky, i["ground"], i["season"], n, job.progress)}


if __name__ == "__main__":
    main(work)
