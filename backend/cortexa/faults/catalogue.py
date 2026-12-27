"""Ways of failing that Cortexa calculates: what goes wrong, what it does to the flight, what the instruments write, what guards against it (D-113).

A way of failing is a cause inside the rocket, not what one sees. Several causes look alike from outside; only the readings tell them apart.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

# -- what the instruments write ------------------------------------------------------------------------------------------------------------
# id: name, unit, what is planned, the step of the instrument, and whether the small set of instruments has it. “.” : one for each stage.
CHANNELS: dict[str, tuple[str, str, float, float, bool]] = {
    "push.": ("Thrust", "% of the plan", 100.0, 1.0, True),
    "tank.": ("Pressure in the oxygen tank", "% of the plan", 100.0, 1.0, True),
    "fuel.": ("Pressure in the fuel tank", "% of the plan", 100.0, 1.0, True),
    "inlet.": ("Pressure at the pumps", "% of the plan", 100.0, 2.0, False),
    "left.": ("Propellant left, against the plan", "% of the tanks", 0.0, 0.5, False),
    "bay.": ("Temperature beside the engines", "°C above the plan", 0.0, 3.0, False),
    "shake.": ("Shaking of the engines", "g", 2.0, 0.5, False),
    "case.": ("Temperature of the motor case", "°C above the plan", 0.0, 5.0, False),
    "volt": ("Voltage of the main line", "V", 28.0, 0.2, True),
    "swing": ("Swing of the engines", "°", 0.4, 0.1, True),
    "roll": ("Turning about its own axis", "° a second", 0.0, 0.2, True),
    "load": ("Load on the body, against the greatest allowed", "%", 60.0, 2.0, False),
    # only in a craft
    "speed.": ("Change of speed by its own sensor", "% of the plan", 100.0, 2.0, True),
    "boots.": ("Restarts of the computer", "", 0.0, 0.5, True),
    "jets.": ("Firing of the small thrusters", "% of the plan", 100.0, 4.0, False),
    "latch.": ("Latches that have closed", "% of all", 100.0, 5.0, True),
    "height.": ("Height by its own instruments, against the path", "m", 0.0, 20.0, True),
    "range.": ("Signal of the range finder", "% of the plan", 100.0, 5.0, False),
    "legs.": ("Contact switches of the legs that report the ground", "% of all", 0.0, 5.0, True),
    "lines.": ("Load on the lines of the parachute", "% of the plan", 100.0, 3.0, True),
    "skin.": ("Temperature behind the heat shield", "°C above the plan", 0.0, 5.0, False),
}
AFAR = {"speed.": "burn", "boots.": "", "jets.": "", "latch.": "dock", "height.": "land", "range.": "land", "legs.": "land", "lines.": "chute", "skin.": "entry"}  # and for which phase
Shape = Callable[[np.ndarray, float, float], np.ndarray]  # times, the moment it begins to act, the end of the record → share of the whole change


def step(t: np.ndarray, at: float, _end: float) -> np.ndarray:
    return (t >= at).astype(float)


def ramp(seconds: float) -> Shape:
    return lambda t, at, _end: np.clip((t - at) / seconds, 0, 1)


def before(seconds: float) -> Shape:
    """It shows before anything happens."""
    return lambda t, at, _end: np.clip((t - (at - seconds)) / seconds, 0, 1)


def grow(seconds: float) -> Shape:
    return lambda t, at, _end: np.where(t < at - 3 * seconds, 0.0, np.exp(np.minimum((t - at) / seconds, 0.0)))


def swinging(seconds: float) -> Shape:
    return lambda t, at, _end: np.where(t < at - 4 * seconds, 0.0, np.exp(np.minimum((t - at) / seconds, 0.0)) * np.cos((t - at) * 1.3))


def always(t: np.ndarray, _at: float, _end: float) -> np.ndarray:
    return np.ones_like(t)


def last(t: np.ndarray, _at: float, end: float) -> np.ndarray:
    """Only the last word before the silence."""
    return (t >= end - 0.05).astype(float)


# -- tests before a launch -----------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Guard:
    id: str
    name: str
    days: float
    about: str
    basis: str = "estimate"


GUARDS = {g.id: g for g in (
    Guard("proof", "Proof test of the tanks", 5, "Every tank is filled to more than its flight pressure. A weak one bursts on the stand and not in flight."),
    Guard("firing", "Acceptance firing of every engine", 7, "Each engine runs on a test stand before it is built in."),
    Guard("static", "Static fire on the pad", 3, "The whole first stage fires while it is held down. Falcon 9 does it one to three days before a launch.", "published"),
    Guard("rehearsal", "Rehearsal with propellant", 3, "The rocket is filled, counted down and emptied again."),
    Guard("inspection", "Inspection of the workmanship", 10, "Every weld, seal, thread and connector is looked at a second time by somebody else."),
    Guard("loop", "The flight, flown on the ground", 10, "The real computers and their software fly the data of this very flight in a laboratory."),
    Guard("polarity", "Every sensor and every engine moved by hand", 3, "From end to end: turn the rocket to the left, and the engines must swing to the right."),
)}


# -- causes --------------------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Cause:
    id: str
    name: str
    part: str
    how: str  # the physics, in words
    signs: tuple[tuple[str, float, Shape], ...]  # channel, greatest change, its course
    guards: dict[str, float]  # how likely each test is to show it
    weight: float  # share among all that goes wrong
    where: str = "any"  # any, upper (not the first), first, last, booster, solid, liquid, whole
    real: tuple[str, ...] = ()
    advice: tuple[str, ...] = field(default=())  # what can be changed afterwards
    needs: str = ""  # for a cause in the craft: what the flight must do for it to act (D-118)


CAUSES: dict[str, Cause] = {c.id: c for c in (
    Cause("leak", "Oxygen leaks beside the engines", "Pipes",
          "A crack or a loose clamp lets liquid oxygen out beside the engines. The cold freezes hydraulic lines and the fluid that lights the engine; the thrust sinks, and a second start fails.",
          (("bay.", -70.0, before(40)), ("push.", -45.0, ramp(12)), ("left.", -3.0, before(60)), ("inlet.", -12.0, ramp(12))), {"static": 0.5, "rehearsal": 0.4, "firing": 0.4, "inspection": 0.4}, 0.14, "liquid", ("starlink-9-3", "new-glenn-3"),
          ("Another clamp and another path for the pipe", "The sensor line is left out")),
    Cause("feed", "The engines get too little fuel", "Pipes and valves",
          "A blocked filter or a valve that opens only half throttles the flow. The pressure at the pumps falls though the tanks are full and under pressure; the engine gives less.",
          (("inlet.", -45.0, ramp(4)), ("push.", -40.0, ramp(4)), ("left.", 4.0, ramp(60)), ("shake.", 2.0, ramp(8))), {"static": 0.6, "firing": 0.4, "inspection": 0.3}, 0.11, "liquid", ("vulcan-leo-1",),
          ("Larger filters", "Another valve, tested in the cold")),
    Cause("pressure", "The tank loses its pressure", "Tanks and gas",
          "The gas that keeps the tank under pressure runs out or escapes. The pressure sinks for a minute or more, the pumps draw vapour, and the engines stop.",
          (("tank.", -60.0, before(80)), ("inlet.", -70.0, before(50)), ("push.", -100.0, ramp(2)), ("shake.", 3.0, before(6))), {"rehearsal": 0.5, "static": 0.5, "proof": 0.4}, 0.08, "liquid", ("h3-8",),
          ("More gas and a second valve", "A stronger wall where it was damaged")),
    Cause("burst", "A tank bursts from within", "Tanks and gas",
          "Something inside the tank breaks far below its rated load, such as the strut of a gas bottle. The pressure jumps, the wall tears, and all is over in less than a second. Nothing shows before.",
          (("tank.", -100.0, last), ("load", 60.0, last)), {"proof": 0.8, "inspection": 0.3}, 0.07, "liquid", ("crs-7", "amos-6"), ("Every strut is loaded and tested before it is built in", "Another alloy with a proven strength")),
    Cause("pump", "A turbopump breaks", "Engine",
          "A bearing or a blade fails. The shaking grows for seconds, then the pump stands still. One engine of many is lost; a single one tears the stage apart.",
          (("shake.", 14.0, grow(3)), ("push.", -100.0, step), ("bay.", 60.0, ramp(2))), {"firing": 0.7, "static": 0.4}, 0.10, "liquid", ("antares-orb-3", "h2-8"), ("The pump is built anew with other bearings", "Engines run longer on the stand before they fly")),
    Cause("igniter", "The engine does not light", "Engine",
          "The igniter gets no current, or vapour stands in the pump when it starts. The stage is let go, and nothing happens.",
          (("push.", -100.0, always), ("inlet.", -5.0, always)), {"firing": 0.6, "loop": 0.2, "inspection": 0.3}, 0.06, "upper", ("h3-1", "terran-1"), ("Two igniters with lines of their own", "The pump is cooled longer before the start")),
    Cause("electric", "A short circuit", "Electricity",
          "The insulation gives way, by chafing or because thin air conducts at a certain height. The voltage collapses, the computers stop, and with them every signal.",
          (("volt", -28.0, last), ("volt", -1.4, before(3))), {"inspection": 0.5, "loop": 0.2}, 0.06, "any", ("electron-41", "titan-a20"), ("The high-voltage parts are tested in thin air", "Cables are led anew and protected")),
    Cause("software", "The control software fails", "Control",
          "A number grows larger than the program allows for, because it was written for another rocket. The engines swing to their stop though nothing has pushed the rocket; the air breaks it.",
          (("swing", 5.5, before(1.5)), ("roll", 1.0, before(1)), ("load", 60.0, before(1))), {"loop": 0.95}, 0.06, "first", ("ariane-501",), ("The program is flown on the ground with the data of this rocket",)),
    Cause("sensor", "A sensor is built in the wrong way round", "Control",
          "The rocket believes that it turns to the left when it turns to the right. From the first second each correction makes it worse.",
          (("roll", 9.0, ramp(12)), ("swing", 6.0, ramp(10)), ("load", 50.0, before(5))), {"polarity": 0.95, "loop": 0.1}, 0.04, "first", ("proton-2013",), ("Plugs that fit in one way only",)),
    Cause("crossed", "Cables of the steering are swapped", "Control",
          "The engine of this stage swings in the wrong direction. Once it is lit, it turns the rocket over within seconds.",
          (("swing", 6.0, ramp(4)), ("roll", 12.0, ramp(5))), {"polarity": 0.95, "inspection": 0.4}, 0.04, "upper", ("vega-17",), ("Plugs that fit in one way only", "Each axis is moved by hand after the assembly")),
    Cause("slosh", "The propellant swings against the steering", "Control",
          "The liquid in the half-empty tank swings in time with the corrections of the steering. The swing grows until the flow to the engine breaks off.",
          (("swing", 5.0, swinging(16)), ("roll", 3.0, swinging(16))), {"loop": 0.7}, 0.03, "upper", ("falcon-1-2",), ("Baffles in the tank", "A filter in the steering")),
    Cause("nozzle", "A booster loses its nozzle", "Boosters",
          "The insulation inside the nozzle was faulty; it burns through and falls off. The booster pushes less and askew; the engines swing to hold the course, and the core burns longer.",
          (("push.", -9.0, step), ("swing", 2.2, step), ("roll", 1.4, step), ("case.", 60.0, before(6))), {"inspection": 0.5}, 0.05, "solid", ("vulcan-2",), ("Every piece of insulation is examined with sound",)),
    Cause("case", "A solid motor burns through", "Boosters",
          "A flaw in the propellant, a seal or the case lets hot gas out at the side. The case grows hot, the pressure sinks a little, and then it bursts.",
          (("case.", 220.0, before(18)), ("push.", -6.0, before(12)), ("swing", 1.0, before(12))), {"inspection": 0.5}, 0.06, "solid", ("challenger", "titan-k11", "delta-241", "vega-22", "vega-15"), ("Other seals, warmed", "Each case is examined with X-rays")),
    Cause("overload", "Too much propellant was loaded", "Loading",
          "More was filled in than the stage can burn. The surplus is dead weight from the first second, and at the end speed is missing.",
          (("left.", 5.0, always), ("push.", 0.0, always)), {"rehearsal": 0.9}, 0.03, "last", ("proton-2010",), ("The filled mass is weighed and compared by two people",)),
    Cause("mixture", "One tank runs empty before the other", "Engine",
          "The engine takes a little more of one propellant than planned. When that is gone, the other is of no use.",
          (("left.", -4.0, lambda t, at, end: np.clip(t / max(end, 1.0), 0, 1)), ("push.", -100.0, step), ("shake.", 5.0, step)), {"firing": 0.6}, 0.04, "last", (), ("The mixture is measured at the acceptance firing and corrected",)),
    Cause("fairing", "The fairing does not open", "Separation",
          "The lock of the fairing does not release. Its weight rides along to the end.",
          (("load", 8.0, step), ("push.", 0.0, always)), {"inspection": 0.6}, 0.03, "whole", (), ("A second lock with a line of its own",)),
    Cause("contact", "The stages touch when they part", "Separation",
          "The lower engine still pushes a little when the stages part, or hot gas has weakened the ring between them. The upper engine is struck and gives less.",
          (("shake.", 12.0, lambda t, at, _end: np.exp(-np.abs(t - at) / 1.5)), ("push.", -30.0, step), ("roll", 2.5, lambda t, at, _end: np.where(t < at, 0, np.exp(-(t - at) / 20)))), {"inspection": 0.3}, 0.05, "upper", ("falcon-1-3", "alpha-6"), ("A longer wait between the end of the burn and the parting",)),
    Cause("body", "The body gives way under the air", "Structure",
          "Thrust, weight and the air pressing askew are more than the wall bears. It buckles where the air presses hardest.",
          (("load", 48.0, before(14)),), {"proof": 0.4}, 0.03, "whole", (), ("A stronger wall", "Less thrust while the air presses hardest")),
    Cause("landing", "The engine does not light for the landing", "Return",
          "On the way back the propellant floats away from the outlet, or a pump has suffered. The landing burn does not begin or is too weak.",
          (("shake.", 6.0, last),), {"firing": 0.3}, 0.0, "return", (), ("Baffles at the outlet of the tank",)),
)}

# What lies outside every calculation here, each with a real case.
OUTSIDE = (
    ("Combustion that becomes unstable", "No simple calculation says when it begins. The F-1 of the Saturn V needed some 2,000 firings.", None),
    ("Shaking along the axis (pogo)", "NASA's own guide says that no theory predicts the behaviour of the pumps in it. Apollo 13 lost its centre engine to it.", "apollo-13"),
    ("Fatigue, loosened threads, flaws of material", "They are in the piece, not in the drawing. In Cortexa they exist only as causes that the building of a part can bring.", "crs-7"),
    ("Heat at the bottom of the rocket", "How the exhaust gases flow back depends on the finest details.", "alpha-6"),
    ("Damage by things that strike it", "Foam, ice, birds, lightning.", "columbia"),
    ("Mistakes of people in the control room", "Wrong commands, wrong units, warnings not heeded.", "mars-climate-orbiter"),
)


def applies(c: Cause, i: int, stages: list[dict[str, Any]], returns: bool = False) -> bool:
    """Can this cause sit in this stage? `stages`: role, solid."""
    s, n = stages[i], len(stages)
    line = [k for k, x in enumerate(stages) if x["role"] != "booster"]
    first, final = line[0] if line else 0, line[-1] if line else n - 1
    match c.where:
        case "liquid":
            return not s["solid"]
        case "solid":
            return bool(s["solid"])
        case "upper":
            return i != first and s["role"] != "booster" and (c.id != "slosh" and c.id != "igniter" or not s["solid"])
        case "last":
            return i == final and not s["solid"]
        case "first" | "whole":
            return i == first
        case "return":
            return returns and i == first
    return s["role"] != "booster"
