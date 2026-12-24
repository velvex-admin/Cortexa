"""The path of one version of an invention: tests and reviews in the real order. Nothing is skipped (D-81).

Readiness is always "in Cortexa": it says which calculations a design has survived, never that a real object works.
"""

from __future__ import annotations

from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.industry.register import register
from cortexa.proving.kinds import Kind
from cortexa.proving.trials import BY_ID, STEPS

REVIEWS = {
    "review-mcr": ("Concept review", "Is the invention described well enough, and is it clear what it is for?"),
    "review-srr": ("Requirements review", "Is it stated where, how long and for whom it must work, and do the key numbers allow it?"),
    "review-pdr": ("Preliminary design review", "Has the whole invention worked in a test facility, and is every new technology ready or replaceable?"),
    "review-cdr": ("Critical design review", "Does the design hold at the place itself, in every season and in the worst case?"),
    "review-trr": ("Test readiness review", "Is everything ready for the full test sequence?"),
    "review-sar": ("Acceptance review", "Has the invention passed everything, and with what margins?"),
}
# the order of real programmes: a review stands between the steps that it needs and those that it opens
PATH: tuple[str, ...] = ("described", "complete", "review-mcr", "numbers", "review-srr", "laboratory", "conditions", "facility", "review-pdr", "place", "review-cdr",
                         "review-trr", "sequence", "review-sar", "mission")
THIN = 0.10  # a margin below a tenth is named as an action
THINNEST = {"oxygen": 0.20}  # the calculation gives a ninth less than Apollo used (reference.py)
HERITAGE = 5


def parts(kind: Kind, values: dict[str, Any]) -> list[dict[str, Any]]:
    """The real technologies in the design, with the readiness that each has in reality."""
    out = []
    for f in kind.shown(values):
        option = next((o for o in f.options if o.id == values.get(f.id)), None)
        if option and option.part:
            e = register().get(option.part)
            out.append({"field": f.id, "name": option.name, "entry": option.part, "entry_name": e["name"], "trl": e.get("trl"), "counts": min(e["trl"], HERITAGE) if e.get("trl") else None})
        elif option and option.id == "own" and f.id not in ("work",):
            out.append({"field": f.id, "name": f"{f.name}: own", "entry": None, "entry_name": None, "trl": None, "counts": 1})
    return out


def _holds(records: list[dict[str, Any]], step: str) -> dict[str, Any] | None:
    return next((r for r in records if r["lock"].get("step") == step and r["verdict"] == "holds"), None)


def _latest(records: list[dict[str, Any]], step: str) -> dict[str, Any] | None:
    return next((r for r in records if r["lock"].get("step") == step), None)


def standing(kind: Kind, version: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any]:
    """Where a version stands: every item of the path, the level reached, and the one thing that comes next. `records`: newest first."""
    values = version["choices"]["values"]
    missing = kind.missing(values)
    items, level, open_, following = [], 0, True, None
    for id in PATH:
        step = BY_ID.get(id)
        last = _latest(records, id)
        if id == "described":
            done, why = bool(version["purpose"].strip()), "" if version["purpose"].strip() else "Write what the invention is for."
        elif id == "complete":
            done, why = not missing, "" if not missing else "Still empty: " + ", ".join(f.name.lower() for f in missing) + "."
        elif id == "mission":
            done, why = _holds(records, id) is not None, "" if _holds(records, id) else "Name the invention in a programme of your own, fly its mission and pass the assessment after the flight."
        else:
            done, why = _holds(records, id) is not None, ""
        done = done and open_
        item = {"id": id, "kind": "test" if step else "review", "level": step.level if step else None, "name": step.name if step else REVIEWS[id][0],
                "about": step.about if step else REVIEWS[id][1], "rule": step.real if step else id, "done": done, "why": why,
                "runs": bool(step and step.run) or step is None,
                "last": {"id": last["id"], "verdict": last["verdict"], "summary": last["assessment"]["summary"], "at": last["created_at"], "answer": last["metrics"].get("answer")} if last else None}
        if done and step:
            level = step.level
        if not done and open_:
            open_, following = False, id
        items.append(item)
    ready = [p["trl"] for p in parts(kind, values)]
    return {"level": level, "next": following, "items": items, "parts": parts(kind, values), "weakest": min((t for t in ready if t), default=None)}


