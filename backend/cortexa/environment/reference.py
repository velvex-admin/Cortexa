"""The three worlds against what others measured or published (places.json). Nothing here compares Cortexa with itself (D-82, D-90)."""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.core.cases import Case
from cortexa.environment import lunar, martian

TRUTH: dict[str, Any] = json.loads((Path(__file__).parent / "places.json").read_text())


def seen(horizon: Any, lat: float, lon: float, under_lat: np.ndarray, under_lon: np.ndarray, radius: float, parallax: float = 0.0) -> np.ndarray:
    """The share of a disc that shows over a horizon, when it stands over each of the given places of the Moon."""
    a, o = math.radians(lat), math.radians(lon)
    s = np.stack([np.cos(under_lat) * np.cos(under_lon), np.cos(under_lat) * np.sin(under_lon), np.sin(under_lat)], -1)
    up = np.array([math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)])
    east = np.array([-math.sin(o), math.cos(o), 0.0])
    height = np.degrees(np.arcsin(s @ up)) - parallax
    return horizon.seen(height, np.degrees(np.arctan2(s @ east, s @ np.cross(up, east))), radius)


def sunlight(horizons: list[Any]) -> tuple[np.ndarray, np.ndarray]:
    """Average share of the Sun that is seen from places near the lunar south pole: calculated, and by NASA (with its smallest and largest neighbour)."""
    rows = TRUTH["moon_sunlight"]["rows"]
    lon, lat = np.meshgrid(np.radians(np.arange(0, 360, 2.0)), np.radians(1.5427 * np.sin(np.radians(np.arange(7.5, 360, 15)))))
    return np.array([seen(h, *r[:2], lat, lon, 0.2666).mean() for h, r in zip(horizons, rows, strict=True)]), np.array([r[2:] for r in rows])


def earth(horizons: list[Any]) -> tuple[np.ndarray, np.ndarray]:
    """The same for the Earth, which NASA counts as seen while any part of it shows."""
    rows = TRUTH["moon_earth_seen"]["rows"]
    lon, lat = np.meshgrid(np.radians(7.9 * np.sin(np.linspace(0, 2 * np.pi, 48, endpoint=False))),
                           np.radians(6.68 * np.sin(np.linspace(0, 2 * np.pi, 48, endpoint=False) + 0.3)))
    return np.array([(seen(h, *r[:2], lat, lon, 0.95, 0.26) > 0.001).mean() for h, r in zip(horizons, rows, strict=True)]), np.array([r[2:] for r in rows])


def equator() -> np.ndarray:
    """Temperature of the ground at the lunar equator through a lunar day from noon on, K."""
    phase = np.arange(lunar.STEPS) / lunar.STEPS * 360
    height = np.degrees(np.arcsin(np.cos(np.radians(phase))))
    return lunar.temperatures(lunar.sunlight(height, np.where(height > 0, 1.0, 0.0), 1.0)).surface


def gale(climate: martian.MarsClimate) -> tuple[np.ndarray, np.ndarray]:
    """Twelve seasons at the place of Curiosity: pressure (Pa), air lowest and highest, ground lowest and highest (°C), calculated and measured."""
    truth = TRUTH["curiosity"]
    out = []
    for ls in (r[0] for r in truth["rows"]):
        s = climate.sol(truth["latitude"], truth["longitude"], truth["height"], ls)
        out.append([s.pressure.mean(), s.air.min() - 273.15, s.air.max() - 273.15, s.ground.min() - 273.15, s.ground.max() - 273.15])
    return np.array(out), np.array(truth["rows"])[:, 1:]


def dusty() -> list[tuple[float, float, float, float, float, float]]:
    """Season, dust, and watt-hours on level ground at Viking 1: all light and the part straight from the Sun, calculated and in NASA's table."""
    hour, lat = np.radians(np.arange(-180, 180, 0.5)), math.radians(22.3)
    out = []
    for ls, dust, everything, straight in TRUTH["mars_sunlight"]["rows"]:
        tilt = math.radians(martian.tilt(ls))
        level = np.clip(math.sin(lat) * math.sin(tilt) + math.cos(lat) * math.cos(tilt) * np.cos(hour), 0, 1)
        share, beam = martian.through_dust(dust, level, 0.1, (0.86, 0.79))  # the dust that the table assumes (Pollack)
        above = martian.SUN / martian.distance(ls) ** 2 * level * 24
        out.append((ls, dust, float((above * share).mean()), float((above * beam).mean()), everything, straight))
    return out


