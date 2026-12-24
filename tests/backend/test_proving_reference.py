"""Every calculation of the proving ground against a published case (D-84). A calculation that fails here may not judge an invention."""

from __future__ import annotations

import numpy as np
import pytest
from conftest import needs_data
from cortexa.proving import physics as ph
from cortexa.proving import habitat, plant, power, reference, relay, rover, suit, supply, surroundings
from cortexa.proving.judges import JUDGES
from cortexa.proving.shell import Skin, pass_through
from cortexa.proving.suit_form import SUIT


@pytest.mark.parametrize("case", [c for j in JUDGES.values() for c in j.cases()], ids=lambda c: c.id)
def test_published_cases_are_reproduced(case):
    assert case.agrees, f"{case.name}: published {case.real:.3g} {case.unit}, calculated {case.calculated:.3g}"


def test_what_the_plan_asked_for_is_among_them():
    """Stage 6: the Apollo rover, the decline of Curiosity's power, the oxygen experiment on Perseverance and a real relay at Mars."""
    assert set(JUDGES) == {"suit", "rover", "habitat", "power", "plant", "relay"} and all(j.KIND.id == k and j.cases() for k, j in JUDGES.items())
    ids = {c.id for j in JUDGES.values() for c in j.cases()}
    assert len(ids) == sum(len(j.cases()) for j in JUDGES.values())
    assert {"rover-a15", "rover-a17", "rover-slope", "power-curiosity", "plant-charge", "plant-intake", "plant-runs", "relay-mean", "relay-least"} <= ids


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


MARS = {"gas": "co2", "pressure": 700, "air": 210, "ground": 215, "sky": 140, "wind": 6, "gravity": 3.71}


def test_a_battery_gives_back_only_what_it_received():
    """Nothing is made or lost between the source, the use and the battery, and the battery never goes above full or below empty."""
    t = np.arange(0, 3 * 86400.0, 60.0)
    use = np.where((t % 86400) < 40000, 300.0, 20.0)
    gain = np.where(abs((t % 86400) - 43200) < 15000, 900.0, 0.0)
    c = supply.through_days(surroundings.steady("mars", **MARS), t)
    r = supply.run(t, gain, use, 4000.0, None, c)
    assert r.charge.max() <= 4000 + 1e-6 and r.charge.min() >= -1e-6 and r.empty == float("inf") and r.short == 0
    net = (gain - use) * 60 / 3600
    stored, given = np.diff(r.charge), np.where(net > 0, net * supply.BACK, net)  # charging loses a part
    free = (r.charge[1:] < 3999.9) & (r.charge[:-1] < 3999.9)
    first, second = given[:-1][free], given[1:][free]
    assert np.all((np.abs(stored[free] - first) < 0.01) | (np.abs(stored[free] - second) < 0.01))
    gone = supply.run(t, gain * 0, use, 4000.0, None, c)
    assert gone.charge[-1] == 0 and gone.short == pytest.approx(use.sum() * 60 / 3600 - 4000, rel=0.002)


def test_a_rover_obeys_weight_slope_and_soil():
    v = rover.KIND.begin()
    c = surroundings.steady("mars", **MARS)
    def limit(**k):
        return next(x for x in rover.day(v | k, c).checks if x.id == "slope")
    assert limit(climb=25.0).passes is False and limit(climb=3.0).passes
    assert limit(ground="loose").margin < limit().margin  # the same slope is harder in loose soil
    assert limit(wheel_w=0.15, wheel_d=0.3).margin < limit().margin  # and on small wheels
    tips = next(x for x in rover.day(v | {"high": 3.0, "track": 0.6, "climb": 14.0}, c).checks if x.id == "tipping")
    assert tips.passes is False


def test_an_atomic_battery_fades_and_a_sun_that_is_gone_feeds_nothing():
    c = surroundings.steady("mars", **MARS)
    def last(**k):
        return next(x for x in power.day(power.KIND.begin() | {"battery": 20000.0} | k, c).checks if x.id == "age")
    atomic = {"source": "atomic", "units": 1.0, "day_w": 100.0, "night_w": 60.0, "heater": 0.0}
    assert last(**atomic, years=0.1).margin > last(**atomic, years=14.0).margin
    dark = power.day(power.KIND.begin(), c)  # the steady night: no light at all
    assert next(x for x in dark.checks if x.id == "power").passes is False


def test_no_plant_makes_more_oxygen_than_its_current_and_its_air_allow():
    """Two moles of electrons for each oxygen atom, and never more oxygen than the carbon dioxide that was taken in holds."""
    c = surroundings.steady("mars", **MARS)
    v = plant.KIND.begin()
    one = plant.day(v, c).figures
    most = v["count"] * v["ampere"] / (4 * 96485.33) * 31.998e-3 * 3600 * 1000
    assert one["g_h"] <= most * 1.0001
    assert plant.day(v | {"count": 1000.0}, c).figures["g_h"] < 20 * one["g_h"]  # the pump holds it back, not the cells
    vacuum = plant.day(v | {"body": "moon"}, surroundings.steady("moon", ground=250, sky=3, gravity=1.62))
    assert vacuum.outcome != "within_limits"  # there is no air to take in


def test_a_habitat_needs_what_its_people_need():
    c = surroundings.steady("mars", **MARS)
    v = habitat.KIND.begin()
    def failed(**k):
        return {x.id for x in habitat.day(v | k, c, leave=("power",)).checks if x.passes is False}
    assert not failed()
    assert "oxygen" in failed(people=8.0) and "oxygen" in failed(oxygen_kg=100.0)
    assert "shell" in failed(thick_mm=0.3) and "co2" in failed(co2_kg=1.0) and "mixture" in failed(oxygen_pct=12.0)


def test_a_relay_sees_a_place_only_when_it_is_above_the_horizon():
    v = relay.KIND.begin()
    def of(**k):
        return relay.day(v | k, relay.space(v | k, "Mars", 2.5e11, 590.0)).figures
    pole, equator = of(lat=85.0, passes=20.0), of(lat=0.0, passes=20.0)
    assert pole["mean_mbit"] > 2 * equator["mean_mbit"]  # an orbit over the poles passes there every time
    low = of(tilt=5.0, lat=80.0)  # one near the equator never does
    assert low["mean_mbit"] == 0
