"""The count of days beside the fixed date (D-107). Day 0 is 31 December 2026. It moves only when the owner says so, and never back."""

from __future__ import annotations

from datetime import date, timedelta

from cortexa.core.errors import CortexaError
from cortexa.registry import events, projects
from cortexa.registry.db import Tx

FREEZE = date(2026, 12, 31)
MOST = 36525.0  # a hundred years


def now(tx: Tx) -> float:
    return float(projects.get_setting(tx, "day", 0.0))


def go(tx: Tx, to: float) -> float:
    """On to that day."""
    here = now(tx)
    if to < here:
        raise CortexaError("Days that have passed do not come back.")
    if to > MOST:
        raise CortexaError("Cortexa counts a hundred years at most.")
    projects.set_setting(tx, "day", round(to, 4))
    if int(to) != int(here):
        events.record(tx, "day.passed", before=round(here, 2), day=round(to, 2))
    return round(to, 4)


def since(iso: str) -> float:
    """A date before the freeze, as a (negative) day."""
    return float((date.fromisoformat(iso) - FREEZE).days)


def dated(day: float) -> str:
    """What the calendar would show if it went on; only for comparison with real dates."""
    return (FREEZE + timedelta(days=int(day))).isoformat()
