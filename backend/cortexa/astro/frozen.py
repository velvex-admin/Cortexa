"""The world stands still on 31 December 2026 (D-79).

The date never changes. The planets are held as they stand on the day on which a journey to Mars needs the least fuel in
the window of 2028, so Mars is always reachable. Three worlds have their own clocks:

- Earth: broad daylight everywhere; its clock only turns the stars and the satellites. A button makes it night.
- The Moon: one lunar day, noon to noon, 29.53 Earth days.
- Mars: one Martian day, noon to noon, 24 h 39 min 35 s.

A clock that has gone once round starts again, so no season and no planet ever moves on. A flight or a journey leaves these
clocks and runs on real, continuing time.
"""

from __future__ import annotations

from typing import Any

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError

DATE = "2026-12-31"
ARRANGEMENT = "2028-11-23T12:00:00"
EARTH_DAY = "2026-12-31T12:00:00"  # for places on Earth: the real Sun, season and climate of the date
LENGTH = {
    "earth": 86164.0905,  # one turn against the stars, IERS
    "moon": 29.530588 * 86400,  # mean synodic month
    "mars": 88775.24409,  # mean solar day, Allison & McEwen 2000
}
# the small moons of Mars are looked at with the clock of Mars
KEPT_BY = {"earth": "earth", "moon": "moon", "mars": "mars", "phobos": "mars", "deimos": "mars", "sun": "earth"}
NOTE = ("The planets are held as they stand on 23 November 2028, when the journey to Mars needs the least fuel. "
        "The season on Mars is the same as on 31 December 2026, to within three degrees of its year of 360.")


def moment(astro: Astronomy, body: str, elapsed: float) -> float:
    """The astronomical time (et) at which a world is shown after its clock has run for `elapsed` seconds."""
    length = LENGTH[KEPT_BY[body]]
    return astro.et(ARRANGEMENT) + elapsed % length


def ground_time(astro: Astronomy, body: str, et: float | None = None, lon: float = 0.0, night: bool = False) -> float:
    """The time to use for conditions at a place: on Earth noon (or midnight) of the date itself, elsewhere the world's own clock."""
    if body == "earth":
        noon = astro.et(EARTH_DAY)
        noon += ((12 - local_hour(astro, "earth", lon, noon) + 12) % 24 - 12) * 3600
        return noon + (12 * 3600 if night else 0)
    return astro.et(ARRANGEMENT) if et is None else et


def local_hour(astro: Astronomy, body: str, lon: float, et: float) -> float:
    """True solar time at a place, 0 to 24: noon is when the Sun crosses its meridian."""
    _, under = astro.sub_solar(body, et)
    return (12 + (lon - under) / 15) % 24


def elapsed_for(astro: Astronomy, body: str, lon: float, hour: float) -> float:
    """How far the clock of a world must have run for it to be `hour` o'clock at a longitude."""
    clock = KEPT_BY.get(body)
    if clock not in ("moon", "mars") or body == "sun":
        raise CortexaError("On Earth it is always day. Use the night button to make it night.")
    length = LENGTH[clock]
    # Phobos and Deimos turn once per orbit, far faster than Mars; their own day decides
    day = length if body == clock else abs(_day(astro, body))
    start = astro.et(ARRANGEMENT)
    t = 0.0
    for _ in range(4):
        gap = (hour - local_hour(astro, body, lon, start + t % length)) % 24
        gap = gap - 24 if t and gap > 12 else gap
        t += gap / 24 * day
        if abs(gap) < 1e-4:
            break
    return t % length


def _day(astro: Astronomy, body: str) -> float:
    b = astro.body(body)
    spin = astro.constants(body)["spin_rate"]
    around = b if b.parent == "sun" else astro.body(b.parent or "sun")
    return 2 * 3.141592653589793 / (spin - 2 * 3.141592653589793 / around.period)


def about(astro: Astronomy) -> dict[str, Any]:
    """Everything the browser needs to show the standing world."""
    start = astro.et(ARRANGEMENT)
    return {
        "date": DATE, "epoch": start, "arrangement": ARRANGEMENT, "note": NOTE, "earth_et": astro.et(EARTH_DAY),
        "lengths": LENGTH, "kept_by": KEPT_BY, "lights": astro.lights(start),
    }
