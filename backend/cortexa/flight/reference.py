"""Real flights that the flight core must reproduce before its results may be shown (D-83, D-84).

Every number marked as real was read in the document named beside it. Each case says how far the two may differ. The same list is
run by the tests and shown on the screen. Nothing here was used to fit the calculation, except where a note says so.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import numpy as np

from cortexa.astro import frozen
from cortexa.astro.service import Astronomy
from cortexa.core.cases import Case
from cortexa.flight import balance, coast, decay, dock, halo, orbits, ports, recover, signal, space, wind
from cortexa.flight.ascent import SPIN, Climb, Goal, Pad, Problem, blown, climb, gentle, refine, tell
from cortexa.flight.gravity import field
from cortexa.flight.landing import Chute, Drop, Gate, Rockets, Shell, brake, layers, look, settle, sides, skip, steer, through
from cortexa.flight.sky import Sky, gm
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


def _apollo_home() -> tuple[Any, float, float]:
    """Apollo 11 from 122 km above the Pacific to the water, with the real figures of its capsule, steered to the real landing place."""
    r = Pad("earth", -3.19, 171.96, 400000 * FT).place
    up = Pad("earth", -3.19, 171.96, 0).up
    _, east, north = sides(r)
    v, down, way = 36194.4 * FT, math.radians(-6.48), math.radians(50.18)
    fast = v * (math.sin(down) * up + math.cos(down) * (math.sin(way) * east + math.cos(way) * north)) - np.cross([0, 0, SPIN["earth"]], r)
    site = Pad("earth", 13.30, -169.15, 0.0)
    return steer("earth", np.concatenate([r, fast]), 12095.5 * LB, CAPSULE, APOLLO_CHUTES, (), need(layers("earth")), site, stop=0.0, first=1.0, hold=True)


def homecoming() -> list[Case]:
    f, _, _ = _apollo_home()
    a = np.array(f.rows)
    drogue = next(e["at"] for e in f.events if e["kind"] == "chute")
    note = "The way was flown by the computer of Apollo with its own rules; Cortexa steers by simpler ones, so the times along the way differ by about a minute."
    return [
        Case("a11-home-load", "Apollo 11, return to the Earth", "Greatest load", 6.51, float(a[:, 4].max()), "g", 0.4, A11 + ", table 7-VII"),
        Case("a11-home-drogue", "Apollo 11, return to the Earth", "Seconds until the first parachutes", 541, drogue, "s", 90, A11 + ", table 7-VII", note),
        Case("a11-home-water", "Apollo 11, return to the Earth", "Speed at the water under three parachutes", 32 * FT, float(a[-1, 2]), "m/s", 1.3, A11_CHUTES + ", figure 2",
             "The published speed is a round design value for the heaviest capsule."),
    ]


A1 = "NASA, Orion Artemis I entry performance (AAS 24-174), tables 1 and 2 and figure 10"
ORION_AIR = "NASA, Orion Artemis I entry performance (AAS 24-174), and Orion aerodynamic databook (NTRS 20110013644, 20160011319)"
# Apollo's measured course over the Mach number; at high speed the drag at 163 degrees and the lift that Artemis I showed in flight, 0.255 of the drag
ORION = Shell(198 * 0.0254, tuple((m, d * (1.0 if m < 4 else 1.09)) for m, _, d in APOLLO_AIR), tuple((m, c / d * (1.0 if m < 2 else 0.85)) for m, c, d in APOLLO_AIR), 6.04, ORION_AIR)
ORION_CHUTES = (round_chute("Drogue parachutes", 23.0, 230.0, 2, 22274 * FT, 1.0), round_chute("Main parachutes", 116.0, 8800.0, 3, 6352.5 * FT, 8.0))


def artemis_home() -> tuple[Any, float, float]:
    """Artemis I, 11 December 2022: from 122 km over the Pacific, with the published state, to the place where it came down."""
    r = Pad("earth", math.degrees(math.atan(math.tan(math.radians(-25.82847)) / 0.99330562)), -120.08071, 0.0)
    place = Pad("earth", r.latitude, r.longitude, 400000 * FT).place
    up, east, north = sides(place)
    v, down, way = 36062.6568 * FT, math.radians(-5.66367), math.radians(4.65389)
    fast = v * (math.sin(down) * up + math.cos(down) * (math.sin(way) * east + math.cos(way) * north)) - np.cross([0, 0, SPIN["earth"]], place)
    site = Pad("earth", 27.34852, -118.10181, 0.0)
    return skip("earth", np.concatenate([place, fast]), 8800.0, ORION, ORION_CHUTES, need(layers("earth")), site, stop=0.0)


def long_way() -> list[Case]:
    f, _, off = artemis_home()
    a = np.array(f.rows)
    up = int(np.argmax(a[:, 3] > 0))
    top = up + int(np.argmax(a[up:, 3] < 0))
    again = next(e["at"] for e in f.events if "second time" in e["what"])
    drogue = next(e["at"] for e in f.events if e["kind"] == "chute")
    lean = "The mass of the capsule at the entry is not published; 8,800 kg are taken, after its 8,260 kg in the water. The air of that day was about a tenth thinner than the standard air used here."
    return [
        Case("a1-dive", "Artemis I, return with a skip", "Greatest load of the first dive", 4.05, float(a[:top, 4].max()), "g", 0.3, A1, lean),
        Case("a1-again", "Artemis I, return with a skip", "Greatest load of the second dive", 3.89, float(a[top:, 4].max()), "g", 0.4, A1),
        Case("a1-top", "Artemis I, return with a skip", "Height to which it rises again", 287.4 * 1000 * FT / 1000, float(a[top, 1]) / 1000, "km", 5, A1, "NASA had predicted 89.5 km before the flight."),
        Case("a1-second", "Artemis I, return with a skip", "Seconds until the second dive", 551.4, again, "s", 40, A1),
        Case("a1-drogue", "Artemis I, return with a skip", "Seconds until the first parachutes", 950.1, drogue, "s", 50, A1),
        Case("a1-place", "Artemis I, return with a skip", "Distance from the place aimed at, after 5,880 km", 0.0, abs(off) / 1000, "km", 3.7, A1, "The real capsule came down 3.7 km (2 nautical miles) beside it."),
    ]


ATV = "DLR, timeline for the docking of ATV-3, 28 March 2012; places: ESA, ATV-1 Jules Verne"
CREW13 = "NASA, launch and docking plan of Crew-13, 1 October 2026"


def dockings() -> list[Case]:
    """The motion beside a station: burns between known places at known hours, and the hours of a whole approach."""
    g = 3.986004418e14
    first, last = dock.hop(math.sqrt(g / 6761e3**3), (100.0, -3500.0), (0.0, -249.0), 2065.0)
    r = 6798e3
    n = math.sqrt(g / r**3)

    def target(t: np.ndarray) -> np.ndarray:
        return np.stack([r * np.cos(n * t), r * np.sin(n * t), 0 * t, -r * n * np.sin(n * t), r * n * np.cos(n * t), 0 * t], 1)

    way = ports.WAYS["dragon"]
    a = dock.approach(target, g, np.array(way.begin), list(way.pieces), 12500, ports.JETS["crew-dragon"], blind=way.blind)
    split = "The real ship made two small corrections on the way, of 0.4 m/s each; here one burn at either end does it."
    set_ = "The greatest speeds of the way were set after this plan, so this shows only that the thrusters can follow it."
    return [
        Case("atv-first", "European cargo ship ATV-3", "Burn that leaves the place 3.5 km behind the station", 1.49, float(np.linalg.norm(first)), "m/s", 0.15, ATV, split),
        Case("atv-last", "European cargo ship ATV-3", "Burn that stops it 249 m behind the station", 1.55, float(np.linalg.norm(last)), "m/s", 0.15, ATV, split),
        Case("dragon-way", "Crew Dragon, Crew-13", "Minutes from 400 m below the station to the first touch", 41, (float(a.times[-1]) - a.marks[0][2]) / 60, "min", 5, CREW13, set_),
    ]


NRHO = "NASA, white paper on the 15-year reference orbit, 2019 (NTRS 20190030294), and its file at NAIF"
STAGING = "Whitley and Martinez, NASA 2016 (NTRS 20160003079)"


HALO_BUDGET = "NASA Architecture Workshop, June 2023: the near-rectilinear halo orbit, approximate speed changes"


def halo_orbit(astro: Astronomy) -> list[Case]:
    """The nearly rectilinear orbit at the Moon."""
    sky = Sky(astro, astro.et(frozen.ARRANGEMENT), 80 * 86400.0)
    h = halo.ride(sky, 5 * 86400.0, 9)
    low, high = np.array([x for _, x in h.low]) / 1000, np.array([x for _, x in h.high]) / 1000
    t = 5 * 86400.0
    m = sky.state("moon", "earth", t)
    far, r0 = float(np.linalg.norm(m[:3])), 6563e3
    got = need(orbits.reach(gm("earth"), r0, far, 4.5 * 86400))
    side = r0 * got[0] / far
    out = math.sqrt(max(got[0] ** 2 - 2 * gm("earth") * (1 / r0 - 1 / far) - side**2, 0.0))
    n = np.cross(m[:3], m[3:])
    v = out * m[:3] / far + side * np.cross(n / np.linalg.norm(n), m[:3] / far) - m[3:]
    best = min(halo.link(sky, t, v, 1737.4e3 + 130e3, space.pole(sky, "moon", t), longest=1.5), key=lambda x: x.cost)
    return [
        Case("halo-round", "Halo orbit at the Moon", "Days of one round", 6.562, h.period / 86400, "days", 0.04, NRHO),
        Case("halo-low", "Halo orbit at the Moon", "Low points, from the middle of the Moon", 3366, float(low.mean()), "km", 170, NRHO, "They change from round to round: from 3,196 to 3,557 km in NASA's orbit."),
        Case("halo-high", "Halo orbit at the Moon", "High points, from the middle of the Moon", 71100, float(high.mean()), "km", 700, NRHO),
        Case("halo-there", "Halo orbit at the Moon", "Both burns that lead into it from a flight to the Moon", 428.5, best.pass_burn + best.orbit_burn, "m/s", 60, STAGING),
    ]


def lander(astro: Astronomy) -> list[Case]:
    """A Starship, filled in Earth orbit, to the Moon, down beside the pole and up again: every burn against NASA's round figures."""
    from cortexa.flight.craft import Part
    from cortexa.flight.voyage import Pilot
    pilot = Pilot(astro, astro.et(frozen.ARRANGEMENT), 40)
    ship = Part("Starship lander", 126000.0, 1.45e6, 6 * 2.7e6, 372.0, least=0.02, look="lander")
    r = 6378137.0 + 300e3
    v = math.sqrt(gm("earth") / r)
    tilt = math.radians(28.6)
    state = np.array([r, 0, 0, 0, v * math.cos(tilt), v * math.sin(tilt)])
    pilot.resume({"parts": [ship], "world": "earth", "fixed": pilot.fixed(state, 0.0, "earth").tolist()})
    site = Pad("moon", -88.7, -68.0, 1500.0)
    pilot.leave("moon", days=4.0, height=100e3, site=site)
    pilot.stop(height=100e3)
    pilot.rest(4 * 3600.0)
    pilot.land(site)
    pilot.rest(24 * 3600.0)
    pilot.up(height=100e3)
    said = "NASA states round figures, without the control of attitude and without reserves."
    spent = [(x["what"].lower(), x["speed_ms"]) for x in pilot.out.ledger]
    away = spent[0][1]
    down = sum(s for w, s in spent if "land" in w or "brak" in w and "orbit" not in w)
    up = sum(s for w, s in spent[[w for w, _ in spent].index("from the moon into orbit"):])
    return [
        Case("hls-away", "A Starship lander to the Moon", "Speed change that leaves the Earth", 3200, away, "m/s", 120, HALO_BUDGET, said),
        Case("hls-down", "A Starship lander to the Moon", "Speed change of the landing from a low orbit", 2050, down, "m/s", 130, HALO_BUDGET, said),
        Case("hls-up", "A Starship lander to the Moon", "Speed change back up into a low orbit", 1860, up, "m/s", 100, HALO_BUDGET, said + " Published: 2,610 m/s to the halo orbit, of which about 750 lie between the two orbits."),
    ]


