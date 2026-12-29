"""What the months do to people: dose, bones, illness, and how alone they are (D-128)."""

from __future__ import annotations

from math import exp

BONES = (1.0, 1.5)  # % of density a month without weight
BONES_FROM = "NASA, Risk of spaceflight-induced bone changes: 1 to 1.5 % a month, in stays of four to six months"
ILLNESS_FROM = "NASA, Integrated Medical Model, service request S-20200303-423 (2020): four people for 426 and 923 days"
# person-days, medical events, chance of an illness for which one would be brought home from the station, chance of a death through illness
TOLD = ((4 * 426, 156.45, 0.0625, 0.0057), (4 * 923, 603.03, 0.2940, 0.0158))


def illness(people: float, days: float) -> tuple[float, float, float]:
    """Events, and the two risks as added-up danger: a power of the person-days through both published missions."""
    from math import log

    x = max(people * days, 1.0)
    (a, *first), (b, *second) = TOLD
    out = []
    for i, (p, q) in enumerate(zip(first, second, strict=True)):
        lo, hi = (p, q) if i == 0 else (-log(1 - p), -log(1 - q))
        out.append(lo * (x / a) ** (log(hi / lo) / log(b / a)))
    return out[0], out[1], out[2]


def chance(danger: float) -> float:
    return 1 - exp(-danger)
