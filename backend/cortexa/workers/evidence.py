"""Ranges of an invention, the file for others, and a file from others calculated again, in a process of its own (D-07, D-90)."""

from __future__ import annotations

import json
from typing import Any

from cortexa import __version__
from cortexa.core.errors import CortexaError, NoData
from cortexa.evidence import dossier, ranges, repeat
from cortexa.operating import diagnosis
from cortexa.operating.base import Model
from cortexa.proving import sealed, trials
from cortexa.proving.judges import judge
from cortexa.workers.harness import Job, Refused, main
from cortexa.workers.worlds import conditions, opened


def export(job: Job) -> dict[str, Any]:
    c = json.loads((job.folder / repeat.CONTENT).read_text())
    with opened(job) as (astro, env):
        for r in c["records"]:
            if r["kind"] == "operation":  # its light, air and contact follow from the plan and are written out here
                job.progress(0.02, "Light, air and contact of the operation")
                w, l = conditions(astro, env, r["plan"])
                r["hidden"] = [diagnosis.drill(r["plan"], r["plan"]["drill"], Model(r["plan"], w))] if r["plan"].get("drill") else []
                r["sealed"] = repeat.seal_operation(w, l)
        for r, again in zip(c["records"], repeat.everything(c, lambda f, t: job.progress(0.05 + 0.9 * f, t), astro), strict=True):
            r["again"] = again["again"]
    (job.outputs / f"{job.inputs['name']}.zip").write_bytes(dossier.pack(c))
    tried = [r["again"] for r in c["records"] if r["again"]]
    return {"compared": sum(a["compared"] for a in tried), "differing": sum(len(a["differing"]) for a in tried), "records": len(tried)}


def check(job: Job) -> dict[str, Any]:
    c = repeat.unpack((job.folder / "given.zip").read_bytes())
    with opened(job) as (astro, _):
        found = repeat.everything(c, job.progress, astro)
    tried = [f for f in found if f["again"]]
    return {"title": str(c.get("title", "")), "made_with": str(c.get("program", "")), "here": __version__, "records": found, "compared": sum(f["again"]["compared"] for f in tried),
            "differing": sum(len(f["again"]["differing"]) for f in tried), "same": bool(tried) and all(f["again"]["same"] for f in tried), "limits": [str(x) for x in c.get("limits", [])][:60]}


def work(job: Job) -> dict[str, Any]:
    i = job.inputs
    try:
        if i["what"] == "ranges":
            cases = [sealed.unseal(c) for c in sealed.read((job.folder / sealed.FILE).read_bytes())]
            return {"ranges": ranges.calculate(judge(i["kind"]), cases, [ranges.Input(**s) for s in i["spans"]], trials.Trials.shifted, tell=job.progress)}
        return export(job) if i["what"] == "export" else check(job)
    except NoData as e:
        raise Refused("insufficient_data", e.message) from e
    except CortexaError as e:
        raise Refused("invalid_input", e.message) from e


if __name__ == "__main__":
    main(work)