# -- Starship ----------------------------------------------------------------------------------------------------------------------------------

SHIP_AIR = "German Aerospace Center, CEAS Space Journal 2025 (elib 214509), figure 9; the recorded path of flight 13, 24 July 2026"
# The ship falls belly first: about 70 degrees between its axis and the stream above Mach 20, about 53 from there to Mach 4, square to the stream below Mach 2.
# Above Mach 4 the values are read off the figure of the German study at these angles; below the speed of sound the drag is that of the recorded fall.
BELLY = Shell(9.0, ((0.3, 5.1), (0.6, 5.4), (0.9, 6.8), (1.2, 8.6), (2.0, 9.3), (3.0, 8.0), (4.5, 6.2), (10, 5.9), (18, 5.4), (22, 6.9), (28, 6.9)),
              ((0.3, 0.0), (1.2, 0.0), (2.0, 0.05), (3.0, 0.35), (4.5, 0.64), (10, 0.63), (18, 0.60), (22, 0.275), (28, 0.275)), 4.5, SHIP_AIR)
FLIGHT_15 = ((80.98, 7374), (69.7, 6785), (59.1, 5267), (48.8, 3499), (39.2, 1946), (29.3, 849), (17.2, 249), (7.8, 140))  # km, m/s against the ground


def booster() -> list[Case]:
    """The booster of Starship on its way back to the tower."""
    e = register().get("starship-v3")
    v = from_register(e, {b["id"]: b for b in register().entries.values() if b["kind"] == "engine"}, 60e3)
    way = recover.Way(**{k: e["return"][0][k] for k in ("back", "brake", "land", "first", "lean")})
    pad = Pad("earth", 25.9968, -97.1581, 3.0)
    _, _, (h,) = recover.climb(v, pad, Goal(300e3, 26.5), [recover.Plan(0, 9.0, "pad", way, (("the tower", Pad("earth", 25.9968, -97.1581, 20.0)),))])
    study = "German Aerospace Center, CEAS Space Journal 2025 (elib 214509)"
    note = "The study fits flights 2 to 4 of an earlier, lighter booster; here it is that of version 3."
    return [Case("heavy-fuel", "Super Heavy, back to its tower", "Propellant for the return", 265, h.out.used / 1000, "t", 70, study, note),
            Case("heavy-press", "Super Heavy, back to its tower", "Greatest pressure of the air stream", 150, h.out.press / 1000, "kPa", 25, study, "The drag was raised so that this and the braking come out: it is no independent proof.")]


