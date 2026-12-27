"""What rides on the rocket: parts with tanks and engines, one on top of the other, and the shells they come down in.

A part is given by its empty mass, propellant, thrust and specific impulse. The shapes that enter air are two, both measured in
real flights: the capsule of Apollo, and the blunt cone of 70 degrees of every American lander on Mars. A capsule or cone of another
size is taken to behave like the measured one; its parachutes are sized so that it hangs as fast as the measured one did.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Any

from cortexa.core.errors import CortexaError
from cortexa.flight.landing import Chute, Drop, Rockets, Shell
from cortexa.flight.reference import BELLY, CAPSULE, DISK_GAP_BAND, FT, LB, ORION, ORION_CHUTES, cone70
from cortexa.flight.space import Engine
from cortexa.flight.vehicle import G0

APOLLO_MASS = 11318.9 * LB  # when the main parachutes opened
M20_MASS, M20_WIDE, M20_CHUTE = 3341.0, 4.5, 21.5
SHIELD, BACK = 440.0 / 3341.0, 656.0 / 3341.0  # heat shield; back shell with parachute, as shares of the entry mass of Perseverance


@dataclass(slots=True)
class Part:
    name: str
    dry: float
    propellant: float = 0.0
    thrust: float = 0.0
    isp: float = 0.0
    least: float = 0.1  # lowest share of full thrust
    shell: str = ""  # "capsule", "cone" or "belly" (a Starship): what it enters air in
    diameter: float = 0.0
    basis: str = "entered"
    from_rocket: bool = False
    stays: bool = False  # stands below an engine that pushes it along (the trunk of a Dragon), instead of being left behind
    look: str = ""  # how it is drawn: stage, service, capsule, cone, lander, ascent, probe, station
    tower: float = 0.0  # escape tower and covers that are let go during the climb, on top of the empty mass
    used: float = 0.0
    note: str = ""
    model: str = ""  # whose shape it has: a part of the register or a design of the owner's
    boils: float = 0.0  # share of full tanks that boils away each day
    dead: bool = False  # its engine does not light again
    tank: float = 0.0  # what its tanks hold when they are full; 0: as much as it was launched with

    @property
    def left(self) -> float:
        return self.propellant - self.used

    @property
    def mass(self) -> float:
        return self.dry + self.left

    @property
    def engine(self) -> Engine:
        if self.dead:
            raise CortexaError(f"The engine of “{self.name}” does not light again. The craft stays in the orbit it has.")
        return Engine(self.thrust, self.isp)

    @property
    def works(self) -> bool:
        return self.thrust > 0 and self.isp > 0 and self.left > 0

    def speed(self, above: float) -> float:
        """How much faster it can make itself and what stands on it."""
        whole = self.mass + above
        return self.isp * G0 * math.log(whole / (whole - self.left)) if self.works else 0.0

    @staticmethod
    def read(d: dict[str, Any]) -> Part:
        name = str(d.get("name") or "").strip()[:60]
        if not name:
            raise CortexaError("Every part needs a name.")

        def n(key: str, low: float, high: float, word: str) -> float:
            v = float(d.get(key) or 0.0)
            if not math.isfinite(v) or not low <= v <= high:
                raise CortexaError(f"{name}: {word} must lie between {low:g} and {high:g}.")
            return v

        p = Part(name, n("dry_kg", 1, 2e6, "the empty mass (kg)"), n("propellant_kg", 0, 6e6, "the propellant (kg)"), n("thrust_n", 0, 1e9, "the thrust (N)"),
                 n("isp_s", 0, 1200, "the specific impulse (s)"), n("least", 0, 1, "the lowest throttle") or 0.1, str(d.get("shell") or ""), n("diameter_m", 0, 30, "the diameter (m)"),
                 str(d.get("basis") or "entered"), stays=bool(d.get("stays")), look=str(d.get("look") or "")[:20], tower=n("tower_kg", 0, 1e5, "the escape tower (kg)"),
                 model=str(d.get("model") or "")[:80], tank=n("tank_kg", 0, 6e6, "the size of the tanks (kg)"), boils=n("boils", 0, 1, "the share that boils away each day"), dead=bool(d.get("dead")))
        p.tank = max(p.tank, p.propellant)
        if p.propellant and not (p.thrust and p.isp) and p.look != "tank":
            raise CortexaError(f"{name}: propellant needs an engine: give its thrust and specific impulse.")
        if p.shell not in ("", "capsule", "cone", "belly"):
            raise CortexaError(f"{name}: that kind of shell is not known.")
        if p.shell and p.diameter < 0.3:
            raise CortexaError(f"{name}: a craft that enters air needs a diameter.")
        return p

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "dry_kg": self.dry, "propellant_kg": self.propellant, "thrust_n": self.thrust, "isp_s": self.isp, "least": self.least, "shell": self.shell,
                "diameter_m": self.diameter, "basis": self.basis, "stays": self.stays, "look": self.look, "tower_kg": self.tower, "model": self.model, "tank_kg": self.tank} | ({"boils": self.boils} if self.boils else {}) | ({"dead": True} if self.dead else {})


@dataclass(frozen=True, slots=True)
class Long:
    """The long way through the air, with a skip in between, as Artemis I flew it."""

    slope: float  # degrees at the top of the air
    flown: float  # degrees over the ground from there to the place
    spread: tuple[float, float]  # how much shorter or longer steering can make it
    seconds: float


@dataclass(frozen=True, slots=True)
class Entry:
    """How one craft comes down through the air of one world."""

    shell: Shell
    chutes: tuple[Chute, ...]
    drops: tuple[Drop, ...]
    slope: float  # degrees below the horizon at the top of the air, coming from another world
    hold: bool  # steer by keeping a load (Apollo) or by the share of lift (Mars)
    stop: float  # height above the ground where the parachutes have done their part
    notes: tuple[str, ...] = field(default_factory=tuple)
    long: Long | None = None  # it can also come home on the long way, with a skip


def entry(world: str, part: Part, mass: float) -> Entry:
    if part.shell == "capsule" and world == "earth" and part.model.split(".")[0] == "orion":
        k = math.sqrt(mass / 8800.0)
        chutes = tuple(replace(c, diameter=c.diameter * k) for c in ORION_CHUTES)
        return Entry(replace(ORION, diameter=part.diameter), chutes, (), -5.66, True, 0.0,
                     ("It enters like the capsule of Artemis I, with the drag of NASA's published curves and the lift that this flight showed.", "Its parachutes open at the heights of Artemis I and are sized so that it comes down as fast."),
                     Long(-5.66, 52.9, (-13.0, 7.0), 1270.0))
    if part.shell == "belly" and world == "earth":
        return Entry(replace(BELLY, diameter=part.diameter), (), (), -1.1, False, 1000.0,
                     ("It enters belly first, like the ships of the test flights, with the drag and lift that the German Aerospace Center calculated for its shape and that fit two recorded flights.",
                      "At 1,000 m it turns upright and lights three engines, then two, then one; Cortexa counts them as one engine of adjustable thrust. The turning itself is not calculated."))
    if part.shell == "capsule" and world == "earth":
        k = math.sqrt(mass * (11318.9 / 12095.5) / APOLLO_MASS)
        shell = replace(CAPSULE, diameter=part.diameter, nose=4.694 * part.diameter / 3.9116)

        def round_(name: str, feet: float, area: float, n: int, height: float, opens: float) -> Chute:
            share = area / (math.pi * feet**2 / 4)
            return Chute(name, feet * FT * k, ((0, share), (1, share)), n, height=height, opens=opens)

        return Entry(shell, (round_("Drogue parachutes", 16.5, 114, 2, 24000 * FT, 1.0), round_("Main parachutes", 83.5, 4200, 3, 10500 * FT, 8.0)), (), -6.48, True, 0.0,
                     ("It enters like the capsule of Apollo 11, whose lift and drag were measured, at its own size and mass.", "The parachutes are sized so that it comes down as fast as the capsule of Apollo did."))
    if part.shell == "cone" and world == "mars":
        wide = M20_CHUTE * math.sqrt(mass / M20_MASS)
        return Entry(cone70(wide=part.diameter), (Chute("Parachute", wide, DISK_GAP_BAND, mach=1.8, opens=0.7),),
                     (Drop("Heat shield", mass * SHIELD, after=22.6, bare=True),), -16.1, False, 2200.0,
                     ("It enters like the shell of Perseverance, whose forces were measured, at its own size and mass.",
                      f"The parachute is {wide:.1f} m wide, so that it hangs as fast as that of Perseverance.",
                      "Heat shield and back shell weigh the same share of the entry mass as those of Perseverance."))
    place = {"earth": "the Earth", "mars": "Mars"}.get(world, world)
    raise CortexaError(f"{part.name} has no shell that can enter the air of {place}: a capsule comes down on the Earth, a blunt cone on Mars. "
                       "No measured figures of any other shape are in Cortexa, so none is calculated.")


def rockets(part: Part, exhaust: float = 1.0) -> Rockets:
    return Rockets(part.thrust, part.isp, least=part.least, exhaust=exhaust)
