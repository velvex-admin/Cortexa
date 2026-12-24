"""The proving ground: the owner's inventions, their tests and reviews (D-81, D-84)."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services
from cortexa.core.errors import CortexaError
from cortexa.proving import ladder, ledger, models, reference, suit, trials
from cortexa.proving.kinds import KINDS, Kind, kind

router = APIRouter(prefix="/proving")
Name = Annotated[str, StringConstraints(max_length=200)]
Text = Annotated[str, StringConstraints(max_length=4000)]
Values = dict[str, float | str | None]


def S(r: Request) -> Services:
    return r.app.state.services


@lru_cache(maxsize=1)
def _trust() -> list[dict[str, Any]]:
    return [c.as_dict() for c in reference.cases()]


def _trusted() -> None:
    """A calculation that fails its own published case may not judge an invention (D-84)."""
    wrong = [c["name"] for c in _trust() if not c["agrees"]]
    if wrong:
        raise CortexaError("The calculations do not reproduce their published cases on this computer, so they may not judge anything: " + "; ".join(wrong) + ".")


@router.get("")
def about() -> dict[str, Any]:
    """The kinds of invention, the ladder, and the published cases that the calculations reproduce."""
    from cortexa.industry.register import register

    return {"kinds": [k.as_dict() for k in KINDS.values()], "steps": ladder.as_steps(), "path": list(ladder.PATH),
            "reviews": [{"id": i, "name": n, "about": a} for i, (n, a) in ladder.REVIEWS.items()], "trust": _trust(), "limits": suit.LIMITS,
            "models": [{"id": m, "name": register().get(m)["name"]} for k in KINDS.values() for m in k.models]}


class New(BaseModel):
    project_id: str
    kind: str = "suit"
    name: Name
    purpose: Text = ""
    model: str = ""


class Change(BaseModel):
    name: Name | None = None
    purpose: Text | None = None
    values: Values | None = Field(None, max_length=200)
    state: Literal["active", "archived"] | None = None


class Remark(BaseModel):
    message: Name = ""


class Test(BaseModel):
    step: str
    facility: str | None = None


class Review(BaseModel):
    review: str


class Try(BaseModel):
    values: Values = Field(max_length=200)
    case: Literal["today", "worst"] = "today"


@router.get("/inventions")
def inventions(r: Request, project_id: str) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        return ledger.listing(tx, project_id)


@router.post("/inventions")
def begin(r: Request, b: New) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return ledger.full(tx, ledger.create(tx, b.project_id, b.kind, b.name, b.purpose, b.model)["id"])


@router.get("/inventions/{id}")
def invention(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        return ledger.full(tx, id)


@router.put("/inventions/{id}")
def change(r: Request, id: str, b: Change) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        ledger.change(tx, id, name=b.name, purpose=b.purpose, values=b.values, state=b.state)
        return ledger.full(tx, id)


UNSTATED = ["Strength of the wall: the breaking strength of the fabric is not given."]


def usable(k: Kind, given: dict[str, Any]) -> tuple[dict[str, Any], tuple[str, ...]]:
    """What can be calculated with these values. Only the strength of the wall may be left open; it is then left out and said so."""
    values = k.clean(given)
    missing = [f for f in k.missing(values) if f.id != "strength"]
    if missing:
        raise CortexaError("Still empty: " + ", ".join(f.name.lower() for f in missing) + ".")
    if values.get("strength") is None:
        return values | {"strength": 1.0}, ("strength",)
    return values, ()


@router.post("/try")
def attempt(r: Request, b: Try) -> dict[str, Any]:
    """The planned day at the real place, at once and without a record. It does not count for the ladder."""
    values, leave = usable(kind("suit"), b.values)
    t = S(r).proving
    if b.case == "worst":
        cases = t.worst(values)
    else:
        course = t.mars(values, t.now()) if values["body"] == "mars" else t.moon(values)
        cases = [trials.Case("The planned day at the place", course, values)]
    out = trials.run([trials.replace(c, leave=(*c.leave, *leave)) for c in cases])
    return out | {"left_out": UNSTATED if leave else []}


@router.post("/inventions/{id}/versions")
def save(r: Request, id: str, b: Remark) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        ledger.save(tx, id, b.message)
        return ledger.full(tx, id)


@router.get("/versions/{id}")
def version(r: Request, id: str) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        v, row, found = ledger.version(tx, id)
        return {**v, "kind": row["kind"], "standing": ladder.standing(kind(row["kind"]), v, found),
                "evidence": [{"id": e["id"], "kind": e["kind"], "step": e["lock"]["step"], "title": e["title"], "verdict": e["verdict"], "outcome": e["outcome"],
                              "summary": e["assessment"]["summary"], "created_at": e["created_at"], "answer": e["metrics"].get("answer")} for e in found]}


@router.get("/versions/{id}/facilities")
def facilities(r: Request, id: str) -> list[dict[str, Any]]:
    with S(r).db.begin() as tx:
        v, _, _ = ledger.version(tx, id)
    return S(r).proving.candidates(v["choices"]["values"])


@router.post("/versions/{id}/tests")
def test(r: Request, id: str, b: Test) -> dict[str, Any]:
    _trusted()
    s = S(r)
    with s.db.begin() as tx:
        v, row, found = ledger.version(tx, id)
    k = kind(row["kind"])
    ladder.must_be_next(k, v, found, b.step)
    result = trials.run(s.proving.cases(b.step, v["choices"]["values"], b.facility))
    with s.db.begin() as tx:
        return ledger.keep_test(tx, v, row, b.step, result, b.facility)


@router.post("/versions/{id}/reviews")
def review(r: Request, id: str, b: Review) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        v, row, found = ledger.version(tx, id)
        k = kind(row["kind"])
        ladder.must_be_next(k, v, found, b.review)
        return ledger.keep_review(tx, v, row, b.review, ladder.review(k, v, found, b.review))


@router.get("/versions/{id}/compare")
def compare(r: Request, id: str) -> dict[str, Any]:
    """The same planned day for real suits, with their published figures."""
    from cortexa.industry.register import register

    s = S(r)
    with s.db.begin() as tx:
        v, row, _ = ledger.version(tx, id)
    k = kind(row["kind"])
    own, open_ = usable(k, v["choices"]["values"])
    course = s.proving.mars(own, s.proving.now()) if own["body"] == "mars" else s.proving.moon(own)
    rows = [{"id": id, "name": f"{v['name']}, version {v['number']}", "own": True, "said": UNSTATED if open_ else [], "left": list(open_), **suit.day(own, course, leave=open_).as_dict()}]
    for m in k.models:
        values, leave, said = models.beside(k, m, own)
        rows.append({"id": m, "name": register().get(m)["name"], "own": False, "said": said, "left": list(leave), **suit.day(values, course, leave=leave).as_dict()})
    return {"place": own.get("place"), "conditions": trials.conditions(course, own["hours"]), "rows": [{x: y for x, y in d.items() if x != "series"} for d in rows]}
