"""Real flights that the flight core must reproduce before its results may be shown (D-83, D-84).

Every number marked as real was read in the document named beside it. Each case says how far the two may differ. The same list is
run by the tests and shown on the screen. Nothing here was used to fit the calculation, except where a note says so.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.cases import Case
from cortexa.flight import coast, decay, recover
from cortexa.flight.ascent import SPIN, Goal, Pad, Problem, climb, gentle, refine, tell
from cortexa.flight.gravity import field
from cortexa.flight.landing import Chute, Drop, Gate, Rockets, Shell, brake, layers, look, settle, sides, steer
from cortexa.flight.sky import Sky
from cortexa.flight.vehicle import G0, Stage, Vehicle, from_register
from cortexa.industry.craft import parts
from cortexa.industry.register import register

FT, LB, LBF, NMI = 0.3048, 0.45359237, 4.4482216, 1852.0

A2 = "NASA, flight path file art002_rec_260402_260410_jsc_bet_revf"
A11 = "Apollo 11 Mission Report, MSC-00171"
A11_PLAN = "NASA TN D-6846, table I"
A11_COEFFICIENTS = "NASA TN D-6725, table I"
A11_CHUTES = "NASA TN D-7437"
AS510 = "Saturn V flight evaluation report AS-510, MPR-SAT-FE-71-2"
M20 = "Way and others, Mars 2020 entry, descent and landing performance (NTRS 20210024320), tables 4 to 8"
M20_SLIDE = "NASA, Mars 2020 landing summary (NTRS 20210024612)"


# -- Artemis II round the Moon, April 2026 -------------------------------------------------------------------------------------------

A2_START = np.array([-122036170.4655, -317004722.7192, -173657408.5562, -59.7241, -529.3414, -286.7])  # 6 April 2026, 05:00 UTC, J2000 from the Earth
A2_ET = 828723669.185656
A2_LATER = {10: (-124816418.0, -334477076.3, -183185005.8), 20: (-133742236.5, -341026507.4, -187985344.5),
            30: (-128481592.9, -325975992.8, -182365860.4), 40: (-117894287.3, -309674112.8, -175648090.4)}


def artemis(astro: Astronomy) -> list[Case]:
    """Forty hours without a burn, from the measured state on. The Moon's lumps, the Sun, and light pressure are in it."""
    seconds = 40 * 3600.0
    sky = Sky(astro, A2_ET, seconds)
    legs = coast.fly(sky, "earth", A2_START, 0, seconds, craft=coast.Craft(26000.0, 80.0))

    def least(world: str, a: float, b: float, sign: float) -> tuple[float, float]:
        f: Callable[[float], float] = lambda t: sign * float(np.linalg.norm(coast.about(sky, legs, world, t)[:3]))  # noqa: E731
        g = (math.sqrt(5) - 1) / 2
        while b - a > 0.01:
            c, d = b - g * (b - a), a + g * (b - a)
            a, b = (a, d) if f(c) < f(d) else (c, b)
        return (a + b) / 2, sign * f((a + b) / 2)

    near_t, near = least("moon", 60000, 70000, 1)
    _, far = least("earth", 60000, 70000, -1)
    off = [float(np.linalg.norm(coast.about(sky, legs, "earth", h * 3600.0)[:3] - np.array(p))) / 1000 for h, p in A2_LATER.items()]
    note = "The flight begins with the measured state of 6 April 2026, 05:00 UTC. Vents and small burns of the ship are not known here."
    return [
        Case("a2-closest", "Artemis II", "Height above the Moon at the closest point", 8282.374 - 1737.4, near / 1000 - 1737.4, "km", 10, A2, note),
        Case("a2-when", "Artemis II", "Seconds after the start until the closest point", 64848.7, near_t, "s", 10, A2),
        Case("a2-farthest", "Artemis II", "Greatest distance from the centre of the Earth", 413145.451, far / 1000, "km", 20, A2),
        Case("a2-40h", "Artemis II", "Distance from the measured place after 40 hours, 1.1 million km later", 0.0, off[-1], "km", 40, A2, note),
    ]


# -- Apollo 11: up from the Moon, down to it, and home ------------------------------------------------------------------------------------

