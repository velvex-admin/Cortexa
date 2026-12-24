"""The worlds. Sizes, masses and rotation come from the kernels; this list says which and how to show them."""

from __future__ import annotations

from dataclasses import dataclass

DAY = 86400.0


@dataclass(frozen=True, slots=True)
class Body:
    id: str
    name: str
    naif: int
    parent: str | None
    cls: str  # star, terrestrial, moon, giant, dwarf
    frame: str
    period: float  # orbital period in seconds, used only to choose sampling steps and path lengths
    orbit: float  # typical orbital radius in metres, same use
    spin: float  # rotation period in seconds, same use
    solid: bool = True  # is there ground to stand on?
    kernel: str = "naif-de442s"
    atmosphere: str = ""


AU = 1.495978707e11

BODIES: dict[str, Body] = {
    b.id: b
    for b in (
        Body("sun", "Sun", 10, None, "star", "IAU_SUN", 0, 0, 25.4 * DAY, solid=False),
        Body("earth", "Earth", 399, "sun", "terrestrial", "ITRF93", 365.25 * DAY, AU, DAY, atmosphere="nitrogen and oxygen"),
        Body("moon", "Moon", 301, "earth", "moon", "MOON_ME", 27.32 * DAY, 384400e3, 27.32 * DAY),
        Body("mars", "Mars", 499, "sun", "terrestrial", "IAU_MARS", 686.98 * DAY, 1.524 * AU, 1.026 * DAY, kernel="naif-mar099s",
             atmosphere="thin carbon dioxide"),
        Body("phobos", "Phobos", 401, "mars", "moon", "IAU_PHOBOS", 0.3189 * DAY, 9376e3, 0.3189 * DAY, kernel="naif-mar099s"),
        Body("deimos", "Deimos", 402, "mars", "moon", "IAU_DEIMOS", 1.263 * DAY, 23463e3, 1.263 * DAY, kernel="naif-mar099s"),
    )
}

# The other planets are only points of light (D-78): name, number of the system's centre of mass, brightness at 1 au from
# Sun and eye seen full, and how it fades with the angle Sun-planet-eye in degrees (Astronomical Almanac, 1984 to 2006).
LIGHTS: tuple[tuple[str, int, float, tuple[float, ...]], ...] = (
    ("Mercury", 1, -0.42, (0.0380, -0.000273, 0.000002)), ("Venus", 2, -4.40, (0.0009, 0.000239, -0.00000065)),
    ("Jupiter", 5, -9.40, (0.005,)), ("Saturn", 6, -8.88, (0.044,)), ("Uranus", 7, -7.19, (0.0028,)), ("Neptune", 8, -6.87, ()),
)


def children(id: str) -> list[Body]:
    return [b for b in BODIES.values() if b.parent == id]
