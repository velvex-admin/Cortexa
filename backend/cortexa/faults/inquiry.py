"""The search for the cause of a failure: does a branch of the fault tree agree with the readings (D-113)?

The words are those of NASA's own review of the loss of Falcon 9 CRS-7: non-credible, credible, probable, most probable.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.faults import afar
from cortexa.faults.afar import ALL as CAUSES
from cortexa.faults.afar import fits as applies
from cortexa.faults.catalogue import CHANNELS
from cortexa.faults.readings import value

CAP = 6.0  # a reading that is further off counts no more than this many steps
FAR = 3.6  # steps, on the average
WORDS = {"most": "most probable", "probable": "probable", "credible": "credible", "no": "non-credible"}


def branches(stages: list[dict[str, Any]], returned: bool) -> list[dict[str, Any]]:
    """The fault tree of this rocket: every cause in every stage where it can sit."""
    out = []
    for c in CAUSES.values():
        for i in range(len(stages)):
            if applies(c, i, stages, returned) and (c.id != "landing" or returned):
                whole = c.where in ("whole", "first", "return", "craft")
                out.append({"id": f"{c.id}/{i}", "cause": c.id, "stage": i, "part": c.part, "name": c.name, "in": "" if whole else stages[i]["name"], "how": c.how})
    return out


def _far(wrong: dict[str, Any], t: np.ndarray, fr: dict[str, Any], seen: list[tuple[dict[str, Any], np.ndarray]], at: float | None) -> tuple[float, list[tuple[str, float]]]:
    """How far what this cause writes lies from what was written, in steps of the instruments, over all channels in which something happened or should have."""
    rows = []
    for c, y in seen:
        want = value(wrong, {}, t, fr, c["kind"], c["stage"], at)
        ok = ~(np.isnan(want) | np.isnan(y))
        moved = ok & ((np.abs(y - c["planned"]) > 2 * c["step"]) | (np.abs(want - c["planned"]) > 2 * c["step"]))
        if moved.any():
            d = np.minimum(np.abs(want - y)[moved] / c["step"], CAP)
            rows.append((c["name"], float(np.sqrt((d * d).mean()))))
    return (sum(e for _, e in rows) / len(rows) if rows else 0.0), rows


def _off(cause: str, stage: int, r: dict[str, Any], engines: int) -> tuple[float, list[tuple[str, float]]]:
    """The smallest distance between what this cause would have written and what was written, over all moments and sizes."""
    t = np.array(r["t"], float)
    fr = {"end": r["end"], "burns": {int(i): tuple(b) for i, b in r["burns"].items()}} | ({"craft": True} if r.get("craft") else {})
    if stage not in fr["burns"]:
        return 99.0, []
    a, b = fr["burns"][stage]
    if cause in ("electric", "slosh", "crossed", "case") and not a - 1 <= r["end"] <= b * 1.03 + 6:
        return 99.0, []  # it ended while another stage was burning
    seen = [(c, np.array([np.nan if v is None else v for v in c["y"]], float)) for c in r["channels"]]
    free = cause in ("leak", "feed", "pressure") or cause == "pump" and engines >= 3  # the others have a moment of their own
    best, against = 99.0, []

    def look(moments: list[float | None], sizes: tuple[float, ...]) -> tuple[float, list[tuple[str, float]], float | None]:
        near, rows_, where = 99.0, list[tuple[str, float]](), None
        for at in moments:
            for size in sizes:
                m, rows = _far({"cause": cause, "stage": stage, "at": 0.5, "size": size, "engines": engines}, t, fr, seen, at)
                if m < near:
                    near, rows_, where = m, rows, at
        return near, rows_, where

    if cause == "shield":  # with it the record ends
        best, against, _ = look([r["end"] - 1.0], afar.SIZES)
    elif cause in afar.CAUSES:
        last = max(min(b, r["end"] - 1.0), a)
        gap = (last - a) / 15
        _, _, mid = look([*np.linspace(a, last, 16)], afar.SIZES)
        best, against, _ = look([*np.linspace(max(a, (mid or a) - gap), min(last, (mid or a) + gap), 9)], afar.SIZES)
    elif free:  # first roughly over the whole burn, then closely round the best moment
        last = min(b, r["end"] - 4.0)
        gap = (last - a) / 15
        _, _, mid = look([*np.linspace(a, last, 16)], (0.8, 1.15))
        best, against, _ = look([*np.linspace(max(a, (mid or a) - gap), min(last, (mid or a) + gap), 9)], (0.7, 0.85, 1.0, 1.15, 1.3))
    else:
        best, against, _ = look([None], (0.7, 0.85, 1.0, 1.15, 1.3))
    return best, sorted(against, key=lambda x: -x[1])[:3]


@lru_cache(maxsize=256)
def _all(key: str, stages: tuple[tuple[Any, ...], ...], returned: bool) -> tuple[tuple[str, float, tuple[tuple[str, float], ...]], ...]:
    import json
    r = json.loads(key)
    rows = [dict(zip(("name", "role", "solid", "engines", "propellant_kg", "does"), s, strict=True)) for s in stages]
    out = []
    for b in branches(rows, returned):
        m, against = _off(b["cause"], b["stage"], r, int(rows[b["stage"]]["engines"] or 1))
        out.append((b["id"], round(m, 3), tuple(against)))
    return tuple(out)


def weigh(r: dict[str, Any], stages: list[dict[str, Any]], returned: bool = False) -> dict[str, dict[str, Any]]:
    """Every branch with its distance and the word for it."""
    import json
    key = json.dumps({k: r[k] for k in ("t", "end", "burns", "channels", "craft") if k in r}, separators=(",", ":"))
    got = _all(key, tuple((s["name"], s["role"], bool(s["solid"]), s["engines"], s.get("propellant_kg") or 0, tuple(s.get("does") or ())) for s in stages), returned)
    near = min((m for _, m, _ in got), default=99.0)
    alike = [i for i, m, _ in got if m <= max(near * 1.35, near + 0.25) and m <= FAR]  # what lies further off explains nothing
    out = {}
    for id, m, against in got:
        word = "no" if m > max(2.2, near + 1.6) else "credible" if id not in alike else "most" if len(alike) == 1 else "probable"
        out[id] = {"off": m, "word": word, "alike": [x for x in alike if x != id] if id in alike else [], "against": [{"name": n, "off": round(e, 1)} for n, e in against if e > 1.2]}
    return out


__all__ = ["CHANNELS", "WORDS", "branches", "weigh"]
