"""What the months do to people: dose, bones, illness, and how alone they are (D-128)."""

from __future__ import annotations

from math import cos, exp, pi

from cortexa.flight.aboard import DOSE
from cortexa.proving.habitat import COSMIC, behind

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


# -- radiation (D-129) ------------------------------------------------------------------------------------------------------------------------
SUN_FROM = "NASA and NOAA: the Sun was quietest in December 2019 and reached its greatest activity in October 2024; a round of it lasts about eleven years"
QUIET, RISES, ROUND = -7.04, 4.83, 11.0  # years from 31 December 2026 to the last quiet time; from quiet to active; one whole round


def quiet(day: float) -> float:
    """How quiet the Sun is, 1 at its quietest, 0 at its most active, if it keeps its usual round. A quiet Sun lets more cosmic rays in."""
    x = (day / 365.25 - QUIET) % ROUND
    return 0.5 * (1 + cos(pi * x / RISES)) if x < RISES else 0.5 * (1 - cos(pi * (x - RISES) / (ROUND - RISES)))


def cover(grams: float, outside: float) -> float:
    """Share of the cosmic rays on the ground of Mars that is left when the house lies under so many g/cm² of soil and the crew is outside so many hours a day."""
    out = outside / 24
    return out + (1 - out) * behind(COSMIC["mars"], grams)


def dose(leaves: float, go: float, stay: float, back: float, left: float = 1.0, calm: float | None = None) -> float:
    """mSv for one person over the whole journey. `calm`: how quiet the Sun is all the time; None: as its round lets expect."""
    def over(a: float, days: float, where: str) -> float:
        low, high = DOSE[where][:2]
        n = max(int(days / 10), 1)
        return days * sum(low + (high - low) * (quiet(a + (i + 0.5) * days / n) if calm is None else calm) for i in range(n)) / n
    return over(leaves, go, "deep") + left * over(leaves + go, stay, "mars") + over(leaves + go + stay, back, "deep")
