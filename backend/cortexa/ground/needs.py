"""What a satellite needs before it serves anybody, by its purpose, and how long it takes to be put into service (D-112)."""

from __future__ import annotations

from typing import Any

P, E = "published", "estimate"
W = "https://en.wikipedia.org/wiki/"
S2C = "https://www.esa.int/Enabling_Support/Operations/A_smooth_start_to_life_in_orbit_for_Sentinel-2C"
GAL = "https://www.esa.int/Applications/Satellite_navigation/New_Galileo_satellites_operational_after_successful_in-orbit_testing"
SWOT = "https://en.wikipedia.org/wiki/Surface_Water_and_Ocean_Topography"

EARLY = {"name": "First days: health, unfolding, turning to the Sun", "days": 3.0, "basis": P}
PURPOSES: dict[str, dict[str, Any]] = {
    "broadband": {"name": "Internet or telephone, low orbit", "live": True, "users": "terminals or telephones", "steps": [EARLY, {"name": "Raising the orbit", "days": 25.0, "basis": E}, {"name": "Tests of the payload", "days": 14.0, "basis": E}],
                  "told": "Three to four weeks of raising are those of the first Starlink satellites. The tests are an estimate."},
    "broadcast": {"name": "Television, telephone or data, high orbit", "live": True, "users": "receivers", "steps": [EARLY, {"name": "Raising to the high orbit", "days": 12.0, "basis": P}, {"name": "Tests of the payload", "days": 30.0, "basis": E}],
                  "told": "Twelve days of raising are those of GOES-19 with chemical engines; with electric ones Eutelsat 172B took four months. The tests are an estimate."},
    "navigation": {"name": "Navigation", "live": False, "users": "receivers", "steps": [EARLY, {"name": "Moving to its place", "days": 54.0, "basis": P}, {"name": "Tests in orbit", "days": 58.0, "basis": P}, {"name": "Handing over", "days": 15.0, "basis": P}],
                   "told": "As Galileo 29 and 30 in 2024: 57 days to their places, 115 to the end of the tests, 130 until they were in service.", "source": GAL},
    "observation": {"name": "Pictures or radar of the Earth", "live": False, "users": "people who use the pictures", "steps": [EARLY, {"name": "Tests and calibration", "days": 87.0, "basis": P}], "told": "As Sentinel-2C in 2024: three days, then about three months in all.", "source": S2C},
    "weather": {"name": "Weather", "live": False, "users": "weather services", "steps": [EARLY, {"name": "Tests and calibration", "days": 87.0, "basis": E}], "told": "Taken from Sentinel-2C.", "source": S2C},
    "science": {"name": "Science", "live": False, "users": "a science team", "steps": [EARLY, {"name": "Moving, unfolding, calibration", "days": 219.0, "basis": P}], "told": "As SWOT: launched on 16 December 2022, measuring from 26 July 2023. Others were quicker: PACE gave data after 63 days.", "source": SWOT},
    "relay": {"name": "Relay for other satellites", "live": True, "users": "satellites with a matching radio", "steps": [EARLY, {"name": "Raising to the high orbit", "days": 12.0, "basis": E}, {"name": "Tests of the payload", "days": 30.0, "basis": E}], "told": "Taken from satellites of the high orbit."},
    "trial": {"name": "A trial of something new", "live": False, "users": "your own team", "steps": [EARLY, {"name": "Tests", "days": 14.0, "basis": E}], "told": "The first days are those of Sentinel-2C, the tests an estimate."},
}

# The way to a licence. The one case with both dates published is that of Swarm in the United States: asked in April, answered in December 2017.
LICENCE = [{"name": "Asked for, examined, answered", "days": 240.0, "basis": E}]
LICENCE_TOLD = ("Eight months are those of Swarm in 2017, the only case with both dates published. Four of its satellites, ten centimetres wide and a quarter as thick, were refused because they could hardly be tracked; "
                "launched all the same, they cost the company 900,000 dollars. How long others wait is not published. Whether a country lets you serve its people is a question of its own: Namibia refused Starlink in March 2026.")
LICENCE_SOURCE = "https://www.arrl.org/news/view/fcc-reaches-900-000-settlement-in-unauthorized-satellite-launch-case"
YEAR = 365.25
FIRST_USE = 7 * YEAR  # ITU: a frequency must be in use within seven years of the first filing, one satellite for 90 days
HALF, ALL = 6 * YEAR, 9 * YEAR  # US: half of a constellation six years after the licence, all after nine
SMALLEST = 0.10  # m: smaller things cannot be followed reliably from the ground
CLEAR = 5.0  # years after its work within which a satellite of a low orbit must be down
