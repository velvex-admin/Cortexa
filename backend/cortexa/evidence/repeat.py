"""Calculates a result again from the values and conditions that were kept with it, and says what differs (D-90).

The file that is exported holds everything that a test needs. Only flights also need the positions of the planets, which every
installation of Cortexa has; their fingerprint is compared.
"""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.evidence import ranges
from cortexa.operating import verdicts
from cortexa.operating.base import Model
from cortexa.operating.links import Links
from cortexa.operating.weather import Weather
from cortexa.proving import sealed, trials
from cortexa.proving.judges import judge

FORMAT = "cortexa-evidence-1"
CONTENT = "evidence.json"
SAME = 1e-4  # numbers that differ by less than one part in ten thousand count as the same: processors round differently
LARGEST = 400 * 1024 * 1024  # bytes of the content, unpacked


# -- an operation: its light, air and contact ------------------------------------------------------------------------------------------
def seal_operation(w: Weather, l: Links | None) -> dict[str, Any]:
    case = sealed.seal(trials.Case("operation", w.course, {}))["course"]
    contact = None if l is None else {"t": sealed.plain(l.t), "stations": list(l.stations), "up": ["".join("1" if x else "0" for x in row) for row in l.up]} | {k: sealed.plain(getattr(l, k)) for k in ("apart", "delay", "height")}
    return {"course": case, "day": w.day, "per": w.per, "et": w.et, "season": sealed.plain(w.season), "dust": sealed.plain(w.dust), "contact": contact}


def open_operation(d: dict[str, Any]) -> tuple[Weather, Links | None]:
    course = sealed.unseal({"name": "", "course": d["course"], "values": {}, "dusty": False, "harder": 1.0, "note": "", "leave": [], "light": None}).course
    c = d["contact"]
    links = None if c is None else Links(np.array(c["t"], float), tuple(c["stations"]), np.array([[x == "1" for x in row] for row in c["up"]], bool).reshape(len(c["stations"]), len(c["t"])),
                                         np.array(c["apart"], float), np.array(c["delay"], float), np.array(c["height"], float))
    return Weather(course, d["day"], d["per"], d["et"], np.array(d["season"], float), np.array(d["dust"], float)), links


# -- what is compared ----------------------------------------------------------------------------------------------------------------------
def essence(kind: str, metrics: dict[str, Any]) -> dict[str, Any]:
    """The part of a result that must come out the same."""
    if kind == "proving":
        return {c["name"]: {"outcome": c["outcome"], "hours": c["hours"]} | {k["name"]: {x: k[x] for x in ("passes", "margin", "hours")} for k in c["checks"]} for c in metrics["cases"]}
    if kind == "ranges":
        return {"outcome": metrics["outcome"]} | {c["name"]: {"holds": c["holds"]} | {k["name"]: {"holds": k["holds"], "margins": k["range"]} for k in c["checks"]} for c in metrics["cases"]}
    if kind == "operation":
        return {"outcome": metrics["outcome"]} | {k["name"]: {x: k.get(x) for x in ("passes", "margin", "hours")} for k in metrics["checks"]}
    return {"steps": metrics.get("steps")} | dict(metrics["headline"])


def flat(d: Any, before: str = "") -> dict[str, Any]:
    if isinstance(d, dict):
        return {k: v for name, x in d.items() for k, v in flat(x, f"{before} › {name}" if before else str(name)).items()}
    if isinstance(d, list | tuple):
        return {k: v for i, x in enumerate(d) for k, v in flat(x, f"{before} {i + 1}").items()}
    return {before: d}


def differences(then: dict[str, Any], now: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
    """How many points were compared, and those that differ."""
    a, b, out = flat(then), flat(now), []
    for k in sorted(a.keys() | b.keys()):
        x, y = a.get(k), b.get(k)
        numbers = all(isinstance(v, int | float) and not isinstance(v, bool) for v in (x, y))
        if (abs(x - y) > SAME * max(abs(x), abs(y), 0.01)) if numbers else x != y:  # type: ignore[operator]
            out.append({"point": k, "then": x, "now": y})
    return len(a.keys() | b.keys()), out


# -- once more -----------------------------------------------------------------------------------------------------------------------------
def once_more(record: dict[str, Any], tell: Callable[[float, str], None] = lambda _a, _b: None, astro: Any = None) -> dict[str, Any] | None:
    """One record calculated again; None if there is nothing to calculate in it (a review, a mission)."""
    kind, kept = record["kind"], record.get("sealed")
    if kind not in ("proving", "ranges", "operation", "flight") or kept is None:
        return None
    then: dict[str, Any] = record["metrics"]
    if kind == "proving":
        now = trials.run(judge(record["what"]), [sealed.unseal(c) for c in kept])
    elif kind == "ranges":
        spans = [ranges.Input(**s) for s in then["inputs"]]
        now = ranges.calculate(judge(record["what"]), [sealed.unseal(c) for c in kept], spans, trials.Trials.shifted, then["combinations"], tell)
    elif kind == "operation":
        w, l = open_operation(kept)
        plan = record["plan"]
        m = Model(plan, w)
        now = verdicts.summary(m, m.run(plan["faults"] + record.get("hidden", [])), l)
    else:
        from cortexa.flight import plan as flights

        if astro is None:
            return None
        f = flights.fly(astro, kept["start_et"], kept["plan"], tell)
        now = {"headline": flights.headline(f), "steps": [f["steps_done"], len(kept["plan"]["steps"])]}
    count, off = differences(essence(kind, then), essence(kind, json.loads(json.dumps(now, default=float))))
    return {"compared": count, "differing": off[:40], "same": not off}


# -- the file ---------------------------------------------------------------------------------------------------------------------------------
def unpack(body: bytes) -> dict[str, Any]:
    """The content of an exported file. It may come from anyone: nothing in it is trusted before it is checked."""
    wrong = CortexaError("This is not a file that Cortexa has exported.")
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            info = z.getinfo(CONTENT)
            if info.file_size > LARGEST:
                raise wrong
            with z.open(info) as f:
                text = f.read(LARGEST + 1)
        content = json.loads(text)
    except (zipfile.BadZipFile, KeyError, ValueError, RuntimeError, NotImplementedError, EOFError, OSError):
        raise wrong from None
    if not isinstance(content, dict) or content.get("format") != FORMAT or not isinstance(content.get("records"), list):
        raise wrong
    return content


def everything(content: dict[str, Any], tell: Callable[[float, str], None] = lambda _a, _b: None, astro: Any = None) -> list[dict[str, Any]]:
    out, all_ = [], content["records"]
    for i, r in enumerate(all_):
        def part(f: float, text: str, i: int = i, title: str = r["title"]) -> None:
            tell((i + f) / len(all_), f"{title}: {text}")

        part(0.0, "once more")
        try:
            found = once_more(r, part, astro)
        except (KeyError, TypeError, ValueError, IndexError) as e:
            raise CortexaError(f"“{r.get('title', 'A record')}” cannot be calculated again: the file is damaged or was made by another version ({type(e).__name__}).") from None
        out.append({"id": r.get("id"), "title": r["title"], "again": found})
    return out