def lunar_ascent() -> list[Case]:
    prop = 2500.0
    m0, end = 10776.6 * LB, 5928.6 * LB
    v = Vehicle("Apollo 11 ascent stage", (Stage("Ascent stage", 100.0, prop, 3451.5 * LBF, 309.1, role="core", throttle=1),), m0 - prop - 100.0, 4.0, most_g=9)
    pad = Pad("moon", 0.674, 23.473, -1930.0)
    ground = 1737400.0 - 1930.0
    goal = Goal(ground + 60300 * FT - 1737400.0, 1.0, apoapsis=ground + 47.3 * NMI - 1737400.0)
    c = climb(v, pad, goal, again=False)
    return [
        Case("a11-up-mass", "Apollo 11, ascent from the Moon", "Mass on reaching orbit", end, c.mass, "kg", 0.015 * end, A11 + ", tables 7-V and A-I",
             "The calculated climb burns 4 s longer than the flown one."),
        Case("a11-up-time", "Apollo 11, ascent from the Moon", "Seconds the engine burns", 434.9, c.end, "s", 8, A11),
    ]


def lunar_descent() -> list[Case]:
    site = Pad("moon", 0.65, 23.5, 937.05 * NMI - 1737400)
    big = float(np.linalg.norm(site.place))
    up = site.place / big
    ahead = -sides(site.place)[1]

    def orbit(a: np.ndarray) -> np.ndarray:
        a = np.atleast_1d(a)
        c, s = np.cos(a), np.sin(a)
        u, w = up[:, None] * c - ahead[:, None] * s, ahead[:, None] * c + up[:, None] * s
        p = u * (big + 48814 * FT)
        turn = np.array([[0.0], [0.0], [SPIN["moon"]]])
        return np.concatenate([p, 5560 * FT * w - 4 * FT * u - np.cross(turn, p, axis=0)])

    mass = 33401.6 * LB
    engine = Rockets(9800 * LBF, 297.5, least=0.1 * 10500 / 9800, band=(0.57 * 10500 / 9800, 1.0))
    _, o, angle, first = brake("moon", site, orbit, mass, engine)
    down = {k: t for k, t in o["marks"]}
    return [
        Case("a11-down-speed", "Apollo 11, landing on the Moon", "Speed change of the whole descent", 6775 * FT, float(o["gained"][0]), "m/s", 40, A11_PLAN,
             "Compared with the plan. The flight itself hovered 42 seconds longer to find a clear place."),
        Case("a11-down-range", "Apollo 11, landing on the Moon", "Distance from the landing place at which braking begins", 260 * NMI / 1000, angle * big / 1000, "km", 15, A11_PLAN),
        Case("a11-down-throttle", "Apollo 11, landing on the Moon", "Seconds until the engine is throttled down", 386, down.get("The engine is throttled down", 0.0), "s", 10, A11),
        Case("a11-down-gate", "Apollo 11, landing on the Moon", "Seconds until the high gate, 2.3 km above the ground", 506, first, "s", 10, A11_PLAN),
        Case("a11-down-time", "Apollo 11, landing on the Moon", "Seconds from braking to the ground", 714, float(o["seconds"][0]), "s", 15, A11_PLAN),
    ]


APOLLO_AIR = (  # Mach, lift, drag: the trimmed command module of Apollo 11
    (0.4, 0.24465, 0.85300), (0.7, 0.26325, 0.98542), (0.9, 0.32074, 1.10652), (1.1, 0.49373, 1.1697), (1.2, 0.47853, 1.1560), (1.35, 0.56282, 1.2788),
    (1.65, 0.55002, 1.2657), (2.0, 0.53247, 1.2721), (2.4, 0.50740, 1.2412), (3.0, 0.47883, 1.2167), (4.0, 0.44147, 1.2148), (10.0, 0.42856, 1.2246), (29.5, 0.38773, 1.2891))
CAPSULE = Shell(154 * 0.0254, tuple((m, d) for m, _, d in APOLLO_AIR), tuple((m, c / d) for m, c, d in APOLLO_AIR), 4.694, A11_COEFFICIENTS)


def round_chute(name: str, feet: float, drag_area: float, count: int, height: float, opens: float) -> Chute:
    share = drag_area / (math.pi * feet**2 / 4)
    return Chute(name, feet * FT, ((0, share), (1, share)), count, height=height, opens=opens)


APOLLO_CHUTES = (round_chute("Drogue parachutes", 16.5, 114, 2, 24000 * FT, 1.0), round_chute("Main parachutes", 83.5, 4200, 3, 10500 * FT, 8.0))


