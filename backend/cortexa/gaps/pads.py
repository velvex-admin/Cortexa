"""Where rockets start from: the latitude decides how much the turning of the Earth helps."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from cortexa.industry.register import register


@lru_cache(maxsize=1)
def pads() -> list[dict[str, Any]]:
    out = []
    for e in register().entries.values():
        if e["kind"] == "place" and e.get("type") == "launch_site":
            out += [{"place": e["id"], "pad": p["id"], "name": p["name"], "at": e["name"], "lat": p["lat"], "lon": p["lon"], "rockets": p.get("rockets", [])} for p in e.get("pads", []) if "lat" in p and p.get("status") != "ended"]
    return out