def starship() -> list[Case]:
    """The ship of flight 15, September 2026, from its recorded state at 100 km down. Its mass is not published."""
    place = Pad("earth", 14.567, -173.461, 100004.0).place
    up, east, north = sides(place)
    v, down, way = 7475.8, math.radians(-0.546), math.radians(60.0)
    y = np.concatenate([place, v * (math.sin(down) * up + math.cos(down) * (math.sin(way) * east + math.cos(way) * north))])
    f = through("earth", y, 195e3, BELLY, (), (), need(layers("earth")), Pad("earth", 25.99683, -97.158, 0.0), lift=0.95, first=1.0, stop=1000.0, step=0.5, align=0.0)
    a = np.array(f.rows)
    height = np.minimum.accumulate(a[:, 1])
    at = [float(np.interp(-h * 1000, -height, a[:, 2])) for h, _ in FLIGHT_15]
    source = "Path of flight 15 as SpaceX's public tracker sent it, recorded by stardash.live"
    note = "195 t are taken for the ship, so that the last kilometres fit. The attitude between Mach 4 and Mach 20 was chosen so that the recorded paths of flights 13 and 15 come out; the drag and lift at it are those of the German study."
    return [
        *(Case(f"ship-{h:.0f}", "Starship, flight 15, coming down", f"Speed at a height of {h:.0f} km", real, x, "m/s", max(0.2 * real, 25), source, note if i == 0 else "") for i, ((h, real), x) in enumerate(zip(FLIGHT_15, at, strict=True)) if i in (1, 2, 3, 5, 7)),
        *booster(),
        Case("ship-load", "Starship, flight 15, coming down", "Greatest load", 1.35, float(a[:, 4].max()), "g", 0.4, source),
        Case("ship-time", "Starship, flight 15, coming down", "Minutes from 100 km to 4 km", 1532.6 / 60, float(np.interp(-4100, -height, a[:, 0])) / 60, "min", 2.5, source),
    ]