def homecoming() -> list[Case]:
    """Apollo 11 from 122 km above the Pacific to the water, with the real figures of its capsule, steered to the real landing place."""
    r = Pad("earth", -3.19, 171.96, 400000 * FT).place
    up = Pad("earth", -3.19, 171.96, 0).up
    _, east, north = sides(r)
    v, down, way = 36194.4 * FT, math.radians(-6.48), math.radians(50.18)
    fast = v * (math.sin(down) * up + math.cos(down) * (math.sin(way) * east + math.cos(way) * north)) - np.cross([0, 0, SPIN["earth"]], r)
    site = Pad("earth", 13.30, -169.15, 0.0)
    f, _, _ = steer("earth", np.concatenate([r, fast]), 12095.5 * LB, CAPSULE, APOLLO_CHUTES, (), need(layers("earth")), site, stop=0.0, first=1.0, hold=True)
    a = np.array(f.rows)
    drogue = next(e["at"] for e in f.events if e["kind"] == "chute")
    note = "The way was flown by the computer of Apollo with its own rules; Cortexa steers by simpler ones, so the times along the way differ by about a minute."
    return [
        Case("a11-home-load", "Apollo 11, return to the Earth", "Greatest load", 6.51, float(a[:, 4].max()), "g", 0.4, A11 + ", table 7-VII"),
        Case("a11-home-drogue", "Apollo 11, return to the Earth", "Seconds until the first parachutes", 541, drogue, "s", 90, A11 + ", table 7-VII", note),
        Case("a11-home-water", "Apollo 11, return to the Earth", "Speed at the water under three parachutes", 32 * FT, float(a[-1, 2]), "m/s", 1.3, A11_CHUTES + ", figure 2",
             "The published speed is a round design value for the heaviest capsule."),
    ]


# -- Saturn V ---------------------------------------------------------------------------------------------------------------------------------

def saturn() -> list[Case]:
    """Apollo 15's rocket with the masses, thrusts and times its evaluation report gives. Only the way is Cortexa's own."""
    f1 = 2068461 / (135.66 + 0.8 * 23.6)
    a1, a2, thrust = f1 * 135.66, f1 * 0.8 * 23.6, f1 * 304 * G0
    sea = thrust - f1 / 12953 * 33.63e6
    b1 = 1250.1 * 294.66
    b2 = 445843 - b1
    stages = (Stage("S-IC on five engines", 0, a1, thrust, 304, thrust - sea, role="core", pause=0.0, throttle=1),
              Stage("S-IC on four engines", 157028 + 615 + 4023, a2, thrust * 0.8, 304, (thrust - sea) * 0.8, role="core", pause=4.5, throttle=1),
              Stage("S-II on five engines", 0, b1, 1250.1 * 424.4 * G0, 424.4, pause=0, throttle=1),
              Stage("S-II on four engines", 216748 - 171308, b2, b2 / 89.5 * 427 * G0, 427, pause=6.6, throttle=1),
              Stage("S-IVB", 11430, 107000, 902.8e3, 427.6, throttle=1))
    v = Vehicle("Saturn V AS-510", stages, 171308 - 11430 - 107000, 10.06, 4131 + 3504 + 63, most_g=9)
    p = Problem(v, Pad("earth", 28.608, -80.604, 5), Goal(172.6e3, 29.68), fairing_at=194.0, again=False)
    c = tell(p, refine(p, p.begin())[0], 0)
    return [
        Case("sv-mass", "Saturn V AS-510 (Apollo 15)", "Mass on reaching the parking orbit", 140976, c.mass, "kg", 2100, AS510),
        Case("sv-time", "Saturn V AS-510 (Apollo 15)", "Seconds from lift-off to orbit", 694.67, c.end, "s", 10, AS510),
        Case("sv-air", "Saturn V AS-510 (Apollo 15)", "Greatest pressure of the air stream", 36.8, c.peak_q / 1000, "kPa", 4, AS510),
        Case("sv-load", "Saturn V AS-510 (Apollo 15)", "Greatest load", 3.97, c.peak_g, "g", 0.2, AS510),
    ]


# -- Perseverance ------------------------------------------------------------------------------------------------------------------------------

