"""What an exported file says about a result: read from the records, in plain values (D-90). Neither the owner nor the computer is named."""

from __future__ import annotations

import gzip
import json
from collections.abc import Callable
from typing import Any

from cortexa import __version__
from cortexa.core.errors import CortexaError
from cortexa.core.ids import now_iso
from cortexa.evidence import book, credibility, ranges
from cortexa.evidence.repeat import FORMAT
from cortexa.experiments import records
from cortexa.flight import plan as flights
from cortexa.operating import verdicts
from cortexa.operating.plan import PLAN
from cortexa.proving import ladder, ledger, sealed
from cortexa.proving.form import Kind
from cortexa.proving.judges import KINDS, judge
from cortexa.registry.db import Tx

Read = Callable[[str], bytes]
BASES = {"published": "published", "measured": "measured", "entered": "entered by the author", "estimate": "estimate", "": "chosen"}


def _values(kind: Kind, values: dict[str, Any], origins: dict[str, Any], before: str = "") -> list[dict[str, Any]]:
    out = []
    for f in kind.shown(values):
        v = values.get(f.id)
        o = origins.get(f.id) or {}
        name = next((x.name for x in f.options if x.id == v), v)
        basis = o.get("basis") or f.basis
        source = o.get("source") or (f.source if f.source not in ("Your choice", "None") else "")
        out.append({"id": f.id, "name": before + f.name, "unit": "" if f.unit == "text" else f.unit, "value": name, "basis": BASES.get(basis, basis), "source": source})
    return out


def _record(e: dict[str, Any], what: str, kept: Any = None) -> dict[str, Any]:
    a = e["assessment"]
    return {"id": e["id"], "kind": e["kind"], "what": what, "step": e["lock"].get("step"), "title": e["title"], "created_at": e["created_at"], "program": e["execution"].get("program", "?"),
            "verdict": e["verdict"], "outcome": e["outcome"], "summary": a["summary"], "assumptions": a["assumptions"], "limits": a["limits"], "metrics": e["metrics"], "sealed": kept}


def _all(lists: list[list[str]]) -> list[str]:
    return list(dict.fromkeys(x for one in lists for x in one))


def _whole(what: str, world: str, title: str, about: dict[str, Any], values: list[dict[str, Any]], rows: list[dict[str, Any]], cases: list[dict[str, Any]], trust: list[dict[str, Any]], kernels: str) -> dict[str, Any]:
    near = [c for c in cases if c["area"] in (what, "places") and not (c["area"] == "places" and c["id"].split("-")[0] in (("moon",) if world == "mars" else ("mars", "viking", "dust") if world == "moon" else ("moon", "mars", "viking", "dust")))]
    return {"format": FORMAT, "program": __version__, "made": now_iso(), "what": what, "world": world, "title": title, "about": about, "values": values, "records": rows, "comparisons": near, "trust": trust,
            "standard": credibility.SOURCE, "limits": _all([r["limits"] for r in rows if r["kind"] != "review"]), "assumptions": _all([r["assumptions"] for r in rows if r["kind"] != "review"]),
            "data": {"Positions of the worlds": kernels} if kernels else {}}