# -- Saturn V ---------------------------------------------------------------------------------------------------------------------------------

def _saturn() -> Vehicle:
    """Apollo 15's rocket with the masses, thrusts and times its evaluation report gives."""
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
    return Vehicle("Saturn V AS-510", stages, 171308 - 11430 - 107000, 10.06, 4131 + 3504 + 63, most_g=9)


def saturn() -> list[Case]:
    """Only the way is Cortexa's own."""
    p = Problem(_saturn(), Pad("earth", 28.608, -80.604, 5), Goal(172.6e3, 29.68), fairing_at=194.0, again=False)
    c = tell(p, refine(p, p.begin())[0], 0)
    return [
        Case("sv-mass", "Saturn V AS-510 (Apollo 15)", "Mass on reaching the parking orbit", 140976, c.mass, "kg", 2100, AS510),
        Case("sv-time", "Saturn V AS-510 (Apollo 15)", "Seconds from lift-off to orbit", 694.67, c.end, "s", 10, AS510),
        Case("sv-air", "Saturn V AS-510 (Apollo 15)", "Greatest pressure of the air stream", 36.8, c.peak_q / 1000, "kPa", 4, AS510),
        Case("sv-load", "Saturn V AS-510 (Apollo 15)", "Greatest load", 3.97, c.peak_g, "g", 0.2, AS510),
    ]