M20_SHARE = ((0, 1.0), (0.6, 1.05), (0.9, 1.2), (1.5, 1.55), (1.8, 1.5), (2.5, 1.42), (5, 1.41), (8, 1.42), (13, 1.455), (17, 1.48), (20, 1.485), (24, 1.475), (27, 1.42))
M20_ANGLE = ((0, 0.0), (1.82, 18.0), (2.07, 22.4), (5, 18.0), (6.35, 18.3), (10, 17.2), (15, 16.5), (20, 16.45), (25, 15.2), (27.4, 17.4))
DISK_GAP_BAND = ((0, 0.615), (0.8, 0.615), (0.85, 0.61), (0.9, 0.59), (0.95, 0.485), (1.0, 0.6), (1.05, 0.66), (1.2, 0.705), (1.4, 0.742), (1.55, 0.75), (1.7, 0.74), (1.9, 0.73))


def cone70(share: tuple[tuple[float, float], ...] = M20_SHARE, angle: tuple[tuple[float, float], ...] = M20_ANGLE, wide: float = 4.5) -> Shell:
    """The blunt cone of 70 degrees that every American lander on Mars has used: axial force and trim angle as measured on Perseverance (figures 13 and 14)."""
    drag, lift = [], []
    for m in (0.3, 0.6, 0.9, 1.5, 1.8, 2.0, 2.5, 3.5, 5, 6.5, 8, 10, 13, 15, 17, 20, 25, 27.4):
        a, along = math.radians(look(angle, m)), look(share, m)
        across = math.cos(math.radians(70)) ** 2 * math.sin(2 * a)  # Newton's impact theory for a cone
        d = along * math.cos(a) + across * math.sin(a)
        drag.append((m, d))
        lift.append((m, (along * math.sin(a) - across * math.cos(a)) / d))
    return Shell(wide, tuple(drag), tuple(lift), wide / 4, M20)


M20_CHUTE = Chute("Parachute", 21.5, DISK_GAP_BAND, mach=1.82, opens=0.7)
M20_DROPS = (Drop("Six ballast masses", 150.0, mach=2.07), Drop("Heat shield", 440.0, after=22.6, bare=True))
M20_AREOID = -2569.91  # height of the landing place above the zero surface of the maps, metres


def perseverance() -> list[Case]:
    big, lat, lon = 3391936.53, math.radians(18.44462715), 77.45088572
    site = Pad("mars", math.degrees(lat), lon, big - float(np.linalg.norm(Pad("mars", math.degrees(lat), lon, 0.0).place)))
    off = site.height - M20_AREOID
    # the last state found from the ground before entry, carried on to 540.14 s after the reference moment
    w, x, y, z = 0.49902685255, -0.087190880612, 0.30617747138, -0.80599336647
    m0 = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)], [2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)],
                   [2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)]])
    spin, f = SPIN["mars"], field("mars")

    def turn(t: float) -> np.ndarray:
        c, s = math.cos(spin * t), math.sin(spin * t)
        return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) @ m0

    def rate(t: float, s: np.ndarray) -> np.ndarray:
        m = turn(t)
        return np.concatenate([s[3:], m.T @ f.pull(m @ s[:3])])

    s, t = np.array([630770.944374511, -4780173.77671539, -469876.729166781, 3217.26453803849, 3575.35545638128, -1030.24301362414]), -9.8401
    dt = (540.140 - t) / 400
    for _ in range(400):
        k1 = rate(t, s)
        k2 = rate(t + dt / 2, s + dt / 2 * k1)
        k3 = rate(t + dt / 2, s + dt / 2 * k2)
        s, t = s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + rate(t + dt, s + dt * k3)), t + dt
    m = turn(t)
    r = m @ s[:3]
    v = m @ s[3:] - np.cross([0, 0, spin], r)
    speed = float(np.linalg.norm(v))
    slope = math.degrees(math.asin(float(r @ v) / float(np.linalg.norm(r)) / speed))
    air = need(layers("mars", 18.44, 77.45, M20_AREOID, ls=5.2, hour=15.9))
    fall, _, short = steer("mars", np.concatenate([r, v]), 3341.0, cone70(), (M20_CHUTE,), M20_DROPS, air, site, stop=2230.0, off=off)
    rows = np.array(fall.rows)
    mark = {e["what"].split()[0]: e for e in fall.events}
    engine = Rockets(8 * 3300.0, 215.0, least=400 / 3300)
    _, o, _ = settle("mars", site, fall.state, 2095.0, engine, (Gate("Slow", 0.0, 21.0, 0.0, 0.75, 0.0),), hang=8.6, end_speed=0.75)
    chute, shield = mark["Parachute"], mark["Heat"]
    loose = "The air of that day is not known; the model gives an average one for the place, the season and the hour. The parachute opened a kilometre lower than in reality."
    return [
        Case("m20-speed", "Perseverance on Mars", "Speed on entering the atmosphere", 5333.56, speed, "m/s", 3, M20),
        Case("m20-angle", "Perseverance on Mars", "Angle of the entry", -16.18, slope, "°", 0.05, M20),
        Case("m20-pressure", "Perseverance on Mars", "Greatest pressure of the air stream", 14.87, float(rows[:, 5].max()) / 1000, "kPa", 0.75, M20),
        Case("m20-load", "Perseverance on Mars", "Greatest load, in Earth gravities", 10.7, float(rows[:, 4].max()), "g", 0.5, M20_SLIDE),
        Case("m20-chute", "Perseverance on Mars", "Seconds from entry until the parachute", 240.61, chute["at"], "s", 12, M20, loose),
        Case("m20-chute-height", "Perseverance on Mars", "Height at which the parachute opens", 10.04, chute["height"] / 1000, "km", 1.5, M20, loose),
        Case("m20-shield", "Perseverance on Mars", "Speed when the heat shield drops", 145.6, shield["speed"], "m/s", 10, M20),
        Case("m20-hang", "Perseverance on Mars", "Speed under the parachute at 2.2 km", 82.14, float(rows[-1, 2]), "m/s", 6, M20),
        Case("m20-fuel", "Perseverance on Mars", "Fuel burnt by the descent stage", 298, 2095.0 - float(o["mass"][0]), "kg", 45, M20_SLIDE,
             "The specific impulse of the engine, 215 s, is an estimate: the maker's data sheet could not be opened. The real craft also flew aside to avoid its back shell."),
        Case("m20-place", "Perseverance on Mars", "Distance from the landing place, before the engine", 0.0, abs(short), "m", 500, M20, "The craft steers itself there by its lift."),
    ]


