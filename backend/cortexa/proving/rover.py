"""A rover's day: do its wheels carry and pull it, does it stand on the slope, and do its battery and its warmth last?

The soil is described as in NASA's work for the Apollo rover (TR R-401, 1974): Bekker's formulas for sinking, Janosi's for the
grip, and the resistance that was measured on wheels, which is larger than those formulas give.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, cos, degrees, exp, radians, sin, sqrt, tan
from typing import Any

import numpy as np

from cortexa.core.cases import Case as Known
from cortexa.environment.martian import SOL
from cortexa.proving import supply, verdict
from cortexa.proving.form import PLACE, Field, Kind, Option
from cortexa.proving.surroundings import Course
from cortexa.proving.verdict import MINUTE, Check, Day, amount, energy, words

NASA74 = "NASA TR R-401, mobility of the Apollo rover (1974)"
PSI, INCH, LBF = 6894.757, 0.0254, 4.4482216
APOLLO_LOAD = 57 * LBF  # N on each wheel of the Apollo rover, loaded, on the Moon
WORN = 0.20  # slip beyond which NASA counts a wheel as no longer making way


@dataclass(frozen=True, slots=True)
class Soil:
    name: str
    cohesion: float  # Pa
    friction: float  # degrees
    kc: float  # N/m² for each metre of sinking, times the width
    kphi: float  # N/m³
    shear: float  # m, how far the soil must be sheared until it holds fully
    more: float  # resistance measured on the wheels of Apollo beyond what the sinking explains, share of the load
    loose: float = 0.0  # the same for hard wheels, against the sand in which they were measured


# "Soil B" is the one that came closest to the Apollo rover; the resistance is that of its wheels on two simulated lunar soils
_B: dict[str, float] = {"cohesion": 0.025 * PSI, "friction": 35.0, "kc": 0.20 * LBF / INCH**2, "kphi": 3.0 * LBF / INCH**3, "shear": 0.7 * INCH}
SOILS = {"firm": Soil("firm ground", more=0.033, **_B), "loose": Soil("loose ground", more=0.088, loose=0.088, **_B)}


def soil_of(v: dict[str, Any]) -> Soil:
    """The ground that the design counts on, or the real ground of a place where it has been measured or met (D-124)."""
    s = v.get("soil")
    return real_soil(**s) if isinstance(s, dict) else s or SOILS[v["ground"]]


def real_soil(friction: float, cohesion: float, stiffness: float, rolling: float) -> Soil:
    """Ground with figures of its own. `cohesion` in Pa, `stiffness` against the soil of the Apollo tests, `rolling`: share of its load that a wheel needs on it."""
    return Soil("the ground that is there", cohesion=cohesion, friction=friction, kc=_B["kc"] * stiffness, kphi=_B["kphi"] * stiffness, shear=_B["shear"],
                more=max(rolling - 0.017, 0.0), loose=max(rolling - 0.050, 0.0) * 1.6)


# loss in the suspension of each wheel, W for (km/h)², at the wheel load of the Apollo rover
ROUGH = {"apollo": 17.5, "mare": 35.0, "highland": 45.0, "rough": 120.0}

# motor and harmonic gear of the Apollo rover at 36 V, read from figure 13 of the report: turns a minute, N m at the motor, A
MOTOR = ((4900, .36, 7.9), (4900, .275, 6.4), (4900, .20, 5.2), (4900, .14, 3.55), (4900, .095, 2.55), (4900, .05, 1.75), (2000, .36, 4.0), (2000, .21, 2.2),
         (2000, .10, 1.15), (3000, .27, 4.1), (3000, .48, 6.7), (3000, .145, 2.35), (3000, .065, 1.4))
VOLTS, GEAR, GEAR_LOSS, STEADY = 36.0, 80.357, 2.411, 0.111 * 36.0  # turns, N m lost in the gear, W of each motor control
LOSS = (0.0660, 136.0, 0.307)  # W of motor loss for ω, T² and T·ω; fits the points above within a tenth


# A hard wheel with cleats, as the rovers on Mars have it: measured on a flight wheel of Spirit and Opportunity in the soil bin of MIT
# (Zhou and others, Journal of Field Robotics, 2014, figure 10). The torque at 0 to 60 % of slip under 100 and 135 N gives HOLD, SHEAR and CLEAT;
# the difference of torque and pull gives BACK and DIGS; how deep it stands gives STIFF.
CLEATS = "Zhou and others, Simulations of Mars rover traverses, Journal of Field Robotics (2014)"
HOLD = 0.62  # greatest force along the ground, share of the load
SHEAR = 0.0039  # m, until the soil holds fully
CLEAT = 0.0058  # m beyond the rim: the wheel rolls on its cleats
STIFF = 1.9  # that sand against the soil of the Apollo tests
BACK = 0.65  # share of the work of sinking that is lost
DIGS = 2.5  # growth of the resistance with the slip, up to 40 %


@dataclass(frozen=True, slots=True)
class Foot:
    """How one wheel stands on the ground."""

    sinks: float  # m
    area: float  # m²
    long: float  # m of contact
    rolls: float  # share of the load that it takes to roll without slip
    cleat: float = 0.0  # share of the radius; 0 for the wire wheels of Apollo
    loose: float = 0.0  # share of the load that looser ground takes

    def grip(self, soil: Soil, load: float, slip: float) -> float:
        """Force along the ground at a slip, as a share of the load."""
        if self.cleat:
            x = (slip + self.cleat) * self.long / SHEAR
            return HOLD * tan(radians(soil.friction)) / tan(radians(_B["friction"])) * (1 - (1 - exp(-x)) / x)
        x = max(slip * self.long / soil.shear, 1e-9)
        return (soil.cohesion * self.area / load + tan(radians(soil.friction))) * (1 - (1 - exp(-x)) / x)

    def resists(self, slip: float) -> float:
        """What of it the soil takes: a slipping hard wheel digs itself in."""
        return self.rolls * (1 + DIGS * min(slip, 0.4)) + self.loose if self.cleat else self.rolls


def stands(v: dict[str, Any], soil: Soil, load: float) -> Foot:
    wide, across = v["wheel_w"], v["wheel_d"]
    stiff = soil.kc / wide + soil.kphi
    if v["tyre"] == "soft":
        long = v["contact"]
        area = 0.823 * long * wide  # the print of the Apollo wheel: 62 square inches in a frame of 11 by 6.85
        sinks = load / area / stiff
        return Foot(sinks, area, long, wide * stiff * sinks**2 / 2 / load + soil.more)
    stiff *= STIFF
    sinks = min((3 * load / (2 * wide * stiff * sqrt(across))) ** (2 / 3), across / 2)
    long = sqrt(across * sinks)
    return Foot(sinks, wide * long, long, BACK * wide * stiff * sinks**2 / 2 / load, 2 * CLEAT / across, soil.loose)


def slope_at(v: dict[str, Any], soil: Soil, weight: float, slip: float = WORN) -> float:
    """Degrees of the steepest slope that the wheels climb at this slip."""
    share = v["driven"] / v["wheels"]
    low, high = -20.0, 60.0
    for _ in range(50):
        mid = (low + high) / 2
        load = weight / v["wheels"] * cos(radians(mid))
        foot = stands(v, soil, load)
        if share * (foot.grip(soil, load, slip) - foot.resists(slip)) - (1 - share) * foot.resists(0) > tan(radians(mid)):
            low = mid
        else:
            high = mid
    return low


@dataclass(frozen=True, slots=True)
class Drive:
    power: float  # W from the battery for all wheels
    slip: float  # 1 when they only spin
    torque: float  # N m at each driven wheel


def drive(v: dict[str, Any], soil: Soil, weight: float, speed: float, slope: float) -> Drive:
    """What driving takes at a speed in km/h on a slope in degrees. Going down gives nothing back."""
    metres, load = speed / 3.6, weight / v["wheels"] * cos(radians(slope))
    foot = stands(v, soil, load)
    shaken = ROUGH[v["rough"]] / 256 * speed**2 / metres * (load / APOLLO_LOAD) if metres > 0 else 0.0  # N at each wheel
    needs = (weight * sin(radians(slope)) + (v["wheels"] - v["driven"]) * load * foot.resists(0) + v["wheels"] * shaken) / v["driven"] / load
    radius = v["wheel_d"] / 2

    def pull(s: float) -> float:
        return foot.grip(soil, load, s) - foot.resists(s)

    slip = 0.0
    if pull(0.0) < needs:
        low, high = 0.0, next((k / 50 for k in range(1, 48) if pull(k / 50) >= needs), 0.0)
        if not high:
            return Drive(float("inf"), 1.0, foot.grip(soil, load, 0.95) * load * radius)
        for _ in range(40):
            mid = (low + high) / 2
            low, high = (mid, high) if pull(mid) < needs else (low, mid)
        slip = high
    turns = metres / radius / (1 - slip)
    torque = (needs + foot.resists(slip)) * load * radius
    if v["gear"] == "apollo":
        motor = max((max(torque, -GEAR_LOSS) + GEAR_LOSS) / GEAR, 0.0)
        w = turns * GEAR
        each = motor * w + LOSS[0] * w + LOSS[1] * motor**2 + LOSS[2] * motor * w + STEADY
    else:
        each = max(torque * turns, 0.0) / (v["efficiency"] / 100) + v["idle"]
    return Drive(v["driven"] * each, slip, torque)


def overturns(v: dict[str, Any]) -> float:
    """Degrees of slope at which a standing rover falls over."""
    return degrees(atan2(min(v["track"], v["base"]) / 2, v["high"]))


SOFT, OWN = ("tyre", ("soft",)), ("gear", ("own",))
SUNNY, ATOMIC = ("source", ("solar",)), ("source", ("atomic",))

KIND = Kind(
    "rover", "Rover", "A vehicle that drives over the ground, with people or without.",
    (("aim", "What it must do", "The place, the day's drive and the steepest slope. Every test asks whether the rover does this."),
     ("frame", "Vehicle", "Its mass and how it stands."),
     ("wheels", "Wheels", "What carries it on the soil."),
     ("drive", "Motors", "What turns the wheels."),
     ("power", "Power", "Where the electricity comes from and what uses it."),
     ("warmth", "Warmth", "What keeps the battery and the electronics from freezing or overheating.")),
    (
        *PLACE,
        Field("begins", "aim", "Work begins at", "o'clock", 0, 23.99, start=9.0, about="Local time on Mars. On the Moon the day lasts four weeks, and the tests use the height of the Sun instead.", only=("body", ("mars",))),
        Field("hours", "aim", "Working hours of a day", "h", 0.1, 24, start=6.0, basis="estimate", source="Daylight around noon"),
        Field("distance", "aim", "Distance to drive in that time", "km", 0.001, 500, start=5.0, basis="estimate", source="Your choice"),
        Field("speed", "aim", "Speed while driving", "km/h", 0.001, 60, start=5.0, basis="estimate", source="Your choice"),
        Field("rises", "aim", "Average slope along the way", "°", 0, 20, start=2.0, basis="measured", source=f"Drives of Apollo 15: 1.2 to 3° ({NASA74})", about="Half of the way goes up and half goes down at this slope."),
        Field("climb", "aim", "Steepest slope it must climb", "°", 0, 45, start=12.0, basis="estimate", source="Your choice"),
        Field("ground", "aim", "Ground", options=(
            Option("firm", "Firm, as on the plains", "Wheels of the Apollo rover needed 5 % of the load to roll on the denser simulated soil."),
            Option("loose", "Loose, as on crater rims and fresh slopes", "They needed 10 to 11 % on the looser one.")), start="firm"),
        Field("rough", "aim", "How rough the way is", options=(
            Option("apollo", "As Apollo 15 found it", "The smoothness that agrees with its battery readings."),
            Option("mare", "Smooth plain, as NASA planned"), Option("highland", "Hilly highland"), Option("rough", "Rough plain")), start="mare",
              about="Matters only for fast rovers: the shaking takes power that grows with the square of the speed."),
        Field("cargo", "aim", "People and load", "kg", 0, 20000, start=100.0, basis="estimate", source="Your choice", register="payload_kg"),
        Field("every", "aim", "Such a day comes every", "days", 1, 60, start=1.0, basis="estimate", source="Your choice", about="On the days between, the rover rests and charges."),
        Field("night", "aim", "Must it live through the night?", options=(Option("yes", "Yes"), Option("no", "No, by day only")), start="yes",
              about="A night on Mars lasts half a day, one on the Moon two weeks."),

        Field("storm", "aim", "Must it live through a dust storm over the whole of Mars?", options=(Option("no", "No"), Option("yes", "Yes, resting")), start="no", only=("body", ("mars",)),
              about="Such storms come every few Martian years and hide the Sun for weeks. Opportunity ended in that of 2018."),

        Field("mass", "frame", "Mass, empty, ready to drive", "kg", 0.5, 50000, start=250.0, basis="estimate", source="Your choice", register="mass_kg"),
        Field("base", "frame", "Distance from the front to the rear wheels", "m", 0.05, 30, start=1.8, basis="estimate", source="Your choice", register="wheelbase_m"),
        Field("track", "frame", "Distance from the left to the right wheels", "m", 0.05, 30, start=1.6, basis="estimate", source="Your choice"),
        Field("high", "frame", "Height of the centre of mass, loaded", "m", 0.02, 20, start=0.7, basis="estimate", source="Your choice"),

        Field("wheels", "wheels", "Wheels", "", 3, 40, start=6.0, basis="estimate", source="Your choice", register="wheels"),
        Field("driven", "wheels", "Wheels with a motor", "", 1, 40, start=6.0, basis="estimate", source="Your choice", register="wheels"),
        Field("wheel_d", "wheels", "Diameter of a wheel", "m", 0.02, 6, start=0.7, basis="estimate", source="Your choice", register="wheel_diameter_m"),
        Field("wheel_w", "wheels", "Width of a wheel", "m", 0.01, 5, start=0.35, basis="estimate", source="Your choice", register="wheel_width_m"),
        Field("tyre", "wheels", "Kind of wheel", options=(
            Option("soft", "Yielding, as woven wire", "Flattens and stands on a long print."),
            Option("hard", "Rigid, with cleats", "Keeps its shape, sinks in and holds with cleats of about 6 mm, as on the rovers on Mars.")), start="hard"),
        Field("contact", "wheels", "Length of its print on the ground", "m", 0.01, 5, only=SOFT, about="Apollo: 0.28 m at the load that each wheel carries on the Moon."),

        Field("gear", "drive", "Motor and gear", options=(
            Option("apollo", "As on the Apollo rover", "Brushed motor with a harmonic gear of 80 to 1, calculated from its measured curves.", "apollo-lrv"),
            Option("own", "Own")), start="own"),
        Field("efficiency", "drive", "Efficiency of motor and gear", "%", 1, 99, start=60.0, basis="estimate", source="The Apollo rover reaches about 55 % on level ground, worked out from its measured curves", only=OWN),
        Field("idle", "drive", "Constant loss of each motor", "W", 0, 5000, start=4.0, basis="published", source=NASA74, only=OWN),
        Field("torque", "drive", "Greatest torque at a wheel", "N m", 0.01, 100000, optional=True, about="If given, it is checked against the steepest slope."),

        Field("battery", "power", "Battery", "Wh", 0.1, 5000000, start=5000.0, basis="estimate", source="Your choice", register="battery_wh"),
        Field("work_w", "power", "Computer, radio, navigation and tools at work", "W", 0, 100000, start=100.0, basis="estimate", source="Navigation of the Apollo rover took about 40 W"),
        Field("rest_w", "power", "The same at rest", "W", 0, 100000, start=20.0, basis="estimate", source="Your choice"),
        Field("source", "power", "Source", options=(
            Option("solar", "Solar panels"), Option("atomic", "Radioisotope source", "Heat of plutonium turned into electricity.", "mmrtg"), Option("none", "None: charged elsewhere or used once")), start="solar"),
        Field("area", "power", "Area of the cells", "m²", 0.001, 5000, start=5.0, basis="estimate", source="Your choice", only=SUNNY, register="panel_m2"),
        Field("cells", "power", "Efficiency of the cells and their electronics", "%", 1, 60, start=25.0, basis="estimate", source="Cells of three layers reach about 30 % before losses", only=SUNNY),
        supply.mount("power", SUNNY),
        Field("dust", "power", "Light lost to dust before it is cleaned", "%", 0, 99, start=25.0, basis="estimate", source="About 140 days at 0.2 % a day", only=SUNNY),
        Field("atomic_w", "power", "Electricity of the source today", "W", 0.01, 100000, start=110.0, basis="published", source="Curiosity at its landing", only=ATOMIC),
        *supply.warmth("warmth"),
    ),
    ("apollo-lrv", "opportunity", "curiosity", "perseverance"),
    aim=("body", "place", "lat", "lon", "begins", "hours", "distance", "speed", "rises", "climb", "ground", "rough", "every", "night", "storm"),
)

METHOD = "The day, minute by minute"
LIMITS = [
    "Stones, steps and holes are not modelled, nor digging in, side slopes while driving, tipping over in curves, or the wear of wheels and gears.",
    "Wire wheels are calculated with the soil tests of the Apollo rover, at a load of about 250 N. Hard wheels are calculated with tests of the wheels of Spirit and Opportunity, at 100 and 135 N, on sand made to resemble Mars. For much heavier or lighter wheels both are extrapolations.",
    "On very fine, round dune sand real rovers do worse: the test rover of Spirit and Opportunity slipped by 90 % at 12° in the Dumont Dunes. On rock and on firm crust they do better: that of Curiosity climbed 22 to 28°.",
    "On level ground the wheels of the Apollo rover are calculated to slip by 1.1 %; its navigation counted with 2.3 %. This changes the energy by about a hundredth.",
    "All electricity used by the electronics becomes heat inside; the heat of the motors is taken to stay outside.",
    "This is a calculation. It shows which ideas fail. It cannot show that a real rover works.",
]
ASSUMPTIONS = [
    "All wheels carry the same share of the weight. Going downhill returns no electricity.",
    "A battery gives back 95 % of what is put into it.",
    "Slip of a fifth is taken as the limit for making way, as NASA did.",
]


def timetable(v: dict[str, Any], c: Course) -> tuple[np.ndarray, float, float]:
    """The times that are calculated, the seconds of a day, and those after which everything repeats."""
    span = SOL if c.gas == "co2" else 86400.0
    if v["source"] == "none" and v["night"] == "no":
        return np.arange(0, v["hours"] * 3600 + 1, MINUTE), span, v["hours"] * 3600
    moon = c.gas != "co2" and v["night"] == "yes" and len(c.t) > 2
    cycle = supply.MOON_DAY if moon else v["every"] * span
    # twice, because the battery begins full: only the second time shows whether it keeps up
    return np.arange(0, (1 if v["source"] == "none" else 2) * cycle + 1, 10 * MINUTE if moon or v["every"] > 4 else MINUTE), span, cycle


def day(v: dict[str, Any], course: Course, *, dusty: bool = False, harder: float = 1.0, leave: tuple[str, ...] = (), light: Course | None = None) -> Day:
    """`light`: the light on the panels when it differs from the conditions, as when a test hall feeds in their electricity."""
    lacks = KIND.missing(v)
    if lacks:
        return verdict.lacking(lacks)
    t, span, cycle = timetable(v, course)
    c = supply.through_days(course, t)
    sunny = supply.through_days(light, t) if light else c
    soil, weight = soil_of(v), (v["mass"] + v["cargo"]) * course.gravity
    load = weight / v["wheels"]
    foot = stands(v, soil, load)
    way = v["distance"] * harder
    checks: list[Check] = []

    # -- ground ---------------------------------------------------------------------------------------------------------
    most = slope_at(v, soil, weight)
    checks.append(Check("slope", "Slope", most >= v["climb"], f"Climbs {most:.0f}° on {soil.name} before the wheels slip by a fifth; {v['climb']:g}° are asked. "
                        f"Each wheel carries {amount(load)} N and sinks in {foot.sinks * 100:.1f} cm.", tan(radians(max(most, 0))) / tan(radians(v["climb"])) - 1 if v["climb"] else None))
    falls = overturns(v)
    checks.append(Check("tipping", "Standing on the slope", falls > v["climb"], f"Falls over at {falls:.0f}°; {v['climb']:g}° are asked.", tan(radians(falls)) / tan(radians(v["climb"])) - 1 if v["climb"] else None))
    up, down, steep = (drive(v, soil, weight, v["speed"], s) for s in (v["rises"], -v["rises"], v["climb"]))
    if v.get("torque"):
        checks.append(Check("torque", "Torque", steep.torque <= v["torque"], f"The steepest slope takes {amount(steep.torque)} N m at each wheel; {amount(v['torque'])} N m are given.", v["torque"] / steep.torque - 1 if steep.torque > 0 else None))
    driving = way / v["speed"]
    checks.append(Check("time", "Time", driving <= v["hours"], f"The way of {way:g} km takes {words(driving)} of the {v['hours']:g} h of work.", v["hours"] / driving - 1))
    power = (up.power + down.power) / 2
    stuck = not np.isfinite(power)
    if stuck:
        checks.append(Check("way", "Making way", False, f"The wheels spin on a slope of {v['rises']:g}° and the rover stays where it is.", None))
        power = 0.0

    # -- power and warmth ---------------------------------------------------------------------------------------------------
    hour = t % (v["every"] * span) / 3600
    lit = sunny.beam + sunny.spread > 0
    works = hour < v["hours"]
    if course.gas != "co2" and len(course.t) > 2 and v["source"] == "solar":  # on the Moon no work begins in the two weeks of night
        works &= lit | (t < v["hours"] * 3600)
    drives = works & (hour < driving)
    use = np.where(works, v["work_w"], v["rest_w"]) + np.where(drives, power, 0.0)
    warm = np.where(works, v["work_w"], v["rest_w"])
    if v["source"] == "solar":
        gain = v["area"] * v["cells"] / 100 * supply.on_panel(v["mount"], sunny) * (1 - v["dust"] / 100 if dusty else 1.0)
    else:
        gain = np.full_like(t, v["atomic_w"] if v["source"] == "atomic" else 0.0)
    r = supply.run(t, gain, use, v["battery"], supply.box(v, dusty), c, warm)
    end = float(t[-1] / 3600)
    first = float(r.charge[works].min()) if works.any() else v["battery"]
    least = float(r.charge.min())
    work_wh = float(np.sum(use[(t < v["hours"] * 3600)])) * (t[1] - t[0]) / 3600
    empties = np.isfinite(r.empty)
    text = f"Empty after {words(r.empty)}; {energy(r.short)} are missing." if empties else f"Falls to {least / v['battery'] * 100:.0f} % at the lowest."
    text += f" Driving takes {amount(power)} W, {amount(power / v['speed'])} Wh for each kilometre."
    checks.append(Check("battery", "Battery", not empties, text, -r.short / v["battery"] if empties else v["battery"] / max(v["battery"] - least, 1e-9) - 1, min(r.empty, end), ""))
    if v["source"] != "none":
        once, twice = (float(r.charge[min(int(round(k * cycle / (t[1] - t[0]))), len(t) - 1)]) / v["battery"] for k in (1, 2))
        later = r.charge[len(t) // 2:]
        keeps = not empties and (float(later.max()) >= 0.999 * v["battery"] or twice >= once - 0.001)  # once full, everything repeats from there
        after = "a lunar day" if cycle == supply.MOON_DAY else "one such day" if v["every"] == 1 else f"{v['every']:g} days"
        checks.append(Check("recharge", "Charging", keeps, (f"The battery finds its rhythm: at the same hour it holds {twice * 100:.0f} % again and again." if keeps else f"After {after} the battery holds {once * 100:.0f} %, after another {twice * 100:.0f} %: it runs down.") + f" The source gives {energy(float(gain.sum()) * (t[1] - t[0]) / 3600 / (end / (span / 3600)))} a day; "
                            f"{energy(float((use + r.heater).sum()) * (t[1] - t[0]) / 3600 / (end / (span / 3600)))} are used.", float(gain.sum()) / max(float((use + r.heater).sum()), 1e-9) - 1))
    cold, hot = float(r.inside.min()) - 273.15, float(r.inside.max()) - 273.15
    fits = cold >= v["low_c"] - 0.5 and hot <= v["high_c"] + 0.5
    out = supply.outside(c) - 273.15
    checks.append(Check("warmth", "Warmth inside", fits, f"It is {verdict.between(cold, hot)}; {v['low_c']:g} to {v['high_c']:g} °C are allowed. Outside it is {verdict.between(float(out.min()), float(out.max()))}. "
                        f"The heater takes {energy(float(r.heater.sum()) * (t[1] - t[0]) / 3600 / (end / (span / 3600)))} a day and up to {amount(float(r.heater.max()))} W.", None))

    cut = verdict.curve(t, float(t[-1]))
    series = {"hours": [round(float(x) / 3600, 3) for x in t[cut]], "charts": [
        {"title": "Power", "unit": "W", "courses": [{"name": "Used", "y": verdict.line(use + r.heater, cut)}, {"name": "Source", "y": verdict.line(gain, cut)}]},
        {"title": "Charge of the battery", "unit": "%", "courses": [{"name": "Charge", "y": verdict.line(r.charge / v["battery"] * 100, cut)}]},
        {"title": "Temperatures", "unit": "°C", "free": True, "courses": [{"name": "Inside", "y": verdict.line(r.inside - 273.15, cut)}, {"name": "Outside", "y": verdict.line(out, cut)}]}]}
    figures = {"slope": round(most, 1), "tipping": round(falls, 1), "sinks_cm": round(foot.sinks * 100, 2), "wheel_load": round(load, 1), "drive_w": round(power, 1), "slip_pct": round(up.slip * 100, 1),
               "wh_km": round(power / v["speed"], 1), "least_pct": round(first / v["battery"] * 100, 1), "work_wh": round(work_wh, 1), "mass": round(v["mass"] + v["cargo"], 1), "dose": round(course.dose * v["hours"] / 24, 3)}
    return verdict.conclude(checks, leave, "Does the planned day.", end, series, figures)


# -- real rovers in these terms ------------------------------------------------------------------------------------------------
WORDS: dict[str, dict[str, Any]] = {
    "apollo-lrv": {"tyre": "soft", "contact": 0.2794, "gear": "apollo", "source": "none", "driven": 4.0},
    "opportunity": {"tyre": "hard", "source": "solar", "mount": "flat", "gear": "own"},
    "curiosity": {"tyre": "hard", "source": "atomic", "gear": "own"},
    "perseverance": {"tyre": "hard", "source": "atomic", "gear": "own"},
}


def beside(values: dict[str, Any], unknown: list[str], own: dict[str, Any], figures: dict[str, float]) -> tuple[dict[str, Any], tuple[str, ...], list[str]]:
    """What must be left out for a real rover because it is not published, and what is said about it."""
    leave, said = ["warmth"], ["how it is kept warm"]
    if "track" in unknown or "high" in unknown or "base" in unknown:
        leave.append("tipping")
        said.append("the height of its centre of mass")
    if "battery" in unknown or values["source"] == "solar":
        leave += ["battery", "recharge"]
        said.append("its battery and the area of its cells" if values["source"] == "solar" else "its battery")
    values["battery"] = values.get("battery") or 1e6
    if values.get("cargo") is None:
        values["cargo"] = 0.0
        said.append("its load, taken as none")
    for f in ("base", "area"):  # needed by the form only; the checks that use them are left out above
        if values.get(f) is None:
            values[f] = own.get(f) or 1.0
    values |= {k: own[k] for k in ("work_w", "rest_w") if k in own}
    said.append("its electronics, taken as those of your rover")
    if values["gear"] == "own":
        said.append("its motors, taken as those of your rover")
        values |= {k: own[k] for k in ("efficiency", "idle") if k in own}
    return values, tuple(leave), said


# -- published cases ---------------------------------------------------------------------------------------------------------------
APOLLO: dict[str, Any] = {"wheels": 4.0, "driven": 4.0, "wheel_d": 2 * 15.1 * INCH, "wheel_w": 6.85 * INCH, "tyre": "soft", "contact": 11 * INCH, "gear": "apollo", "rough": "apollo"}
NAVIGATION = 100.0  # W for navigation, steering, displays and brakes, within the 60 to 130 W that the report allows
# mission: km, km/h, ways (slope in degrees, share of the way), ampere-hours read from the meters
DRIVES = (("Apollo 15, first", 10.3, 9.5, ((1.59, .333), (0, .305), (-1.57, .362)), 17.5), ("Apollo 15, second", 12.5, 9.15, ((2.40, .470), (0, .231), (-3.01, .299)), 20.5),
          ("Apollo 15, third", 5.1, 8.75, ((2.40, .222), (0, .612), (-1.20, .166)), 11.4), ("Apollo 17, first", 3.5, 5.55, ((0, 1.0),), 6.2),
          ("Apollo 17, second", 20.2, 8.75, ((0, 1.0),), 31.5), ("Apollo 17, third", 12.0, 8.2, ((0, 1.0),), 19.5))


def consumed(mission: str) -> tuple[float, float]:
    """Ampere-hours of all drives of a mission: measured and calculated."""
    soil, real, found = SOILS["firm"], 0.0, 0.0
    for name, km, speed, ways, meter in DRIVES:
        if name.startswith(mission):
            real += meter
            found += sum((drive(APOLLO, soil, 4 * APOLLO_LOAD, speed, s).power + NAVIGATION) * km * share / speed for s, share in ways) / VOLTS
    return real, found


SPIRIT: dict[str, Any] = {"wheels": 6.0, "driven": 6.0, "wheel_d": 0.262, "wheel_w": 0.16, "tyre": "hard"}
SCARECROW: dict[str, Any] = SPIRIT | {"wheel_d": 0.5, "wheel_w": 0.4}


def _pull(load: float, slip: float) -> float:
    foot = stands(SPIRIT, SOILS["firm"], load)
    return load * (foot.grip(SOILS["firm"], load, slip) - foot.resists(slip))


def cases() -> list[Known]:
    a15, a17 = consumed("Apollo 15"), consumed("Apollo 17")
    return [
        Known("rover-a15", "Rover", "Charge used by the rover of Apollo 15 on three drives, 27.9 km", *a15, "Ah", 0.12 * a15[0], NASA74,
              "The resistance of the wheels and 100 W for navigation and steering were chosen within the measured ranges so that this mission agrees. The next case is the independent one."),
        Known("rover-a17", "Rover", "Charge used by the rover of Apollo 17 on three drives, 35.7 km", *a17, "Ah", 0.12 * a17[0], "Apollo 17 Mission Report, table 9-1", "Nothing was adjusted for it. The slopes of its way are not published and are taken as level."),
        Known("rover-slope", "Rover", "Steepest slope for the wheels of the Apollo rover at a fifth of slip, on the looser soil", 20.5, slope_at(APOLLO, SOILS["loose"], 4 * APOLLO_LOAD), "°", 2.5, f"{NASA74}: 18 to 23° on the simulated soils"),
        Known("rover-wheel", "Rover", "Pull of a wheel of Spirit and Opportunity under 100 N at a fifth of slip", 30.0, _pull(100.0, 0.2), "N", 5.0, CLEATS + ", figure 10",
              "The figures of hard wheels were chosen with this very test. The next two cases are the independent ones."),
        Known("rover-sand", "Rover", "Slope on dry, loose sand on which the test rover of Spirit and Opportunity slips by a fifth", 10.0, slope_at(SPIRIT, SOILS["loose"], 6 * 114.0), "°", 2.5,
              "R. Lindemann, JPL, xTerramechanics workshop of the Keck Institute (2011): slip while driving up slope on sand"),
        Known("rover-stuck", "Rover", "Slope on loose sand on which the test rover of Curiosity digs itself in", 17.0, max(slope_at(SCARECROW, SOILS["loose"], 6 * 557.0, s / 20) for s in range(1, 20)), "°", 2.5,
              "Heverly and others, Journal of Field Robotics 30 (2013), summary", "Calculated: the steepest slope that it climbs at any slip."),
    ]


# -- how it is tried -----------------------------------------------------------------------------------------------------------------
def hours(v: dict[str, Any]) -> float:
    if v["night"] == "no" and v["source"] == "none":
        return float(v["hours"])
    return SOL / 3600 if v["body"] == "mars" else supply.MOON_DAY / 3600


def wide(v: dict[str, Any]) -> float:
    return float(max(v["track"], v["base"]) + 0.5)


def asks(v: dict[str, Any]) -> str:
    return f"and drive {v['distance']:g} km in {v['hours']:g} hours, over slopes of up to {v['climb']:g}°"


def awake(v: dict[str, Any]) -> float | None:
    """Hours of the day in which it is outside; None: day and night."""
    return None if v["night"] == "yes" else float(v["hours"])


def held(v: dict[str, Any], step: str) -> tuple[str, ...]:
    """Checks that conditions held steady cannot answer."""
    return ("battery", "recharge", "warmth") if v["source"] == "solar" else ("recharge",)


def raised(v: dict[str, Any]) -> dict[str, Any]:
    """The article of the acceptance test."""
    return v


def in_storm(v: dict[str, Any]) -> dict[str, Any] | None:
    """What it is asked for while dust covers the whole of Mars; None: it is not built for that."""
    return v | {"distance": 0.001, "rises": 0.0, "work_w": v["rest_w"]} if v["storm"] == "yes" else None


def points(review: str, v: dict[str, Any]) -> list[tuple[bool, str, str, bool]]:
    """What a review asks beyond what it asks of everything: met, text, rule, and whether it may be settled later."""
    if review == "review-cdr" and v["body"] == "mars" and v["storm"] == "no":
        return [(False, "It is not built for a dust storm over the whole of Mars. One comes every few Martian years; Opportunity was lost in that of 2018. Say when it will drive, or build it for the storm.", "", True)]
    if review == "review-sar":
        return [(False, "Driving over stones and steps, and the life of wheels and gears, have not been calculated. Real rovers drive several times their planned distance on test ground.", "", True)]
    return []