# The wind through which Apollo 8 and Apollo 15 climbed: height in km, speed in m/s along the launch direction and to its right. Read off the plots
# of both evaluation reports by eye, to about 2 m/s and 0.2 km.
AS503 = "Saturn V launch vehicle flight evaluation report AS-503, MPR-SAT-FE-69-1"
GALE_8_AHEAD = ((0, -6), (0.5, -3), (1, 0), (1.7, 6), (2.2, 3), (3, 5), (3.5, 10), (5, 15), (5.7, 16), (6.3, 20), (7.5, 17), (8.3, 19), (8.8, 26), (10, 25), (11, 28), (12, 30), (13, 26), (14, 25), (15.1, 31.2), (15.8, 22), (16.5, 25), (17.5, 21), (18.5, 23), (19.3, 12), (19.8, 15), (20.2, 1), (21, 5), (22, 8), (23, 13), (24, 17), (24.8, 7), (25.5, 17), (26.5, 19), (28, 18), (30.2, 15), (31, 20), (31.5, 30), (32.5, 42), (33.5, 41), (34.5, 28), (35, 34), (36, 34), (37, 27), (38, 9))
GALE_8_RIGHT = ((0, 4), (1, 5), (2, 2), (3, 5), (4, 9), (5, 11), (6, 8), (7, 11.5), (8, 11), (9, 6), (10, 9), (11, 8), (12, 10), (13.3, 15), (14.5, 7), (15, 12), (15.8, 22.6), (17, 20), (18.5, 18), (19.5, 11), (21, 8), (22.5, 5), (24, 13), (25, 8), (26, 11), (28, 8), (30.5, 4), (33, 15), (35, 10))
PLAN_8 = ((0, 0), (2, 0), (5, 14), (8, 24), (10, 30), (12.5, 38), (15, 31), (18, 14), (20.2, 3), (24, 3))  # the wind for which its programme was made
GALE_15_AHEAD = ((0, -1), (1, 1), (3, 0), (4.5, 0), (5.5, 3), (6.5, 5), (7, 4), (8, 0), (9, -2), (10, -5), (10.6, -5), (11, -14), (12, -16), (13.73, -17.8), (14.3, -16), (15, -8), (16.5, -6), (18, -10), (20, -14), (21, -17), (22, -16), (24, -21), (25, -17), (26, -17), (28, -22), (30, -27), (33, -31), (35, -29))
GALE_15_RIGHT = ((0, -4), (2, -4), (4, -3), (5, 0), (6, -1), (7, -4), (8, -2), (9, 0), (10, 0), (11, -3), (12, 0), (13.43, 7.3), (14.5, 1), (15.5, 4), (16, 1), (17, 5), (18, 0), (20, -3), (22, -8), (23, -7), (25, -2), (28, -3), (30, -5))
# The average July over Cape Canaveral, every 2 km from the ground up: 560 soundings of 1973 to 1990 (IGRA 2.2), east and north
JULY = ((-0.3, 0.2, 0.3, -0.3, -1.1, -1.9, -2.9, -3.7, -4.8, -7.1, -11.3, -14.8, -16.0, -17.4, -18.6, -20.2),
        (0.9, 1.7, 1.2, 0.4, -1.2, -2.5, -4.0, -5.1, -3.6, -1.8, -1.3, -0.2, -0.1, 0.2, -0.3, -0.4))