def need(air: Any) -> Any:
    assert air is not None
    return air


# -- how long the upper air leaves things in orbit ------------------------------------------------------------------------------------------

STARSHINE = "Gunter's Space Page, Starshine; activity of the Sun from NASA OMNI"
# kg, m, lowest and highest km, days in orbit, then month by month from the release on: flux of the Sun at 10.7 cm, geomagnetic index
BALLS: dict[str, tuple[float, float, float, float, int, list[tuple[float, float]]]] = {
    "Starshine 1": (39, 0.48, 375, 393, 258, [(175, 7), (171, 10), (175, 15), (137, 19), (164, 19), (187, 14), (165, 10), (153, 13), (169, 15), (206, 9)]),  # 5 June 1999 to 18 February 2000
    "Starshine 2": (39, 0.48, 360, 391, 131, [(228, 9), (220, 8), (200, 10), (178, 10), (191, 17), (182, 12)]),  # 16 December 2001 to 26 April 2002
    "Starshine 3": (91, 0.94, 467, 474, 478, [(208, 16), (228, 9), (220, 8), (200, 10), (178, 10), (191, 17), (182, 12), (153, 7), (179, 11), (188, 14), (178, 13), (166, 25), (165, 17), (152, 13), (139, 13), (121, 17), (131, 21)]),  # 30 September 2001 to 21 January 2003
}


def balls() -> list[Case]:
    """Three polished balls, set free in low orbits and never moved again. Their shape leaves no doubt about the surface that met the air."""
    note = "The upper air is known only roughly. In these cases real craft stay up longer than calculated, by up to half."
    return [Case(f"ball-{name[-1]}", name, "Days until it fell into the air", real, decay.lifetime(low * 1e3, high * 1e3, kg / (math.pi * d * d / 4), sun), "days", 0.35 * real, STARSHINE, note)
            for name, (kg, d, low, high, real, sun) in BALLS.items()]


# -- first stages that come back ---------------------------------------------------------------------------------------------------------

CRS30 = "NASA, launch timeline of CRS-30, 21 March 2024"
CRS22 = "NASA, launch timeline of CRS-22, 3 June 2021"
DLR = "German Aerospace Center, elib 119265, table 1.1"
SPACEX = "SpaceX's payload figures in the register"


