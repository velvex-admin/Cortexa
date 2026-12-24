"""Every calculation of the proving ground against a published case (D-84). A calculation that fails here may not judge an invention."""

from __future__ import annotations

import numpy as np
import pytest
from conftest import needs_data
from cortexa.proving import physics as ph
from cortexa.proving import reference, suit, surroundings
from cortexa.proving.kinds import SUIT
from cortexa.proving.shell import Skin, pass_through


@pytest.mark.parametrize("case", reference.cases(), ids=lambda c: c.id)
def test_published_cases_are_reproduced(case):
    assert case.agrees, f"{case.name}: published {case.real:.3g} {case.unit}, calculated {case.calculated:.3g}"


def test_each_apollo_excursion_by_itself():
    """No single excursion may be far off, or the average would hide a fault."""
    for name, o2, o2_calc, water, water_calc in reference.consumed():
        assert -0.21 < o2_calc / o2 - 1 < 0.05, name
        assert -0.17 < water_calc / water - 1 < 0.05, name


@needs_data
def test_heat_that_entered_the_apollo_suits(shared):
    """The calculated heat follows NASA's figures through six excursions, but lies about 50 W lower. Both facts are stated on the screen."""
    env = shared.environment

    def course(lat, lon, utc):
        return surroundings.on_moon(env, lat, lon, env.astro.et(utc), horizon=env.horizons.at("moon", lat, lon, here=True), gravity=1.62)

    rows = reference.moon_heat(course)
    mean, scatter = reference.spread(rows)
    assert -65 < mean < -30 and scatter < 16
    for walks in (rows[:3], rows[3:]):  # it rises with the Sun, as NASA's does
        assert walks[0][2] < walks[1][2] < walks[2][2]
    assert "about 50 W less" in " ".join(suit.LIMITS)


def test_heat_balance_of_the_wall_closes():
    """With nothing passing through, the outside must settle where it gives off exactly what it takes up."""
    skin = Skin(3.0, {"vacuum": 1e-9, "mars": 1e-9, "air": 1e-9}, 0.01, 0.3, 0.8)
    c = surroundings.steady("space", ground=250.0, sky=100.0, beam=500.0, sun=0.0, gravity=1.62)
    out = pass_through(skin, c)
    lit = (0.3 * 500 * 2 / np.pi + 0.8 * (0.5 * 0.95 * ph.SIGMA * 250**4 + 0.5 * ph.SIGMA * 100**4)) / (0.8 * ph.SIGMA)
    assert out.lit[0] == pytest.approx(lit**0.25, abs=0.05) and abs(out.heat[0]) < 0.01


def test_a_warmer_colder_or_windier_day_changes_the_heat_the_right_way():
    skin = Skin(3.6, suit.INSULATIONS["fibre"], 0.01, 0.2, 0.84)
    def heat(**k):
        return float(pass_through(skin, surroundings.steady("m", **{"gas": "co2", "pressure": 700, "air": 220, "ground": 230, "sky": 140, "wind": 4, "gravity": 3.71} | k)).heat.mean())
    base = heat()
    assert heat(wind=15) < base and heat(air=200, ground=200) < base and heat(beam=400, sun=20) > base and heat(pressure=70) > base


def values(**k):
    return SUIT.begin() | {"strength": 294.0} | k


def test_heat_and_mass_are_conserved_over_a_day():
    """What the water carries off must equal what arises, and the oxygen used must match the work done."""
    c = surroundings.steady("vacuum", ground=293.15, gravity=1.62)
    v = values(scrubber="swing", water=20.0, work="own", work_w=300.0)
    d = suit.day(v, c)
    heat = (300 + 48 + d.figures["wall"]) * v["hours"] * 3600
    assert d.figures["water"] * ph.evaporation(273.15) == pytest.approx(heat, rel=0.01)
    assert d.figures["oxygen"] == pytest.approx(300 * 8 * 3600 / 14.7e6 + 0.0098 * 8, rel=0.03)


def test_nothing_makes_oxygen_for_free():
    """A device that promises more oxygen than its power allows is refused by the laws of nature, not by a rule."""
    c = surroundings.steady("m", gas="co2", pressure=700, air=220, ground=230, sky=140, wind=4, gravity=3.71)
    d = suit.day(values(maker="plasma", maker_rate=90.0, maker_power=10.0), c)
    maker = next(k for k in d.checks if k.id == "maker")
    assert maker.passes is False and "442 W" in maker.text
    unknown = suit.day(values(maker="plasma"), c)
    assert unknown.outcome == "insufficient_data" and "oxygen it makes" in unknown.summary
    # where there is no carbon dioxide outside, the wearer's own breath is all there is
    space = suit.day(values(maker="lithium", maker_rate=500.0, maker_power=3000.0), surroundings.steady("v", ground=290, gravity=1.62))
    assert space.figures["oxygen"] > 0.05


def test_what_works_in_a_vacuum_fails_on_mars():
    """NASA's findings of 2026: sublimator, vacuum beds and foil do not work there."""
    mars = surroundings.steady("m", gas="co2", pressure=700, air=210, ground=205, sky=140, wind=6, gravity=3.71)
    moon = surroundings.steady("v", ground=290, sky=3, beam=900, sun=20, gravity=1.62)
    def failed(c, **k):
        return {x.id for x in suit.day(values(water=8.0, oxygen=1.2, **k), c).checks if x.passes is False}
    assert "heat" in failed(mars, cooler="sublimator") and "heat" not in failed(moon, cooler="sublimator")
    assert "co2" in failed(mars, scrubber="swing") and "co2" not in failed(moon, scrubber="swing")
    assert "heat" in failed(mars, insulation="foil") and "heat" not in failed(moon, insulation="foil")
    assert "heat" not in failed(mars, insulation="aerogel", thickness=12.7, heater=100.0)
