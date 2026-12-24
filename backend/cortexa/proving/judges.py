"""The kinds of invention, and for each the calculation that judges it (D-84, D-88).

A kind is one module with the same names in it: `KIND` (its form), `METHOD`, `LIMITS`, `ASSUMPTIONS`, `day` (the calculation), `cases`
(published cases that it must reproduce first), `hours`, `wide`, `awake`, `held`, `raised`, `asks`, `points` (how it is tried and
reviewed), `WORDS` and `beside` (real hardware in its terms). `space` stands only in a kind that is tried in orbit.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.proving import habitat, plant, power, relay, rover, suit
from cortexa.proving.form import Kind

JUDGES: dict[str, Any] = {m.KIND.id: m for m in (suit, rover, habitat, power, plant, relay)}
KINDS: dict[str, Kind] = {id: m.KIND for id, m in JUDGES.items()}


def judge(id: str) -> Any:
    if id not in JUDGES:
        raise CortexaError(f"There is no kind of invention called “{id}” yet.")
    return JUDGES[id]


def kind(id: str) -> Kind:
    return judge(id).KIND


@lru_cache(maxsize=len(JUDGES))
def trust(id: str) -> tuple[dict[str, Any], ...]:
    """The published cases of one kind, each with what is calculated on this computer."""
    return tuple({**c.as_dict(), "kind": id} for c in judge(id).cases())


def trusted(id: str) -> None:
    """A calculation that fails its own published case may not judge an invention."""
    wrong = [c["name"] for c in trust(id) if not c["agrees"]]
    if wrong:
        raise CortexaError("The calculations do not reproduce their published cases on this computer, so they may not judge anything: " + "; ".join(wrong) + ".")