def boosters() -> list[Case]:
    """Falcon 9 with the figures of the register. Its stage masses are outside estimates, so the times cannot agree to the second."""
    entry = register().get("falcon-9")
    pad, zone = Pad("earth", 28.56186, -80.57721, 0.0), Pad("earth", 28.48571, -80.54291, 0.0)
    dragon = sum((p.get("dry_kg") or 0) + (p.get("propellant_kg") or 0) for p in parts(register().get("cargo-dragon")))
    home, ship = (recover.Plan(0, 3.66, "pad", recover.Way(), (("Landing Zone 1", zone),)),), (recover.Plan(0, 3.66, "sea", recover.Way()),)

    def fly(load: float, goal: Goal, plans: tuple[recover.Plan, ...], fairing: bool) -> tuple[Any, Any]:
        c, _, back = recover.climb(from_register(entry, {}, load, fairing=fairing), pad, goal, list(plans))
        return c, back[0]

    _, a = fly(dragon + 2800, Goal(200e3, 51.63), home, False)
    burn = {b[0]: (a.t0 + b[1], b[2] - b[1]) for b in a.out.burns}
    set_ = "How steeply it climbs was set with this flight: the stage may turn round only where the air presses with 600 Pa at most."
    out = [
        Case("f9-back", "Falcon 9 CRS-30, back to land", "Seconds the push back lasts", 52, burn["back"][1], "s", 12, CRS30),
        Case("f9-brake", "Falcon 9 CRS-30, back to land", "Seconds from lift-off to the braking burn", 380, burn["brake"][0], "s", 20, CRS30, set_),
        Case("f9-brake-long", "Falcon 9 CRS-30, back to land", "Seconds the braking burn lasts", 20, burn["brake"][1], "s", 8, CRS30),
        Case("f9-land", "Falcon 9 CRS-30, back to land", "Seconds from lift-off to the landing burn", 446, burn["land"][0], "s", 15, CRS30, set_),
        Case("f9-land-long", "Falcon 9 CRS-30, back to land", "Seconds the landing burn lasts", 24, burn["land"][1], "s", 7, CRS30),
        Case("f9-ground", "Falcon 9 CRS-30, back to land", "Seconds from lift-off to the ground", 470, burn["land"][0] + burn["land"][1], "s", 20, CRS30, set_),
        Case("f9-fuel", "Falcon 9, back to land", "Propellant for the way back", 55, a.out.used / 1000, "t", 9, DLR, "The German Aerospace Center gives a rounded figure for a stage that burns back."),
    ]
    _, b = fly(dragon + 3300, Goal(200e3, 51.63), ship, False)
    out.append(Case("f9-ship", "Falcon 9 CRS-22, on to a ship", "Seconds from lift-off to the ship", 461, b.t0 + b.out.t_end, "s", 45, CRS22, "The real stage pushed back for a short while first, which Cortexa leaves out."))

    def most(plans: tuple[recover.Plan, ...]) -> float:
        load, last = 18e3, None
        for _ in range(7):
            v = from_register(entry, {}, load)
            c = recover.climb(v, pad, Goal(200e3, 28.6), list(plans))[0] if plans else gentle(v, pad, Goal(200e3, 28.6))
            if abs(c.margin_kg) < 80:
                break
            step = 0.75 if last is None else (load - last[0]) / max(last[1] - c.margin_kg, 1.0)
            last, load = (load, c.margin_kg), load + min(max(step, 0.3), 1.2) * c.margin_kg
        return load

    f = entry["figures"]
    out.append(Case("f9-payload", "Falcon 9, on to a ship", "Payload to low orbit against that without a landing", 100 * f["payload_leo_reused_kg"]["value"] / f["payload_leo_kg"]["value"], 100 * most(ship) / most(()), "%", 6, SPACEX,
                    "To high orbits the calculated loss is too small: 21 % against the 34 % that SpaceX gives."))
    return out


PARTS: tuple[tuple[str, Callable[..., list[Case]]], ...] = (
    ("Artemis II round the Moon", artemis), ("Apollo 11 from the Moon", lunar_ascent), ("Apollo 11 to the Moon", lunar_descent),
    ("Apollo 11 back to the Earth", homecoming), ("Saturn V to orbit", saturn), ("Perseverance to Mars", perseverance), ("Three balls in low orbit", balls), ("First stages that come back", boosters))


def cases(astro: Astronomy | None, tick: Callable[[float, str], None] = lambda _a, _b: None) -> list[Case]:
    out: list[Case] = []
    for i, (name, f) in enumerate(PARTS):
        tick(i / len(PARTS), name)
        if f is artemis:
            out += f(astro) if astro else []
        else:
            out += f()
    return out
