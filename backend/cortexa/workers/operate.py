"""One operation from its first day to its last, or the search for the cause of a fault, in a process of its own (D-07, D-89)."""

from __future__ import annotations

import gzip
import json
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError, NoData
from cortexa.data.cover import Cover
from cortexa.data.heights import Heights
from cortexa.data.remote import Remote
from cortexa.data.tilecache import TileCache
from cortexa.environment.climate import Climate
from cortexa.environment.provider import Environment
from cortexa.industry.register import register
from cortexa.operating import diagnosis, links, verdicts, weather
from cortexa.operating.base import Model
from cortexa.workers.harness import Job, Refused, main


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    data, plan = Path(i["datasets"]), i["plan"]
    v = plan["values"]
    try:
        astro = Astronomy(data)
        remote = Remote()
        remote.enabled = False  # what is on this computer is enough, and the same plan gives the same answer without a connection
        with tempfile.TemporaryDirectory(dir=job.folder) as kept:
            try:
                env = Environment(astro, Heights(data, TileCache(Path(kept) / "tiles.sqlite", 10**8), remote), Cover(data), Climate(data, remote), Path(i["horizons"]))
                job.progress(0.05, "Light, air and ground through the seasons")
                w = weather.of(env, v["body"], v["lat"], v["lon"], plan["days"], hour=v["hour"], storm=v.get("air") == "storm")
                model = Model(plan, w)
                hidden = [diagnosis.drill(plan, plan["drill"], model)] if plan.get("drill") else []
                if i["what"] == "find":
                    seen = {k: np.array(y) for k, y in i["readings"].items()}
                    found = diagnosis.find(model, seen, lambda f, t: job.progress(0.15 + 0.8 * f, t))
                    return {"found": found | {"hidden": hidden[0] if hidden else None}}
                job.progress(0.35, "The stations on the Earth")
                horizon = env.horizons.at(v["body"], v["lat"], v["lon"]) if env.horizons.known(v["body"]) else links.LEVEL
                stations = {s: register().get(s) for s in links.NETWORKS[v["network"]][1]}
                contact = links.of(astro, v["body"], v["lat"], v["lon"], w.et, plan["days"] * w.day, stations, horizon=horizon)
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
            finally:
                astro.close()
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e
    (job.outputs / "operation.json.gz").write_bytes(gzip.compress(json.dumps(out, separators=(",", ":"), allow_nan=False).encode(), mtime=0))
    return {"outcome": out["outcome"], "summary": out["summary"]}


if __name__ == "__main__":
    main(work)
