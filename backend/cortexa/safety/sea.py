"""If the crew has to leave its rocket: where the capsule would come down, and how often the December sea there would let it (D-121)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

NEAR = 450.0  # km from the path within which a buoy speaks for the sea below it


@lru_cache(maxsize=1)
def measured() -> dict[str, Any]:
    """Made by `tools/derive/sea.py` from the hourly measurements of NOAA's buoys."""
    return dict(json.loads(Path(__file__).with_name("sea.json").read_text()))


def below(track: dict[str, Any]) -> list[dict[str, Any]]:
    """The buoys beside the path of the falling point, in the order in which it passes them."""
    lat, lon = np.radians(np.array(track["lat"], float)), np.radians(np.array(track["lon"], float))
    out = []
    for b in measured()["buoys"]:
        la, lo = np.radians(b["lat"]), np.radians(b["lon"])
        km = 6371 * 2 * np.arcsin(np.sqrt(np.clip(np.sin((lat - la) / 2) ** 2 + np.cos(lat) * np.cos(la) * np.sin((lon - lo) / 2) ** 2, 0, 1)))
        k = int(km.argmin())
        if km[k] < NEAR:
            out.append(b | {"km": round(float(km[k])), "t": float(track["t"][k])})
    return sorted(out, key=lambda b: b["t"])


def judge(track: dict[str, Any]) -> dict[str, Any]:
    m, rows = measured(), below(track)
    rule = f"{m['limits']} (limits for a planned splashdown; those for an escape are not published)"
    if not rows:
        return {"id": "sea", "state": "open", "text": "If the crew had to leave its rocket, it would come down in a sea of which no measurements are at hand here. Whether the weather there would let it is not judged.", "rule": rule}
    worst = min(rows, key=lambda b: b["ok"])
    days = 31 * worst["ok"]
    text = (f"If the crew had to leave its rocket, its capsule would come down in the sea. In December that is calm enough for a capsule {', '.join(f'{100 * b['ok']:.0f} percent of the time at buoy {b['id']} ({b['name']})' for b in rows)}. "
            + (f"A launch team would wait for one of about {days:.0f} such days in the month. Because the date stands still, the flight is not refused." if worst["ok"] < 0.5 else ""))
    return {"id": "sea", "state": "open" if worst["ok"] < 0.5 else "kept", "text": text.strip(), "rule": rule}
