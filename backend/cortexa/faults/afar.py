"""Ways of failing after the climb: the craft in space, beside a station, in the air and on the last kilometres (D-118).

The craft is taken as one thing. What goes wrong in it acts in one step of the plan; `flight/broken.py` calculates what follows.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from cortexa.faults import catalogue
from cortexa.faults.catalogue import Cause, Guard, before, last, ramp, step
from cortexa.faults.rule import likely, share

GUARDS = {g.id: g for g in (
    Guard("chamber", "The craft in cold and vacuum", 14, "The whole craft stands for days in a vacuum chamber, hot and cold in turn, and everything is switched on."),
    Guard("hotfire", "The engine of the craft fires in a vacuum", 10, "Lighting, stopping, lighting again, with the real tanks, valves and gas."),
    Guard("terrain", "The landing, flown on the ground", 10, "The real computer and its software land a thousand times over the real map of the landing place, with every sensor failing once."),
    Guard("drop", "The parachutes, dropped from an aircraft", 7, "They open at the pressure of the real descent."),
    Guard("unfold", "Everything that unfolds is unfolded", 4, "Wings, legs, antennas, and the direction in which each of them turns."),
    Guard("end", "The craft talks with its rocket and its station", 5, "Clock, connectors and latches, from end to end, before both are joined."),
)}


def pulse(seconds: float) -> catalogue.Shape:
    return lambda t, at, _end: ((t >= at) & (t < at + seconds)).astype(float)


F = "craft"
# `needs`: burn, dock, land_moon, land_mars, chute, entry, wait
CAUSES: dict[str, Cause] = {c.id: c for c in (
    Cause("spark", "The engine of the craft does not light", "Engine of the craft",
          "A valve stays shut, or the igniter gets no current. The burn does not take place, and the craft flies on along its old path.",
          (("push.", -100.0, step), ("bay.", -9.0, step)), {"hotfire": 0.6, "chamber": 0.3}, 0.12, F, (), ("Two igniters with lines of their own", "The valve is heated before the burn"), "burn"),
    Cause("blocked", "The gas that presses out the fuel is blocked", "Tanks of the craft",
          "A valve between the gas bottle and the fuel tank sticks. The pressure in the fuel tank sinks, the mixture burns too hot, and the engine stops in the middle of the burn.",
          (("fuel.", -55.0, before(60)), ("bay.", 45.0, before(20)), ("push.", -100.0, step), ("roll", 4.0, pulse(20))), {"hotfire": 0.5, "chamber": 0.2}, 0.10, F, ("akatsuki",), ("Another valve that salts cannot block", "Two paths for the gas"), "burn"),
    Cause("overrun", "The engine is not shut down in time", "Control of the craft",
          "The sensor that measures the change of speed is not switched on. The computer waits for a number that never comes, and the engine burns until the clock stops it.",
          (("speed.", -100.0, step), ("left.", -7.0, ramp(20))), {"terrain": 0.4, "chamber": 0.3}, 0.06, F, ("luna-25",), ("The computer also counts the seconds of the burn", "The sensor is switched on long before the burn"), "burn"),
    Cause("restart", "The computer of the craft starts anew", "Control of the craft",
          "A sensor stops, a command to wake it upsets the computer, and it begins from the start again and again. The engine is switched off.",
          (("boots.", 5.0, before(12)), ("push.", -100.0, step)), {"terrain": 0.5, "chamber": 0.3}, 0.10, F, ("beresheet", "phobos-grunt"), ("Two computers that watch each other", "The engine burns on while the computer starts"), "burn"),
    Cause("rupture", "A tank of the craft bursts", "Tanks of the craft",
          "A valve of the pressurising gas no longer closes. The pressure in the tank rises far above its limit, the wall tears, and the propellant escapes. The jet turns the craft.",
          (("tank.", 60.0, before(200)), ("tank.", -160.0, step), ("left.", -80.0, ramp(200)), ("roll", 3.0, ramp(60))), {"hotfire": 0.4, "chamber": 0.4}, 0.12, F, ("peregrine",), ("A second valve in line with the first", "Valves of another maker, shaken before they are built in"), "burn"),
    Cause("wings", "The solar wings do not face the Sun", "Electricity of the craft",
          "The wings stay folded, or a sign in the software is wrong and they turn away from the Sun. The battery empties within hours; then the craft is silent.",
          (("volt", -7.0, lambda t, at, end: np.clip((t - at) / max(end - at, 1.0), 0, 1)), ("volt", -28.0, last)), {"unfold": 0.7, "chamber": 0.3}, 0.10, F, ("lunar-trailblazer",), ("Each wing is turned by hand and compared with the Sun",), "wait"),
    Cause("clock", "The clock of the craft runs wrong", "Control of the craft",
          "The craft took over the wrong time from its rocket. It believes to be in another part of the flight, and its small thrusters hold it far more finely than needed.",
          (("jets.", 420.0, ramp(5)), ("left.", -30.0, ramp(900))), {"end": 0.8}, 0.05, F, ("starliner-1",), ("The clock is compared with the rocket before and after the separation",), "dock"),
    Cause("latch", "The latches do not close", "Docking",
          "The craft touches the port, the first latches catch, others do not. The port is not tight, and the craft has to let go again.",
          (("latch.", -60.0, step), ("jets.", 40.0, step)), {"end": 0.7}, 0.05, F, (), ("Latches with a second motor",), "dock"),
    Cause("terrain", "The height is judged wrongly over a cliff", "Landing",
          "Below the craft the ground falls away by kilometres. The computer takes its good instrument for a broken one and trusts its own sum. It believes to have arrived, far above the ground.",
          (("height.", -5000.0, step),), {"terrain": 0.8}, 0.10, F, ("hakuto-r-1",), ("The computer knows the map of the ground below its path", "Two instruments of different kinds"), "land_moon"),
    Cause("laser", "The range finder stays silent", "Landing",
          "The laser that measures the distance to the ground gives no value, or gives it too late. The craft brakes by its own sum and is lower than it believes.",
          (("height.", 250.0, step), ("range.", -100.0, step)), {"terrain": 0.3, "chamber": 0.4}, 0.12, F, ("hakuto-r-2", "im-1", "im-2"), ("Two range finders of different kinds", "The range finder is tried on the way"), "land_moon"),
    Cause("touch", "A leg reports the ground too early", "Landing",
          "When the legs fold out, their switches are shaken and report a touch. Close above the ground the computer believes them and shuts the engine down.",
          (("legs.", 100.0, step), ("push.", -100.0, step)), {"unfold": 0.4, "terrain": 0.5}, 0.05, F, ("mars-polar-lander",), ("A report before the last 40 m is ignored",), "land"),
    Cause("spin", "The sensor of the turning rate reaches its stop", "Landing",
          "Under the parachute the craft swings faster than the sensor can measure. For a second it writes its greatest value; from that the computer works out a height below the ground and lets the parachute go.",
          (("roll", 150.0, pulse(4)), ("height.", -3700.0, step), ("lines.", -100.0, step)), {"terrain": 0.6}, 0.08, F, ("schiaparelli",), ("Impossible heights are thrown away", "A sensor with a wider range"), "land_mars"),
    Cause("chute", "The parachute does not open", "Way through the air",
          "The switch that should fire it was built in upside down, or its lines tear. The craft falls as fast as the air lets it.",
          (("lines.", -100.0, step),), {"drop": 0.7, "unfold": 0.1}, 0.07, F, ("genesis",), ("A second parachute with a switch of its own",), "chute"),
    Cause("shield", "The heat shield has a hole", "Way through the air",
          "Hot gas comes behind the shield and eats its way through the structure. The craft breaks up where the heat is greatest.",
          (("skin.", 420.0, before(45)),), {"chamber": 0.2}, 0.04, F, ("columbia",), ("The shield is photographed from outside before the return",), "entry"),
)}
ALL: dict[str, Cause] = catalogue.CAUSES | CAUSES
TESTS = catalogue.GUARDS | GUARDS
KINDS = {"push.", "fuel.", "tank.", "left.", "bay.", "volt", "roll"}  # channels that every craft has
SIZES = (0.7, 0.85, 1.0, 1.15, 1.3)  # how strong a cause is, in the steps in which an inquiry looks for it
BURNS = {"leave", "around", "stop", "halo", "lower", "raise", "up", "home", "meet"}


def fits(c: Cause, i: int, stages: list[dict[str, Any]], returns: bool = False) -> bool:
    """Can this cause sit there? Causes of the craft only in the craft, those of a rocket only in its stages."""
    if stages[i].get("role") == F:
        return c.where == F and c.needs in stages[i].get("does", ())
    return c.where != F and catalogue.applies(c, i, stages, returns)


def phases(steps: list[dict[str, Any]], shells: set[str], world: str) -> list[set[str]]:
    """What each step of a plan does, as the causes ask for it."""
    out = []
    for s in steps:
        do, has = s.get("do"), set[str]()
        if do in BURNS:
            has.add("burn")
        if do == "leave" or do == "rest" and float(s.get("hours") or 0) >= 24:
            has.add("wait")
        if do == "meet":
            has.add("dock")
        down = do == "land" or do in ("home", "around") and s.get("land", True)
        if do == "leave":
            world = str(s.get("world") or world)
        if do == "halo":
            world = "moon"
        if do in ("home", "around"):
            world = "earth"
        if down and world == "moon":
            has |= {"land_moon", "land", "burn"}
        elif down:
            has.add("entry")
            if shells - {"belly", ""}:
                has.add("chute")
            if world == "mars":
                has |= {"land_mars", "land", "burn", "short"}  # short: the ground ends this burn, so it cannot last too long
        out.append(has)
    return out


def stage(steps: list[dict[str, Any]], parts: list[dict[str, Any]], world: str) -> dict[str, Any] | None:
    """The craft as one more stage of the fault tree. None: after the climb nothing is left for it to do."""
    does = set().union(*phases(steps, {str(p.get("shell") or "") for p in parts}, world)) if steps else set()
    if not does or not parts:
        return None
    return {"name": "The craft", "role": F, "solid": False, "engines": 1, "propellant_kg": round(sum(float(p.get("propellant_kg") or 0) for p in parts)), "does": sorted(does)}


def type_of(parts: list[dict[str, Any]]) -> tuple[str, str]:
    """The kind of craft: that of its largest part that is not a station."""
    p = max((q for q in parts if q.get("look") != "station"), key=lambda q: float(q.get("dry_kg") or 0) + float(q.get("propellant_kg") or 0), default=parts[0])
    model = str(p.get("model") or "").split(".")[0]
    return f"craft:{model or p.get('name')}", str(p.get("name"))


def where(c: Cause, steps: list[dict[str, Any]], parts: list[dict[str, Any]], world: str) -> list[int]:
    return [k for k, has in enumerate(phases(steps, {str(p.get("shell") or "") for p in parts}, world)) if c.needs in has and not (c.id == "overrun" and "short" in has)]


def build(key: str, type_: str, number: int, steps: list[dict[str, Any]], parts: list[dict[str, Any]], world: str, *, record: tuple[float, float] | None = None, guards: list[str] | None = None,
          fixed: set[str] | None = None) -> dict[str, Any]:
    """What is wrong in this craft, by the same rule as for a rocket. `number`: how many of its kind flew before."""
    p = likely(number, record)
    options = [(c, w) for c in CAUSES.values() if (w := where(c, steps, parts, world))]
    whole = sum(c.weight for c, _ in options) or 1.0
    found: list[dict[str, Any]] = []
    wrong: dict[str, Any] | None = None
    ranked = []
    for c, w in options:
        chance = 1 - (1 - p) ** (c.weight / whole)
        if fixed and c.id in fixed:
            chance *= 0.05
        u = share(key, type_, number, c.id)
        if u < chance:
            ranked.append((u / chance, c, w))
    for _, c, w in sorted(ranked, key=lambda x: x[0]):
        fault = {"cause": c.id, "stage": 0, "step": w[min(int(share(key, type_, number, c.id, "step") * len(w)), len(w) - 1)], "at": round(0.15 + 0.7 * share(key, type_, number, c.id, "when"), 3),
                 "size": SIZES[int(share(key, type_, number, c.id, "how much") * len(SIZES))]}
        by = next((g for g in guards or [] if share(key, type_, number, c.id, "test", g) < c.guards.get(g, 0.0)), None)
        if by:
            found.append(fault | {"by": by})
        elif wrong is None:
            wrong = fault
    return {"wrong": wrong, "found": found}
