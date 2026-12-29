"""What a test says: its checks, what runs out first, and the answer in words. The same for every kind of invention."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any

import numpy as np

MINUTE = 60.0


def amount(x: float) -> str:
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:.1f}" if abs(x) >= 10 else f"{x:.2f}"


def between(cold: float, hot: float) -> str:
    """Two temperatures in °C, or one if they are the same."""
    return f"{cold:.0f} °C" if f"{cold:.0f}" == f"{hot:.0f}" else f"{cold:.0f} to {hot:.0f} °C"


def lowest(share: float, of: str = "") -> str:
    """How far a battery is emptied. `share` from 0 to 1."""
    return "The battery stays full." if share > 0.995 else f"The battery falls to {share * 100:.0f} %{of}."


def energy(watt_hours: float) -> str:
    return f"{amount(watt_hours / 1000)} kWh" if abs(watt_hours) >= 10000 else f"{amount(watt_hours)} Wh"


def words(hours: float) -> str:
    if hours >= 48:
        return f"{hours / 24:.0f} days" if hours >= 72 else "more than two days"
    h, m = int(hours), int(round(hours % 1 * 60))
    h, m = (h + 1, 0) if m == 60 else (h, m)
    return f"{h} h {m:02d} min" if h else f"{m} min"


@dataclass(frozen=True, slots=True)
class Check:
    id: str
    name: str
    passes: bool | None  # None: cannot be answered
    text: str
    margin: float | None = None  # 0.1 means a tenth more than needed
    hours: float | None = None
    rule: str = ""  # entry of the rule book
    idle: bool = False  # the device chosen cannot work here at all; the check may still pass because other parts do its work


@dataclass(frozen=True, slots=True)
class Day:
    checks: list[Check]
    outcome: str
    summary: str
    hours: float  # until the first thing runs out
    first: str
    series: dict[str, Any] = field(default_factory=dict)
    figures: dict[str, Any] = field(default_factory=dict)

    @property
    def holds(self) -> bool:
        return self.outcome == "within_limits"

    def as_dict(self) -> dict[str, Any]:
        return {"checks": [{k: getattr(c, k) for k in ("id", "name", "passes", "text", "margin", "hours", "rule")} for c in self.checks],
                "outcome": self.outcome, "summary": self.summary, "hours": self.hours, "first": self.first, "series": self.series, "figures": self.figures}


def lacking(fields: list[Any]) -> Day:
    return Day([], "insufficient_data", "Not enough is known: " + "; ".join(f.name.lower() for f in fields) + ".", 0.0, "")


def conclude(checks: list[Check], leave: tuple[str, ...], holds: str, end: float, series: dict[str, Any], figures: dict[str, Any]) -> Day:
    """The answer from all checks. `holds`: what is said when all of them pass. `end`: hours that were calculated."""
    checks = [k for k in checks if k.id not in leave]
    ending = {k.id: k.hours for k in checks if k.hours is not None and k.hours < end}
    first = min(ending, key=lambda k: ending[k]) if ending else ""
    bad, unknown = [k for k in checks if k.passes is False], [k for k in checks if k.passes is None]
    lasting = min(ending.values()) if ending else end
    if bad:
        outcome, summary = "exceeds_limit", f"Does not hold: {', '.join(k.name.lower() for k in bad)}."
    elif unknown:
        outcome, summary = "insufficient_data", f"Cannot be answered: {', '.join(k.name.lower() for k in unknown)}."
    else:
        outcome, summary = "within_limits", holds
        if first:
            name = next(k.name for k in checks if k.id == first)
            summary += f" {name} is used up first, after {words(lasting)}."
        else:
            thin = min((k for k in checks if k.margin is not None), key=lambda k: k.margin or 0.0, default=None)
            if thin is not None and thin.margin is not None:
                summary += f" The smallest margin: {thin.name.lower()}, {thin.margin * 100:.0f} %."
    return Day(checks, outcome, summary, float(lasting), first, series, figures)


def curve(t: np.ndarray, span: float, points: int = 160) -> np.ndarray:
    """Which steps of a course are drawn: about `points` of them up to `span` seconds."""
    last = int(np.searchsorted(t, span, side="right"))
    return np.unique(np.linspace(0, max(last - 1, 0), min(points, max(last, 1))).astype(int))


class _Draws(threading.local):
    """Whether courses are drawn. A search or an expectation asks only for the verdict. It holds for its own thread, or a page opened meanwhile would get empty curves."""

    on = True

    def __getitem__(self, _: int) -> bool:
        return self.on

    def __setitem__(self, _: int, on: bool) -> None:
        self.on = on


DRAWS = _Draws()


def line(y: np.ndarray, cut: np.ndarray, digits: int = 1) -> list[float]:
    return [] if not DRAWS[0] else [round(float(x), digits) for x in np.broadcast_to(y, (int(cut[-1]) + 1,) if np.ndim(y) == 0 else np.shape(y))[cut]]
