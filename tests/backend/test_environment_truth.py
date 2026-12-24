"""The three worlds against what others measured or published (fixtures/places.json). Nothing here compares Cortexa with itself."""

import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest
from cortexa.environment import lunar, martian

TRUTH = json.loads((Path(__file__).parent.parent / "fixtures" / "places.json").read_text())


@pytest.fixture(scope="module")
def horizons(shared):
    rows = [r[:2] for r in TRUTH["moon_sunlight"]["rows"]]
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(lambda p: shared.environment.horizons.at("moon", *p, here=True), rows))


def seen(horizon, lat: float, lon: float, under_lat: np.ndarray, under_lon: np.ndarray, radius: float, parallax: float = 0.0) -> np.ndarray:
    """The share of a disc that shows over a horizon, when it stands over each of the given places of the Moon."""
    a, o = math.radians(lat), math.radians(lon)
    s = np.stack([np.cos(under_lat) * np.cos(under_lon), np.cos(under_lat) * np.sin(under_lon), np.sin(under_lat)], -1)
    up = np.array([math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)])
    east = np.array([-math.sin(o), math.cos(o), 0.0])
    height = np.degrees(np.arcsin(s @ up)) - parallax
    return horizon.seen(height, np.degrees(np.arctan2(s @ east, s @ np.cross(up, east))), radius)


def test_sunlight_near_the_south_pole_of_the_moon(horizons):
    """The horizon from the laser heights gives the average sunlight that NASA worked out from the same instrument's data."""
    lon, lat = np.meshgrid(np.radians(np.arange(0, 360, 2.0)), np.radians(1.5427 * np.sin(np.radians(np.arange(7.5, 360, 15)))))
    ours = np.array([seen(h, *r[:2], lat, lon, 0.2666).mean() for h, r in zip(horizons, TRUTH["moon_sunlight"]["rows"], strict=True)])
    nasa = np.array([r[2:] for r in TRUTH["moon_sunlight"]["rows"]])
    assert np.abs(ours - nasa[:, 0]).mean() < 0.03
    assert np.corrcoef(ours, nasa[:, 0])[0, 1] > 0.97
    assert ((ours > nasa[:, 1] - 0.05) & (ours < nasa[:, 2] + 0.05)).mean() > 0.9


def test_where_the_earth_is_seen_from_the_south_pole_of_the_moon(horizons):
    lon, lat = np.meshgrid(np.radians(7.9 * np.sin(np.linspace(0, 2 * np.pi, 48, endpoint=False))),
                           np.radians(6.68 * np.sin(np.linspace(0, 2 * np.pi, 48, endpoint=False) + 0.3)))
    # NASA counts the Earth as seen while any part of it shows
    ours = np.array([(seen(h, *r[:2], lat, lon, 0.95, 0.26) > 0.001).mean() for h, r in zip(horizons, TRUTH["moon_earth_seen"]["rows"], strict=True)])
    nasa = np.array([r[2] for r in TRUTH["moon_earth_seen"]["rows"]])
    assert np.abs(ours - nasa).mean() < 0.05


def test_permanent_shadow(shared):
    dark = {"Shackleton": (-89.67, 129.8), "Shoemaker": (-88.1, 45.0), "Faustini": (-87.2, 84.0), "Haworth": (-87.4, -5.0)}
    for name, place in dark.items():
        assert shared.environment.shadow.at(*place), name
    for place in ((-89.45, -137.3), (0.67, 23.47), (20.19, 30.77)):
        assert not shared.environment.shadow.at(*place)


