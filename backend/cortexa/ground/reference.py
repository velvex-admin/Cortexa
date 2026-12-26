"""Published shares of contact, against which the calculation is held (D-112)."""

from __future__ import annotations

from functools import lru_cache

from cortexa.core.cases import Case
from cortexa.ground.coverage import Orbit, contact
from cortexa.industry.register import register

LANDSAT = Orbit(705e3, 705e3, 98.2)
SHUTTLE = Orbit(300e3, 300e3, 28.5)
ISS = Orbit(415e3, 415e3, 51.6)
SIOUX = {"id": "sioux-falls", "name": "Sioux Falls", "lat": 43.736, "lon": -96.62, "mask": 0.0}
USGS = "https://www.usgs.gov/landsat-missions/landsat-data-space-earth"
SVAL = "https://en.wikipedia.org/wiki/Svalbard_Satellite_Station"
TDRS = "https://www.nasa.gov/missions/tdrs/tdrs-an-era-of-continuous-space-communications"
WEST, EAST, GUAM = -41.0, -171.0, 85.0


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    svalbard = [s for n in register().networks for s in n["stations"] if s["id"] == "svalbard"]
    sioux = contact(LANDSAT, [SIOUX], days=16)["stations"][0]
    pole = contact(LANDSAT, svalbard, days=16)
    two, three = contact(SHUTTLE, [], [WEST, EAST], days=10), contact(SHUTTLE, [], [WEST, EAST, GUAM], days=10)
    ssc = [s for n in register().networks if n["id"] == "ssc" for s in n["stations"]]
    ground = contact(ISS, ssc, days=10)
    return [
        Case("landsat-pass", "Landsat, 705 km, at Sioux Falls", "Longest pass from horizon to horizon", 14, sioux["longest_min"], "min", 1, USGS),
        Case("landsat-several", "Landsat, 705 km, at Sioux Falls", "Passes a day, published as “several”", 5, sioux["passes_day"], "", 3, USGS, "“Several times each day” is taken as three to eight."),
        Case("svalbard-all", "A satellite over the poles, at Svalbard", "Passes a day; the station hears every one", 14, pole["passes_day"], "", 1, SVAL, f"The satellite goes round {pole['orbits_day']:.1f} times a day."),
        Case("relay-two", "A craft in low orbit with two groups of relay satellites", "Share of the time in contact", 85, two["share"] * 100, "%", 8, TDRS, "The gap lies over the Indian Ocean. The calculation is a little too good: it leaves out how far the antennas can swing."),
        Case("relay-three", "The same with the third over the Indian Ocean", "Share of the time in contact", 99, three["share"] * 100, "%", 1.1, TDRS, "Published: more than 99 percent."),
        Case("ground-only", "The station ISS, heard from the ground alone", "Share of the time in contact", 15, ground["ground_share"] * 100, "%", 6, TDRS, "Published for the ground stations of the first years of spaceflight. Their places could not be read, so the eleven stations of SSC stand in for them; this supports only the size of the number."),
    ]
