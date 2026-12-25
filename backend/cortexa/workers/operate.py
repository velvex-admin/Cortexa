"""One operation from its first day to its last, or the search for the cause of a fault, in a process of its own (D-07, D-89)."""

from __future__ import annotations

import gzip
import json
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError, NoData
from cortexa.operating import diagnosis, verdicts, weather
from cortexa.operating.base import Model
from cortexa.workers.harness import Job, Refused, main
from cortexa.workers.worlds import conditions, opened


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    plan = i["plan"]
    v = plan["values"]
    try:
        with opened(job) as (astro, env):
            job.progress(0.05, "Light, air and ground through the seasons")
            w = weather.of(env, v["body"], v["lat"], v["lon"], plan["days"], hour=v["hour"], storm=v.get("air") == "storm")
            model = Model(plan, w)
            hidden = [diagnosis.drill(plan, plan["drill"], model)] if plan.get("drill") else []
            if i["what"] == "find":
                seen = {k: np.array(y) for k, y in i["readings"].items()}
                found = diagnosis.find(model, seen, lambda f, t: job.progress(0.15 + 0.8 * f, t))
                return {"found": found | {"hidden": hidden[0] if hidden else None}}
            job.progress(0.35, "The stations on the Earth")
            _, contact = conditions(astro, env, plan, w)
            job.progress(0.6, "Day after day")
            run = model.run(plan["faults"] + hidden)
            job.progress(0.75, "What it shows")
            out = verdicts.summary(model, run, contact)
            out["readings"] = {k: [round(float(x), 6) for x in y] for k, y in diagnosis.readings(run).items()}
            if hidden:  # nothing but the measured values may tell of it
                out["log"] = [e for e in out["log"] if e["level"] != "bad"]
                out["singles"] = []
            else:
                job.progress(0.8, "Every single fault")
                out["singles"] = verdicts.singles(model, run)
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e
    (job.outputs / "operation.json.gz").write_bytes(gzip.compress(json.dumps(out, separators=(",", ":"), allow_nan=False).encode(), mtime=0))
    return {"outcome": out["outcome"], "summary": out["summary"]}


if __name__ == "__main__":
    main(work)
