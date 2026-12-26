"""The nearly rectilinear halo orbit at the Moon, against NASA's reference orbit and NASA's studies of the ways to it."""

from __future__ import annotations

import copy

import numpy as np
import pytest

from cortexa.astro import frozen
from cortexa.flight import halo
from cortexa.flight.sky import Sky
from tests.backend.test_voyage import astro, fly, rocket, unbroken  # noqa: F401

DAY = 86400.0
ORION = [{"name": "Service module", "dry_kg": 6185, "propellant_kg": 8602, "thrust_n": 26700, "isp_s": 316}, {"name": "Crew module", "dry_kg": 9300, "shell": "capsule", "diameter_m": 5.02}]
RIM = {"world": "moon", "latitude": -89.45, "longitude": 222.7, "height": 0}


def test_the_orbit_is_that_of_nasa(astro):  # noqa: F811
    """White paper of 2019 on the reference orbit: mean period 6.562 days; low points 3,196 to 3,557 km from the middle of the Moon, on average 3,366. The file itself has high points between
    70,000 and 71,860 km, on average 71,100."""
    sky = Sky(astro, astro.et(frozen.ARRANGEMENT), 75 * DAY)
    h = halo.ride(sky, 3 * DAY, 9)
    assert h.jump < 1.0 and h.period / DAY == pytest.approx(6.562, abs=0.03)
    low, high = np.array([r for _, r in h.low]) / 1000, np.array([r for _, r in h.high]) / 1000
    assert low.mean() == pytest.approx(3366, rel=0.05) and low.min() > 2700 and low.max() < 4100
    assert high.mean() == pytest.approx(71100, rel=0.01)


def cost(f: dict, *names: str) -> float:
    return sum(x["speed_ms"] for x in f["ledger"] if x["what"] in names)


def test_orion_there_and_home(astro):  # noqa: F811
    """Whitley and Martinez, NASA 2016: 178 and 250 m/s on the way there, 222 and 190 on the way home."""
    f = fly(astro, rocket=rocket("sls-block-1"), craft=copy.deepcopy(ORION), orbit={"height_km": 200}, steps=[{"do": "halo", "days": 4.5}, {"do": "rest", "hours": 24}, {"do": "home", "days": 4.5}])
    assert f["ok"], f["why"]
    unbroken(astro, f)
    assert cost(f, "Burn at the low pass of the Moon", "Entering the halo orbit") == pytest.approx(428, rel=0.15)
    assert cost(f, "Leaving the halo orbit", "Leaving the Moon for the Earth") == pytest.approx(412, rel=0.15)
    assert f["events"][-1]["kind"] in ("landed", "touchdown") or "reaches the water" in f["events"][-1]["what"]


def test_down_to_the_rim_and_up_again(astro):  # noqa: F811
    """NASA counts 730 to 740 m/s from the orbit into a low one, and 740 to 850 back."""
    craft = [{"name": "Tug", "dry_kg": 1000, "propellant_kg": 4000, "thrust_n": 26700, "isp_s": 316}, {"name": "Lander", "dry_kg": 2500, "propellant_kg": 17000, "thrust_n": 60000, "isp_s": 450, "look": "lander"}]
    f = fly(astro, rocket=rocket("sls-block-1"), craft=craft, orbit={"height_km": 200},
            steps=[{"do": "halo", "days": 4.5}, {"do": "split", "parts": ["Lander"], "keep": "Orion"}, {"do": "lower", "height_km": 100, "site": RIM}, {"do": "land", "site": RIM}, {"do": "rest", "hours": 156}, {"do": "up", "to": "Orion"}])
    assert f["ok"], f["why"]
    unbroken(astro, f)
    down = cost(f, "Leaving the halo orbit", "Braking into orbit around the Moon") + next(x["speed_ms"] for x in f["ledger"] if x["what"] == "Rounding off the orbit")
    assert down == pytest.approx(735, rel=0.1)
    assert 700 < f["ledger"][-5]["speed_ms"] + f["ledger"][-4]["speed_ms"] < 880
    assert f["left"][""]["halo"] and f["marks"]["docking"][0]["found"]["closing"] >= 0.05
