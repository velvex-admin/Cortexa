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


def _planet(id, name, naif, years, au, spin, **k):
    return Body(id, name, naif, "sun", k.pop("cls", "terrestrial"), k.pop("frame", f"IAU_{name.upper()}"),
                years * 365.25 * DAY, au * AU, spin, **k)


def _moon(id, name, naif, parent, days, km, kernel, **k):
    return Body(id, name, naif, parent, "moon", k.pop("frame", f"IAU_{name.upper()}"), days * DAY, km * 1e3,
                k.pop("spin", days * DAY), kernel=kernel, **k)


BODIES: dict[str, Body] = {
    b.id: b
    for b in (
        Body("sun", "Sun", 10, None, "star", "IAU_SUN", 0, 0, 25.4 * DAY, solid=False),
        _planet("mercury", "Mercury", 199, 0.2408, 0.387, 58.6 * DAY),
        _planet("venus", "Venus", 299, 0.6152, 0.723, 243 * DAY, atmosphere="thick carbon dioxide"),
        _planet("earth", "Earth", 399, 1.0, 1.0, DAY, frame="ITRF93", atmosphere="nitrogen and oxygen"),
        _moon("moon", "Moon", 301, "earth", 27.32, 384400, "naif-de442s", frame="MOON_ME"),
        _planet("mars", "Mars", 499, 1.8808, 1.524, 1.026 * DAY, kernel="naif-mar099s",
                atmosphere="thin carbon dioxide"),
        _moon("phobos", "Phobos", 401, "mars", 0.3189, 9376, "naif-mar099s"),
        _moon("deimos", "Deimos", 402, "mars", 1.263, 23463, "naif-mar099s"),
        _planet("jupiter", "Jupiter", 599, 11.862, 5.203, 0.41354 * DAY, cls="giant", solid=False,
                kernel="naif-jup365", atmosphere="hydrogen and helium"),
        _moon("io", "Io", 501, "jupiter", 1.769, 421800, "naif-jup365"),
        _moon("europa", "Europa", 502, "jupiter", 3.551, 671100, "naif-jup365"),
        _moon("ganymede", "Ganymede", 503, "jupiter", 7.155, 1070400, "naif-jup365"),
        _moon("callisto", "Callisto", 504, "jupiter", 16.689, 1882700, "naif-jup365"),
        _planet("saturn", "Saturn", 699, 29.457, 9.537, 0.44401 * DAY, cls="giant", solid=False,
                kernel="naif-sat441", atmosphere="hydrogen and helium"),
        _moon("mimas", "Mimas", 601, "saturn", 0.942, 185540, "naif-sat441"),
        _moon("enceladus", "Enceladus", 602, "saturn", 1.370, 238040, "naif-sat441"),
        _moon("tethys", "Tethys", 603, "saturn", 1.888, 294670, "naif-sat441"),
        _moon("dione", "Dione", 604, "saturn", 2.737, 377420, "naif-sat441"),
        _moon("rhea", "Rhea", 605, "saturn", 4.518, 527070, "naif-sat441"),
        _moon("titan", "Titan", 606, "saturn", 15.945, 1221870, "naif-sat441", atmosphere="thick nitrogen"),
        _moon("iapetus", "Iapetus", 608, "saturn", 79.33, 3560840, "naif-sat441"),
        _planet("uranus", "Uranus", 799, 84.02, 19.19, 0.71833 * DAY, cls="giant", solid=False,
                kernel="naif-ura184", atmosphere="hydrogen, helium and methane"),
        _moon("miranda", "Miranda", 705, "uranus", 1.413, 129900, "naif-ura184"),
        _moon("ariel", "Ariel", 701, "uranus", 2.520, 190900, "naif-ura184"),
        _moon("umbriel", "Umbriel", 702, "uranus", 4.144, 266000, "naif-ura184"),
        _moon("titania", "Titania", 703, "uranus", 8.706, 436300, "naif-ura184"),
        _moon("oberon", "Oberon", 704, "uranus", 13.463, 583500, "naif-ura184"),
        _planet("neptune", "Neptune", 899, 164.8, 30.07, 0.67125 * DAY, cls="giant", solid=False,
                kernel="naif-nep097", atmosphere="hydrogen, helium and methane"),
        _moon("triton", "Triton", 801, "neptune", 5.877, 354800, "naif-nep097"),
        _planet("pluto", "Pluto", 999, 247.9, 39.48, 6.3872 * DAY, cls="dwarf", kernel="naif-plu060",
                atmosphere="very thin nitrogen"),
        _moon("charon", "Charon", 901, "pluto", 6.3872, 19596, "naif-plu060"),
    )
}


def children(id: str) -> list[Body]:
    return [b for b in BODIES.values() if b.parent == id]
