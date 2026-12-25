"""The exact conditions of a test, written so that anyone can calculate it again (D-90).

Numbers are rounded to seven digits before the test, not after it: what is kept is what was used.
"""

from __future__ import annotations

import gzip
import json
from typing import Any

import numpy as np

from cortexa.proving.surroundings import Course
from cortexa.proving.trials import Case

FILE = "conditions.json.gz"
CURVES = ("t", "pressure", "air", "wind", "ground", "sky", "beam", "spread", "sun", "cells")
FIGURES = ("name", "gas", "albedo", "gravity", "dose")


def plain(x: Any) -> Any:
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, np.ndarray | list | tuple):
        return [plain(v) for v in x]
    if isinstance(x, float | np.floating):
        return float(f"{float(x):.7g}")
    return x.item() if isinstance(x, np.generic) else x


def _course(c: Course) -> dict[str, Any]:
    return {k: plain(getattr(c, k)) for k in FIGURES} | {"notes": list(c.notes), "facts": plain(c.facts)} | {k: None if getattr(c, k) is None else plain(np.asarray(getattr(c, k), float)) for k in CURVES}


def _open(d: dict[str, Any]) -> Course:
    return Course(**{k: d[k] for k in FIGURES}, **{k: None if d[k] is None else np.array(d[k], float) for k in CURVES}, notes=tuple(d["notes"]), facts=d["facts"])


def seal(c: Case) -> dict[str, Any]:
    return {"name": c.name, "values": plain(c.values), "dusty": c.dusty, "harder": c.harder, "note": c.note, "leave": list(c.leave), "course": _course(c.course), "light": None if c.light is None else _course(c.light)}


def unseal(d: dict[str, Any]) -> Case:
    return Case(d["name"], _open(d["course"]), d["values"], d["dusty"], d["harder"], d["note"], tuple(d["leave"]), None if d["light"] is None else _open(d["light"]))


def write(cases: list[dict[str, Any]]) -> bytes:
    return gzip.compress(json.dumps(cases, separators=(",", ":"), allow_nan=False).encode(), mtime=0)


def read(body: bytes) -> list[dict[str, Any]]:
    return json.loads(gzip.decompress(body))