def test_ground_temperature_of_the_moon():
    truth = TRUTH["moon_equator"]
    phase = np.arange(lunar.STEPS) / lunar.STEPS * 360
    height = np.degrees(np.arcsin(np.cos(np.radians(phase))))  # step 0 is noon
    t = lunar.temperatures(lunar.sunlight(height, np.where(height > 0, 1.0, 0.0), 1.0)).surface
    assert t.max() == pytest.approx(truth["noon"], abs=8)
    assert t[lunar.STEPS // 2] == pytest.approx(truth["midnight"], abs=8)
    assert t.min() == pytest.approx(truth["before_sunrise"], abs=5)


def test_weather_of_mars_against_curiosity(shared):
    truth, climate = TRUTH["curiosity"], shared.environment.mars
    rows = np.array(truth["rows"])
    ours = []
    for ls in rows[:, 0]:
        s = climate.sol(truth["latitude"], truth["longitude"], truth["height"], ls)
        ours.append([s.pressure.mean(), s.air.min() - 273.15, s.air.max() - 273.15, s.ground.min() - 273.15, s.ground.max() - 273.15])
    off = np.array(ours) - rows[:, 1:]
    assert np.abs(off[:, 0] / rows[:, 1]).max() < 0.07  # what the report promises for pressure
    assert np.sqrt((off[:, 1:] ** 2).mean(0)) == pytest.approx([5, 9, 2, 7], abs=2)  # what it states as typical errors
    assert np.corrcoef(ours, rows[:, 1:], rowvar=False)[0, 5] > 0.95  # the same course of pressure through the year


def test_weather_of_mars_at_viking_1(shared):
    v, climate = TRUTH["viking_1"], shared.environment.mars
    days = [climate.sol(v["latitude"], v["longitude"], v["height"], ls) for ls in range(0, 360, 30)]
    pressure = np.array([d.pressure.mean() for d in days])
    assert pressure.min() == pytest.approx(v["pressure"][0], rel=0.08) and pressure.max() == pytest.approx(v["pressure"][1], rel=0.05)
    summer = days[4]  # both landers' first months
    assert summer.air.min() == pytest.approx(v["air"][0], abs=13) and summer.air.max() == pytest.approx(v["air"][1], abs=13)  # the report states 13


def test_sunlight_through_the_dust_of_mars():
    """With the dust properties that were assumed when the table was made (Pollack), the calculation gives the table."""
    hour, lat = np.radians(np.arange(-180, 180, 0.5)), math.radians(22.3)
    for ls, dust, everything, straight in TRUTH["mars_sunlight"]["rows"]:
        tilt = math.radians(martian.tilt(ls))
        level = np.clip(math.sin(lat) * math.sin(tilt) + math.cos(lat) * math.cos(tilt) * np.cos(hour), 0, 1)
        share, beam = martian.through_dust(dust, level, 0.1, (0.86, 0.79))
        above = martian.SUN / martian.distance(ls) ** 2 * level * 24
        assert (above * share).mean() == pytest.approx(everything, rel=0.03 if dust < 2 else 0.08), (ls, dust)
        assert (above * beam).mean() == pytest.approx(straight, rel=0.07, abs=30), (ls, dust)


def test_no_place_on_mars_is_hotter_or_colder_than_any_known(shared):
    low, high = TRUTH["mars_extremes"]["kelvin"]
    for lat in (-85, -60, -40, -20, 0, 20, 40, 60, 85):
        for ls in (0, 90, 180, 251, 300):
            s = shared.environment.mars.sol(lat, 30, shared.environment.mars.field_height(lat, 30), ls)
            assert low - 6 < s.ground.min() and s.ground.max() < high + 6, (lat, ls, s.ground.min(), s.ground.max())


def test_frost_lies_on_the_poles_of_mars_in_winter_only(shared):
    climate = shared.environment.mars
    south = climate.sol(-80, 0, climate.field_height(-80, 0), 90)
    assert south.frost and south.ground.max() < 155  # carbon dioxide snow through the whole polar night
    assert not climate.sol(-80, 0, climate.field_height(-80, 0), 330).frost
    assert not climate.sol(0, 0, climate.field_height(0, 0), 90).frost


def test_summits_stand_at_their_surveyed_height(shared):
    for name, lat, lon, height in TRUTH["summits"]["rows"]:
        found = shared.environment.summit(lat, lon)
        assert found and found[0] == name and found[1] == pytest.approx(height, abs=2)
    assert shared.environment.summit(28.0, 86.9) is None


def test_figures_taken_from_papers():
    """Read in the papers on 24 December 2026."""
    assert (martian.RADIATION["absorbed_mgy_day"], martian.RADIATION["dose_equivalent_msv_day"]) == (0.210, 0.64)  # Hassler and others 2014
    assert (lunar.RADIATION["dose_equivalent_usv_h"], lunar.RADIATION["absorbed_ugy_h"]) == (57.1, 13.2)  # Zhang and others 2020
    assert [x["average"] for x in lunar.SOIL["layers"]] == [[0.52, 42], [0.90, 46], [3.0, 54], [1.6, 49]]  # Lunar Sourcebook, table 9.12


def test_packing_a_table_loses_nothing(tmp_path):
    from cortexa.environment import packed

    rng = np.random.default_rng(1)
    a = {"wide": rng.integers(0, 256, (3, 7, 9), dtype=np.uint8), "signed": rng.integers(-128, 128, (5, 4), dtype=np.int8), "flat": np.arange(5, dtype=np.float32)}
    packed.save(tmp_path / "t.xz", a)
    b = packed.load(tmp_path / "t.xz")
    assert a.keys() == b.keys()
    assert all(np.array_equal(a[k], b[k]) and a[k].dtype == b[k].dtype for k in a)