def gale() -> list[Case]:
    """Two Saturn V through the winds that balloons and the rockets themselves measured on their days."""
    def flown(plan: wind.Wind, day: wind.Wind, inclination: float) -> Climb:
        still = Problem(_saturn(), Pad("earth", 28.608, -80.604, 5), Goal(172.6e3, inclination), fairing_at=194.0, again=False)
        p = Problem(_saturn(), Pad("earth", 28.608, -80.604, 5, plan), Goal(172.6e3, inclination), fairing_at=194.0, again=False)
        return blown(tell(p, refine(p, refine(still, still.begin())[0][:, None])[0], 0), day)

    def along(ahead: Any, right: Any, azimuth: float) -> wind.Wind:
        h = np.arange(0, 38.01, 0.25)
        return wind.along(h * 1000, np.interp(h, *zip(*ahead, strict=True)), np.interp(h, *zip(*right, strict=True)), azimuth)

    a = flown(along(PLAN_8, ((0, 0), (1, 0)), 72.12), along(GALE_8_AHEAD, GALE_8_RIGHT, 72.12), 32.51)
    b = flown(wind.made(np.arange(16) * 2000.0, *(np.array(x) for x in JULY)), along(GALE_15_AHEAD, GALE_15_RIGHT, 80.09), 29.68)
    read = "The wind was read off a printed plot. The rocket is calculated with the masses of Apollo 15."
    return [
        Case("wind-a8-angle", "Saturn V AS-503 (Apollo 8) in its wind", "Greatest angle between the rocket and the air stream", 2.5, a.slant, "°", 0.7, AS503 + ", table 11-3", read),
        Case("wind-a8-load", "Saturn V AS-503 (Apollo 8) in its wind", "Greatest pressure times angle", 71.0, a.load / 1000, "kPa·°", 20, AS503 + ", section 11",
             f"{read} Without the lag of the steering. With the lag that Cortexa adds for its judgement it would be {a.pressed / 1000:.0f}: more than was measured here."),
        Case("wind-a15-load", "Saturn V AS-510 (Apollo 15) in its wind", "Greatest pressure times angle, with the lag of the steering", 96.2, b.pressed / 1000, "kPa·°", 20, AS510 + ", section 10",
             f"The wind was read off a printed plot; the wind it was planned for is taken as the average of July. The lag of {wind.LAG}° comes from this flight and from Apollo 8, so this case is no independent proof of it. Without the lag it is {b.load / 1000:.0f}."),
    ]