def cases(env: Any, tick: Callable[[float, str], None] = lambda _a, _b: None) -> list[Case]:
    """Every comparison that the program shows. `env`: the surroundings of this computer."""
    out: list[Case] = []
    note = "NASA's value is itself calculated, from the same laser heights and 18.6 years of positions of the Sun."
    rows = TRUTH["moon_sunlight"]["rows"]
    tick(0.0, "Sunlight at the south pole of the Moon")
    horizons = [env.horizons.at("moon", *r[:2], here=True) for r in rows]
    (ours, nasa), (mine, theirs) = sunlight(horizons), earth(horizons)
    source = TRUTH["moon_sunlight"]["source"].split(",")[0]
    sharp = " On ridges the light changes from one step of the map (240 m) to the next: beside Shackleton NASA's own values run from 50 to 93 % within nine neighbouring steps."
    for id, name, x, y, usual, most in (("sun", "the Sun is seen", ours, nasa, 3, 15), ("earth", "the Earth is seen", mine, theirs, 5, 20)):
        off = np.abs(x - y[:, 0]) * 100
        k = int(np.argmax(off))
        out += [Case(f"moon-{id}-all", "Light on the Moon", f"Average difference in the share of the time that {name}, {len(rows)} places near the south pole", 0.0, float(off.mean()), "%", usual, source, note),
                Case(f"moon-{id}-worst", "Light on the Moon", f"Share of the time that {name}, the place of {len(rows)} that agrees least ({abs(rows[k][0]):.2f}° south)", float(y[k, 0]) * 100, float(x[k]) * 100, "%", most, source, note + sharp)]
    tick(0.6, "Temperature of the ground of the Moon")
    t, truth = equator(), TRUTH["moon_equator"]
    diviner = "Diviner on Lunar Reconnaissance Orbiter (Vasavada and others 2012, quoted by Hayne and others 2017)"
    out += [Case("moon-noon", "Ground of the Moon", "Temperature at the equator at noon", truth["noon"], float(t.max()), "K", 8, diviner),
            Case("moon-midnight", "Ground of the Moon", "Temperature at the equator at midnight", truth["midnight"], float(t[lunar.STEPS // 2]), "K", 8, diviner),
            Case("moon-morning", "Ground of the Moon", "Temperature at the equator just before sunrise", truth["before_sunrise"], float(t.min()), "K", 5, diviner)]
    tick(0.7, "Weather of Mars")
    ours, real = gale(env.mars)
    seasons = [r[0] for r in TRUTH["curiosity"]["rows"]]
    names = (("pressure", "Pressure of the air", "Pa", 0.0), ("air-low", "Air, coldest of the day", "°C", 9), ("air-high", "Air, warmest of the day", "°C", 16),
             ("ground-low", "Ground, coldest of the day", "°C", 6), ("ground-high", "Ground, warmest of the day", "°C", 14))
    for k, (id, name, unit, allowed) in enumerate(names):
        off = np.abs(ours[:, k] - real[:, k])
        worst = int(np.argmax(off / real[:, k] if k == 0 else off))
        out.append(Case(f"mars-{id}", "Weather of Mars", f"{name} at the place of Curiosity, the season of twelve that agrees least (solar longitude {seasons[worst]}°)", float(real[worst, k]), float(ours[worst, k]),
                        unit, allowed or 0.07 * float(real[worst, k]), "Rover Environmental Monitoring Station of Curiosity, sols 10 to 2000", f"The average difference over the twelve seasons is {float(off.mean()):.0f} {unit}."))
    v = TRUTH["viking_1"]
    days = [env.mars.sol(v["latitude"], v["longitude"], v["height"], ls) for ls in range(0, 360, 30)]
    pressure = np.array([d.pressure.mean() for d in days])
    viking = "NASA NSSDC, Mars fact sheet"
    out += [Case("viking-pressure-low", "Weather of Mars", "Lowest pressure of the year at Viking 1", v["pressure"][0], float(pressure.min()), "Pa", 55, viking),
            Case("viking-pressure-high", "Weather of Mars", "Highest pressure of the year at Viking 1", v["pressure"][1], float(pressure.max()), "Pa", 45, viking),
            Case("viking-air-low", "Weather of Mars", "Coldest air of a summer day at Viking 1", v["air"][0], float(days[4].air.min()), "K", 13, viking),
            Case("viking-air-high", "Weather of Mars", "Warmest air of a summer day at Viking 1", v["air"][1], float(days[4].air.max()), "K", 13, viking)]
    for ls, dust, all_, straight, table, direct in (min(dusty(), key=lambda x: x[1]), max(dusty(), key=lambda x: x[1])):
        when = f"at optical depth {dust:g} (solar longitude {ls:g}°)"
        out += [Case(f"dust-{dust:g}-all", "Sunlight on Mars", f"Sunlight of a day on level ground {when}", table, all_, "Wh/m²", (0.03 if dust < 2 else 0.08) * table, "Appelbaum and Flood 1989, NASA TM-102299",
                     "With the dust that the table assumes. NASA's table is itself calculated."),
                Case(f"dust-{dust:g}-straight", "Sunlight on Mars", f"The part of it straight from the Sun {when}", direct, straight, "Wh/m²", max(0.07 * direct, 30.0), "Appelbaum and Flood 1989, NASA TM-102299")]
    tick(1.0, "The worlds are compared")
    return out