def must_be_next(kind: Kind, version: dict[str, Any], records: list[dict[str, Any]], id: str) -> None:
    """Refuses a step whose turn has not come, and says what is missing. A step already done may be repeated."""
    if id not in PATH:
        raise CortexaError("There is no such step.")
    s = standing(kind, version, records)
    if s["next"] is None or PATH.index(id) <= PATH.index(s["next"]):
        return
    before = next(i for i in s["items"] if i["id"] == s["next"])
    raise CortexaError(f"This step cannot be taken yet. First: {before['name'].lower()}." + (f" {before['why']}" if before["why"] else ""), next=s["next"])


def review(kind: Kind, version: dict[str, Any], records: list[dict[str, Any]], id: str) -> dict[str, Any]:
    """The answer of a review: ready, ready with actions, or not ready, each point with its reason."""
    values = version["choices"]["values"]
    points: list[dict[str, Any]] = []

    def point(ok: bool, text: str, rule: str = "", action: bool = False) -> None:
        points.append({"state": "met" if ok else "action" if action else "open", "text": text, "rule": rule})

    def tested(step: str) -> dict[str, Any] | None:
        r = _holds(records, step)
        point(r is not None, f"{BY_ID[step].name}: {'holds. ' + r['assessment']['summary'] if r else 'no test holds yet.'}", BY_ID[step].real)
        return r

    def margins(r: dict[str, Any] | None) -> None:
        if not r:
            return
        thin: dict[str, float] = {}
        for case in r["metrics"]["cases"]:
            for c in case["checks"]:
                if c["margin"] is not None and c["margin"] < THINNEST.get(c["id"], THIN):
                    thin[c["name"]] = min(c["margin"], thin.get(c["name"], 9))
        for name, m in thin.items():
            point(False, f"{name}: only {m * 100:.0f} % to spare. Real programmes keep more in reserve.", "", True)

    if id == "review-mcr":
        n = len(version["purpose"].split())
        point(n >= 5, "The purpose is written down." if n >= 5 else "The purpose is too short to judge. Say in a sentence what the invention is for and what is new about it.")
        point(not kind.missing(values), "Every property has a value.")
        guessed = [f.name.lower() for f in kind.shown(values) if version["choices"]["origins"].get(f.id, {}).get("basis") == "estimate"]
        if guessed:
            point(False, "These values are estimates and need a source: " + ", ".join(guessed) + ".", "", True)
    elif id == "review-srr":
        point(values.get("lat") is not None and values.get("hours") is not None, f"It must work at {values.get('place') or 'a named place'} for {values['hours']:g} hours, for a person of {values['wearer']:g} kg.")
        point(values["hours"] >= 7 or values["body"] == "earth", "The working day is at least the 7 hours that NASA expects on a surface." if values["hours"] >= 7 else
              f"NASA expects about 7 hours of work outside; this invention is asked for {values['hours']:g}.", "suit-water", True)
        margins(tested("numbers"))
    elif id == "review-pdr":
        for s in ("laboratory", "conditions", "facility"):
            tested(s)
        for p in parts(kind, values):
            if p["trl"] is None:
                point(False, f"{p['name']} has no real evidence at all. Name a proven part that can take its place.", "trl-6-by-pdr", True)
            elif p["trl"] < 6:
                point(False, f"{p['name']} stands at readiness {p['trl']} in reality. Below 6 a back-up must be named.", "trl-6-by-pdr", True)
        margins(_holds(records, "conditions"))
    elif id == "review-cdr":
        long = _holds(records, "facility")
        point(long is not None and values["hours"] >= 4, "The invention ran for at least four hours in a test facility." if values["hours"] >= 4 else "The test in the facility was shorter than the four hours that NASA asks for.", "suit-reviews")
        margins(tested("place"))
    elif id == "review-trr":
        for s in ("facility", "place"):
            tested(s)
        for r in ("review-pdr", "review-cdr"):
            point(_holds(records, r) is not None, f"{REVIEWS[r][0]} passed.", r)
    elif id == "review-sar":
        margins(tested("sequence"))
        point(False, "Random vibration, sound and shock of the launch have not been calculated for this kind of invention.", "vibration-random", True)
        point(False, "Decompression sickness must be shown by 47 trials with people. No calculation can replace them.", "suit-dcs", True)
    else:
        raise CortexaError("There is no such review.")
    answer = "not ready" if any(p["state"] == "open" for p in points) else "ready with actions" if any(p["state"] == "action" for p in points) else "ready"
    return {"answer": answer, "points": points}


def as_steps() -> list[dict[str, Any]]:
    rules = {r["id"]: r for r in register().rules}
    return [{"level": s.level, "id": s.id, "name": s.name, "about": s.about, "real": rules[s.real]["text"], "rule": s.real} for s in STEPS]