AS506, AS512, AS513 = "NASA, Saturn V flight evaluation AS-506", "NASA, Saturn V flight evaluation AS-512", "NASA, Saturn V flight evaluation SA-513"


def held() -> list[Case]:
    """How the Saturn V was held upright: its balance, the angles of its engines in the wind, and the first seconds beside the tower."""
    entry = register().get("saturn-v")
    v = from_register(entry, {}, 46000.0)
    b = balance.read(entry, load=27.8, wide=3.91)
    _, low, _ = balance.weigh(v, b, {0: 1.0, 1: 1.0, 2: 1.0})
    _, high, turning = balance.weigh(v, b, {0: 0.02, 1: 1.0, 2: 1.0})
    burnt = v.stages[0].thrust / (v.stages[0].isp * G0)

    def swing(at: float, q: float, pitch: float, yaw: float) -> float:
        """At the moment `at` of the greatest pressure `q`, both from table 4-1 of the report of that flight."""
        t, mass, thrust = np.array([0.0, at]), np.array([v.mass, v.mass - burnt * at]), np.array([v.stages[0].thrust_sea, v.stages[0].thrust])
        return float(balance.swing(v, b, t, mass, thrust, np.array([0.0, q]), np.array([0.0, math.hypot(pitch, yaw)]), share=0.8)[1])

    south = balance.rise(v, b, 0.0, -5.1 / (18.3 / 10) ** (balance.SHEAR * 5.1**-0.75), lean=(0.0, -1.25, 1.76, 9.72), share=0.8, until=240)
    peaks = "The greatest angles of pitch and yaw are put together, though they came at slightly different moments."
    return [
        Case("sat-rise", "Saturn V, balance", "How far the centre of mass rises while the first stage burns", 16.54, high - low, "m", 1.7, AS510 + ", table 16-10"),
        Case("sat-turn", "Saturn V, balance", "How hard it is to turn at the end of the first stage", 438.3, turning / 1e6, "10⁶ kg·m²", 60, AS510 + ", table 16-10"),
        Case("sat-swing-6", "Saturn V AS-506 (Apollo 11)", "Engine angle where the air presses hardest", math.hypot(0.2, 0.3), swing(83.0, 35.2e3, 1.6, 1.4), "°", 0.25, AS506, peaks),
        Case("sat-swing-10", "Saturn V AS-510 (Apollo 15)", "Engine angle where the air presses hardest", math.hypot(0.54, 0.26), swing(82.0, 36.8e3, 2.63, 1.34), "°", 0.25, AS510, peaks),
        Case("sat-swing-13", "Saturn V SA-513 (Skylab)", "Engine angle where the air presses hardest", math.hypot(0.34, 0.39), swing(73.5, 32.5e3, 2.02, 1.96), "°", 0.25, AS513, peaks),
        Case("sat-swing-12", "Saturn V AS-512 (Apollo 17)", "Engine angle where the air presses hardest", math.hypot(0.38, 0.58), swing(82.5, 33.6e3, 2.23, 4.45), "°", 0.45, AS512, f"{peaks} At this large angle the calculation is half too high; the coefficients are those of one speed only."),
        Case("sat-lean", "Saturn V AS-503 (Apollo 8)", "Engine angle as it leans away from its tower", 0.5, south.swing, "°", 0.2, AS503 + ", figure 11-3"),
        Case("sat-aside", "Saturn V AS-503 (Apollo 8)", "Way to the south in the first 240 m", 12.0, float(-south.aside[-1][1]), "m", 6, AS503 + ", section 11", "The steering of the Saturn V is replaced by a usual one; its small errors of thrust are not in it."),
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


A2_LOG = "NASA, Artemis II flight day 6, lunar flyby updates (6 April 2026)"
APOLLO_LOGS = "Mission reports of Apollo 8, 14, 15, 16 and 17"
APOLLO_DOSE = "NASA SP-368, section 2, chapter 3, table 2"


def on_the_way(astro: Astronomy) -> list[Case]:
    """Who hears a craft, and what its crew takes in."""
    sky = Sky(astro, A2_ET, 40 * 3600.0)
    shapes = []
    for leg in coast.fly(sky, "earth", A2_START, 0, 40 * 3600.0, craft=coast.Craft(26000.0, 80.0)):
        t = np.arange(float(leg.times[0]), float(leg.times[-1]), 60.0)
        s = np.array([leg.solution(x)[:6] for x in t])  # type: ignore[misc]
        shapes.append({"world": leg.middle, "frame": "stars", "kind": "coast", "t": t.tolist(), "path": s[:, :3].tolist(), "v": s[:, 3:].tolist()})
    dsn = {n: {"name": n, "network": "nasa", "lat": la, "lon": lo} for n, la, lo in (("Goldstone", 35.4259, -116.8895), ("Canberra", -35.4024, 148.9813), ("Madrid", 40.4312, -4.2480))}
    heard = signal.hear(sky, 0.0, shapes, dsn)
    assert heard
    dark = max((x for x in heard["silent"] if x["why"] == "moon"), key=lambda x: x["to"] - x["from"])
    home = np.array(_apollo_home()[0].rows)
    sealed = signal.glow(home[:, 0], home[:, 7], home[:, 2])
    assert sealed
    # eight flights to the Moon of Apollo: 9.6 days on average, through the belts and back
    skin = 9.6 * 0.42 + 3.26
    return [
        Case("a2-dark", "Artemis II", "Minutes without a signal behind the Moon", 40, (dark["to"] - dark["from"]) / 60, "min", 4, A2_LOG, "The real craft was lost and found again by the minute; Cortexa takes the Moon as a smooth ball."),
        Case("glow-begin", "Apollo, return to the Earth", "Seconds from 122 km until the glowing air cuts the signal off", 18, sealed[0], "s", 8, APOLLO_LOGS, "Published: 16 to 24 seconds."),
        Case("glow-long", "Apollo, return to the Earth", "Length of the silence", 243, sealed[1] - sealed[0], "s", 75, APOLLO_LOGS, "Published: 194 to 305 seconds. The rule was chosen between the published silences, so this is no independent proof."),
        Case("apollo-dose", "Apollo, flights to the Moon", "Radiation taken in, mean of eight flights", 4.9, skin, "mGy", 3, APOLLO_DOSE, "Worked out with what Artemis I measured in its cabin. Apollo kept clear of the middle of the belts, and its flights differed sevenfold among each other."),
    ]


PARTS: tuple[tuple[str, Callable[..., list[Case]]], ...] = (
    ("Artemis II round the Moon", artemis), ("Halo orbit at the Moon", halo_orbit), ("A Starship lander to the Moon", lander), ("Docking", dockings), ("Apollo 11 from the Moon", lunar_ascent), ("Apollo 11 to the Moon", lunar_descent),
    ("Apollo 11 back to the Earth", homecoming), ("Artemis I back to the Earth", long_way), ("Starship back from orbit", starship), ("Signal and dose", on_the_way), ("Saturn V to orbit", saturn), ("Saturn V in the wind", gale), ("Saturn V, held upright", held), ("Perseverance to Mars", perseverance), ("Three balls in low orbit", balls), ("First stages that come back", boosters))


def cases(astro: Astronomy | None, tick: Callable[[float, str], None] = lambda _a, _b: None) -> list[Case]:
    out: list[Case] = []
    for i, (name, f) in enumerate(PARTS):
        tick(i / len(PARTS), name)
        if f in (artemis, halo_orbit, lander, on_the_way):
            out += f(astro) if astro else []
        else:
            out += f()
    return out
