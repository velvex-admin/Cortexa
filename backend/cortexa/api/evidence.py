"""The evidence book: comparisons with reality, ranges, credibility, files for others (D-90)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, StringConstraints

from cortexa.api.services import Services
from cortexa.core.errors import CortexaError
from cortexa.evidence.service import LARGEST_FILE

router = APIRouter(prefix="/evidence")
Short = Annotated[str, StringConstraints(max_length=80)]


def S(r: Request) -> Services:
    return r.app.state.services


class Widths(BaseModel):
    wide: dict[Short, float] = Field({}, max_length=100)


class Export(BaseModel):
    what: Literal["invention", "operation", "flight"]
    id: Short


@router.get("")
def book(r: Request) -> dict[str, Any]:
    return S(r).evidence.book()


@router.get("/versions/{id}")
def version(r: Request, id: str) -> dict[str, Any]:
    """The ranges that would be used for a version, and how far its results can be trusted."""
    e = S(r).evidence
    return {"spans": e.spans(id), "trust": e.trust(id)}


@router.post("/versions/{id}/ranges")
def ranges(r: Request, id: str, b: Widths) -> dict[str, str]:
    return {"job": S(r).evidence.range(id, b.wide)}


@router.post("/exports")
def export(r: Request, b: Export) -> dict[str, str]:
    return {"job": S(r).evidence.export(b.what, b.id)}


@router.get("/exports/{job_id}")
def file(r: Request, job_id: str) -> Response:
    name, body = S(r).evidence.file(job_id)
    return Response(body, media_type="application/zip", headers={"content-disposition": f'attachment; filename="{name}"'})


@router.post("/checks")
async def check(r: Request) -> dict[str, str]:
    """A file that someone has exported, calculated again on this computer. The file itself is the body of the request."""
    held, size = [], 0
    async for piece in r.stream():
        size += len(piece)
        if size > LARGEST_FILE:
            raise CortexaError("That file is larger than 60 MB.")
        held.append(piece)
    return {"job": await run_in_threadpool(S(r).evidence.check, b"".join(held))}


@router.get("/checks/{job_id}")
def checked(r: Request, job_id: str) -> dict[str, Any]:
    return S(r).evidence.checked(job_id)
