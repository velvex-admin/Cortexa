"""The proving ground: the owner's inventions, their tests and reviews (D-81, D-84, D-88)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services
from cortexa.core.errors import CortexaError
from cortexa.proving import ladder, ledger, models, trials
from cortexa.proving.judges import JUDGES, judge, kind, trust, trusted

router = APIRouter(prefix="/proving")
Name = Annotated[str, StringConstraints(max_length=200)]
Text = Annotated[str, StringConstraints(max_length=4000)]
Values = dict[str, float | str | None]


def S(r: Request) -> Services:
    return r.app.state.services


@router.get("")
def about() -> dict[str, Any]:
    """The kinds of invention, the ladder, and the published cases that the calculations reproduce."""
    from cortexa.industry.register import register

    return {"kinds": [{**j.KIND.as_dict(), "limits": j.LIMITS, "trust": trust(id), "models": [{"id": m, "name": register().get(m)["name"]} for m in j.KIND.models]} for id, j in JUDGES.items()], "steps": ladder.as_steps(), "path": list(ladder.PATH),
            "reviews": [{"id": i, "name": n, "about": a} for i, (n, a) in ladder.REVIEWS.items()]}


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
    kind: Name = "suit"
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


def usable(j: Any, given: dict[str, Any]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    """What can be calculated with these values, the checks that drop out, and what is said about them.
    Only what the kind names as open may be empty: for a suit the strength of its fabric."""
    values, free = j.KIND.clean(given), getattr(j, "OPEN", {})
    missing = j.KIND.missing(values)
    hard = [f for f in missing if f.id not in free]
    if hard:
        raise CortexaError("Still empty: " + ", ".join(f.name.lower() for f in hard) + ".")
    return values | {f.id: free[f.id][1] for f in missing}, tuple(free[f.id][0] for f in missing), [free[f.id][2] for f in missing]


@router.post("/try")
def attempt(r: Request, b: Try) -> dict[str, Any]:
    """The planned day at the real place, at once and without a record. It does not count for the ladder."""
    j = judge(b.kind)
    values, leave, said = usable(j, b.values)
    t = S(r).proving
    cases = t.worst(j, values) if b.case == "worst" else [trials.Case("The planned day at the place", t.today(j, values), values)]
    return trials.run(j, [trials.replace(c, leave=(*c.leave, *leave)) for c in cases]) | {"left_out": said}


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
        v, row, _ = ledger.version(tx, id)
    return S(r).proving.candidates(judge(row["kind"]), v["choices"]["values"])


@router.post("/versions/{id}/tests")
def test(r: Request, id: str, b: Test) -> dict[str, Any]:
    s = S(r)
    with s.db.begin() as tx:
        v, row, found = ledger.version(tx, id)
    trusted(row["kind"])
    j = judge(row["kind"])
    ladder.must_be_next(j.KIND, v, found, b.step)
    result = trials.run(j, s.proving.cases(j, b.step, v["choices"]["values"], b.facility))
    with s.db.begin() as tx:
        return ledger.keep_test(tx, v, row, b.step, result, b.facility)


@router.post("/versions/{id}/reviews")
def review(r: Request, id: str, b: Review) -> dict[str, Any]:
    with S(r).db.begin() as tx:
        v, row, found = ledger.version(tx, id)
        j = judge(row["kind"])
        ladder.must_be_next(j.KIND, v, found, b.review)
        return ledger.keep_review(tx, v, row, b.review, ladder.review(j, v, found, b.review))


@router.get("/versions/{id}/compare")
def compare(r: Request, id: str) -> dict[str, Any]:
    """The same planned day for real hardware, with its published figures."""
    from cortexa.industry.register import register

    s = S(r)
    with s.db.begin() as tx:
        v, row, _ = ledger.version(tx, id)
    j = judge(row["kind"])
    own, open_, lacks = usable(j, v["choices"]["values"])
    course = s.proving.today(j, own)
    rows = [{"id": id, "name": f"{v['name']}, version {v['number']}", "own": True, "said": lacks, "left": list(open_), **j.day(own, course, leave=open_).as_dict()}]
    for m in j.KIND.models:
        values, leave, said = models.beside(j.KIND, m, own)
        rows.append({"id": m, "name": register().get(m)["name"], "own": False, "said": said, "left": list(leave), **j.day(values, course, leave=leave).as_dict()})
    return {"place": own.get("place"), "conditions": trials.conditions(course, j.hours(own)), "rows": [{x: y for x, y in d.items() if x != "series"} for d in rows]}
