"""The wind over the launch sites in December (D-99).

`winds.json` is made by `tools/derive/launch_winds.py` from the soundings of weather balloons: for every site the average of thirty Decembers,
and three real days. A path is always planned for the average, as NASA planned those of the Saturn V; the wind of the chosen day then
meets a rocket that keeps to its plan until it has left the air.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

FILE = Path(__file__).with_name("winds.json")
STEP, LOW = 100.0, 1000.0  # the grid of ascent.Air: metres, and how far below the sea it begins
SHOWN = np.arange(0.0, 25001.0, 250.0)  # the heights at which a wind is shown: metres
KEPT, GONE = 30e3, 50e3  # balloons end near 30 km; above, the last wind is kept and fades until 50 km, where the air no longer presses
LIFT = 2.0  # side force of a slender body per radian and frontal area (Munk 1924): any body that grows from a point to its full width has it
PSF = 47.880  # Pa: a pound per square foot
# What makers have given the authorities as the load at which their rocket breaks, engines running: pressure times angle, psf times degrees.
# Eight rockets, names withheld (Aerospace report ATR-2023-00204, table 1). Rockets are designed for far less.
BREAKS_FROM = "Stage Survivability After Launch Abort, Aerospace Corporation for the FAA, 2022"
BREAKS = ((4000, 4000), (4600, 8500), (2600, 4800), (14000, 14000), (4373, 16819), (5280, 50090), (12350, 12350), (10000, 10000))
LAG = 1.4  # degrees by which the steering of a real rocket falls behind the wind: 1.2 on Apollo 8, 1.37 on Apollo 15 (AS-503, table 11-3; AS-510, table 10-1)
DAYS = {"middling": "a middling December day", "strong": "a day whose wind lies further from the average than on nineteen December days of twenty", "strongest": "a day whose wind lies further from the average than on ninety-nine December days of a hundred"}


@dataclass(frozen=True, slots=True, eq=False)
class Wind:
    """Where the air goes, metres a second towards the east and the north, by height above the sea on the grid of the air."""

    east: np.ndarray
    north: np.ndarray
    name: str = ""
    key: str = ""  # of a wind of the table: station and day

    def at(self, h: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        x = np.minimum(np.maximum((h + LOW) / STEP, 0.0), len(self.east) - 1.001)
        i = x.astype(np.intp)
        s = x - i
        return self.east[i] + s * (self.east[i + 1] - self.east[i]), self.north[i] + s * (self.north[i + 1] - self.north[i])


def made(heights: Any, east: Any, north: Any, name: str = "", key: str = "") -> Wind:
    """A wind from any levels. Above the last one it is kept, and fades above 30 km."""
    h = np.arange(-LOW, 90e3 + STEP, STEP)
    top = max(float(heights[-1]), KEPT)
    fade = np.clip((max(GONE, top + 10e3) - h) / (max(GONE, top + 10e3) - top), 0.0, 1.0)
    return Wind(np.interp(h, heights, east) * fade, np.interp(h, heights, north) * fade, name, key)


def beyond(load: float) -> int:
    """How many of the eight rockets whose makers state a breaking load might break under `load` (Pa times degrees)."""
    return sum(load / PSF > low for low, _ in BREAKS)


@lru_cache(maxsize=1)
def _all() -> dict[str, Any]:
    return json.loads(FILE.read_text())


def site(id: str | None) -> dict[str, Any] | None:
    """What is known of the wind over a launch site: the station, how far away it is, how many soundings, and its days."""
    d = _all()
    s = d["sites"].get(id or "")
    if not s:
        return None
    t = d["stations"][s["station"]]
    return {"station": t["name"], "km": s["km"], "soundings": t["soundings"], "from": t["from"], "to": t["to"], "source": d["source"], "url": d["url"],
            "days": {k: {n: x[n] for n in ("date", "hour", "top", "off")} | _peak(day(id or "", k)) for k, x in t["days"].items()}}


def _peak(w: Wind) -> dict[str, float]:
    """The fastest wind of a day, read as the climb and its chart read it, so that the two never disagree."""
    v = np.hypot(*w.at(SHOWN))
    i = int(v.argmax())
    return {"fastest": round(float(v[i]), 1), "at": float(SHOWN[i])}


def keys() -> list[str]:
    """Every wind of the table."""
    return [f"{s}:{k}" for s, t in _all()["stations"].items() for k in ("usual", *t["days"])]


def kept(key: str) -> Wind:
    s, k = key.split(":")
    d = _all()
    t = d["stations"][s] if k == "usual" else d["stations"][s]["days"][k]
    return made(np.arange(len(t["u"])) * float(d["step"]), t["u"], t["v"], "the average December wind" if k == "usual" else DAYS[k], key)


def usual(id: str) -> Wind:
    return kept(f"{_all()['sites'][id]['station']}:usual")


def day(id: str, which: str) -> Wind:
    return kept(f"{_all()['sites'][id]['station']}:{which}")


def along(heights: Any, ahead: Any, right: Any, azimuth: float, name: str = "") -> Wind:
    """A wind given as in the reports of the Saturn V: with the flight, and towards its right."""
    a = math.radians(azimuth)
    x, y = np.asarray(ahead, float), np.asarray(right, float)
    return made(heights, x * math.sin(a) + y * math.cos(a), x * math.cos(a) - y * math.sin(a), name)