def trust_of(j: Any, v: dict[str, Any], found: list[dict[str, Any]], cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The eleven factors for one version of an invention."""
    values = j.KIND.clean(v["choices"]["values"])
    r = next((e for e in found if e["kind"] == "ranges" and e["verdict"] != "no_answer"), None)
    bases = [s.basis for s in ranges.inputs(j, values, v["choices"]["origins"]) if not s.id.startswith("outside.")]
    return credibility.of(j.KIND.id, values.get("body", ""), agree=book.agreeing(cases, j.KIND.id), values=bases, ranges=r["metrics"] if r else None)


def invention(tx: Tx, read: Read, id: str, cases: list[dict[str, Any]], kernels: str) -> dict[str, Any]:
    v, row, found = ledger.version(tx, id)
    j = judge(row["kind"])
    if not found:
        raise CortexaError("Nothing has been tested yet in this version. There is nothing to hand on.")
    latest: dict[str, dict[str, Any]] = {}
    for e in found:  # newest first: of each step the last word counts
        latest.setdefault(e["lock"]["step"], e)
    order = [*ladder.PATH, "ranges"]
    rows = []
    for e in sorted(latest.values(), key=lambda e: order.index(e["lock"]["step"])):
        full = records.get(tx, e["id"])
        kept = sealed.read(read(full["files"][sealed.FILE])) if sealed.FILE in full["files"] else None
        rows.append(_record(full, row["kind"], kept))
    s = ladder.standing(j.KIND, v, found)
    values = v["choices"]["values"]
    about = {"line": f"{j.KIND.name}, version {v['number']}, for {values.get('place') or 'a place'} on {'the Moon' if values.get('body') == 'moon' else 'Mars'}. Saved on {v['created_at'][:10]}.", "purpose": v["purpose"], "number": v["number"], "digest": v["digest"],
             "standing": f"Readiness reached in Cortexa: {s['level']} of 9. This says which calculations the design has survived, not that a real object works."}
    return _whole(row["kind"], values["body"], v["name"], about, _values(j.KIND, values, v["choices"]["origins"]), rows, cases, trust_of(j, v, found, cases), kernels)


def operation(tx: Tx, read: Read, id: str, cases: list[dict[str, Any]], kernels: str) -> dict[str, Any]:
    e = records.get(tx, id)
    name = next((n for n in e["files"] if n.endswith(".json.gz")), None)
    if e["kind"] != "operation" or name is None:
        raise CortexaError("That is no finished run of an operation.")
    body, p = json.loads(gzip.decompress(read(e["files"][name]))), e["setup"]["plan"]
    r = _record(e, "operation") | {"metrics": {"checks": body["checks"], "outcome": e["outcome"]}, "plan": p, "assumptions": verdicts.ASSUMPTIONS, "limits": verdicts.LIMITS}
    values = _values(PLAN, p["values"], {})
    for part in p["parts"]:
        values += _values(judge(part["kind"]).KIND, part["values"], {}, f"{part['name']}{f' ({part['count']:g} of them)' if part['count'] > 1 else ''}: ") if part["kind"] in KINDS else []
    for f in p["faults"]:
        values.append({"id": "", "name": "Fault that was set", "unit": "", "value": ", ".join(f"{k} {v}" for k, v in f.items() if k != "id"), "basis": "chosen", "source": ""})
    v = p["values"]
    trust = credibility.of("operation", v["body"], agree=book.agreeing(cases, "operation"))
    about = {"line": f"Operation of {p['days']} days at {v.get('place') or 'a place'} on {'the Moon' if v['body'] == 'moon' else 'Mars'}.", "purpose": ""}
    return _whole("operation", v["body"], e["title"], about, values, [r], cases, trust, kernels)


def flight(tx: Tx, read: Read, id: str, cases: list[dict[str, Any]], kernels: str) -> dict[str, Any]:
    e = records.get(tx, id)
    if e["kind"] != "flight" or "plan.json" not in e["files"]:
        raise CortexaError("That is no finished flight.")
    plan = json.loads(read(e["files"]["plan.json"]))
    r = _record(e, "flight", {"start_et": e["setup"]["et"], "plan": plan}) | {"assumptions": flights.ASSUMED, "limits": flights.LIMITS}
    values = [{"id": "", "name": f"Step {i}", "unit": "", "value": ", ".join(f"{k} {v}" for k, v in s.items() if v not in (None, "")), "basis": "chosen", "source": ""} for i, s in enumerate(plan["steps"], 1)]
    facts = ((plan.get("rocket") or {}).get("entry") or {}).get("figures") or {}
    values += [{"id": k, "name": f"Rocket: {k.replace('_', ' ')}", "unit": f.get("unit", ""), "value": f.get("value"), "basis": f.get("basis", ""), "source": f.get("source", "")} for k, f in facts.items() if isinstance(f, dict)]
    about = {"line": f"Flight of {e['lock']['vehicle']['name']}.", "purpose": e.get("purpose") or ""}
    return _whole("flight", "", e["title"], about, values, [r], cases, credibility.of("flight", "", agree=book.agreeing(cases, "flight")), kernels)


MAKERS = {"invention": invention, "operation": operation, "flight": flight}
