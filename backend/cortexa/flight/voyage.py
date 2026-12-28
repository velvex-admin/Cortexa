"""One craft from the pad to its last place: launch, coast, burns, arrival, landing, stay, start and return, in one unbroken sum.

There is one clock, one state and one ledger of propellant. A step can only use what the steps before it left over. If something
does not suffice, the flight ends there, and it is said how much was missing.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core.errors import CortexaError
from cortexa.flight import bearing, broken, built, cislunar, coast, dock, orbits, ports, recover, space
from cortexa.flight.ascent import MOST_Q, SHAPE, SPIN, WEIGHT, Climb, Goal, Pad, blown, climb, gentle
from cortexa.flight.coast import RADIUS, Leg
from cortexa.flight.craft import BACK, Part, entry, rockets
from cortexa.flight.gravity import field as field_of
from cortexa.flight.halo import Halo
from cortexa.flight.landing import APOLLO, TOP, Descent, Fall, First, Gate, Layers, Rockets, brake, layers, settle, skip, spot, steer, through, zero
from cortexa.flight.meet import Meeting, lap, meet, normal
from cortexa.flight.sky import FRAMES, Sky, gm
from cortexa.flight.vehicle import G0, Stage, Vehicle

DAY = 86400.0
NAMES = {"earth": "the Earth", "moon": "the Moon", "mars": "Mars"}
LOW = {"earth": 200e3, "moon": 100e3, "mars": 250e3}
EQUATOR = {"earth": 6378136.6, "mars": 3396000.0}  # mean distance of the zero surface of the maps from the centre at the equator
FLOWN = {"earth": 20.5, "mars": 10.1}  # degrees flown from the top of the air to the ground
SAN_DIEGO = Pad("earth", 27.34852, -118.10181, 0.0)  # where Artemis I came down
RECOVERY = -165.0  # degrees east: open sea in the middle of the Pacific, between 50° north and 50° south
SPREAD = {"earth": (-5.5, 11.0), "mars": (-1.5, 1.5)}  # and how much shorter or longer steering can make it
KEPT_FOR_LANDING = 45e3  # kg: what a Starship keeps for the entry and the landing, with reserves (German Aerospace Center: 20 t and 36 t of reserves and residuals)
SEA_ENGINES = 0.45  # share of the thrust of a Starship that its three engines for sea level have
TURNING = 2400.0  # seconds after the last burn: on Apollo 11 the docking followed the departure burn after 40 minutes
LONG = 10 * DAY  # a longer stay in orbit is not summed turn by turn
J2 = {"earth": 1.08263e-3, "moon": 2.0327e-4, "mars": 1.95545e-3}  # flattening of the gravity fields, unnormalised (EGM2008, GRAIL, JGMRO-120F)
STAGE_LASTS = 8 * 3600.0  # seconds after lift-off in which the last stage of a rocket can still be used
STAGE_NOTE = "The last stage of the rocket is taken to work for 8 hours after lift-off: an assumption, because its propellant boils away or freezes and its batteries run out."
Tick = Callable[[float, str], None]
CHANGES = ("start", "orbit", "drop", "split", "docked", "joined")
WAIT_NOTE = "What boils away of a very cold propellant while the craft waits in orbit is not calculated, because no figures are published for these craft."
FILL_NOTE = "How long the propellant takes to flow across, how much boils away meanwhile, and whether both craft use the same propellant is not calculated."


class Short(CortexaError):
    """A part has less propellant than a step needs."""

    def __init__(self, part: str, what: str, need: float, have: float, speed: float) -> None:
        super().__init__(f"{what} needs {speed:,.0f} m/s. {part} would have to burn {need:,.0f} kg for it and has {max(have, 0):,.0f} kg: {need - have:,.0f} kg are missing.")
        self.part, self.need, self.have, self.speed = part, need, have, speed


SPARE = 0.01  # of the propellant of a stage that comes back: what may be taken from its reserve because of the wind. An assumption


@dataclass(slots=True)
class Voyage:
    """What came out. `stretches` are the pieces of the path; `ledger` tells who burnt what and why; `others` are craft that waited."""

    lift_off: float = 0.0  # seconds after the frozen moment
    stretches: list[dict[str, Any]] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)
    ledger: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    others: list[dict[str, Any]] = field(default_factory=list)
    climb: Climb | None = None
    planned: Climb | None = None  # the climb as it was planned, when another wind blew
    rocket: Vehicle | None = None
    pad: Pad | None = None
    ok: bool = True
    why: str = ""
    kind: str = ""  # "short", "path", "lift", "limit"
    marks: dict[str, Any] = field(default_factory=dict)
    homes: list[recover.Home] = field(default_factory=list)  # stages that came back


def site_way(sky: Sky, site: Pad) -> Callable[[float], np.ndarray]:
    way = site.place / np.linalg.norm(site.place)
    return lambda t: sky.turn(FRAMES[site.world], t).T @ way


class Pilot:
    """Carries a craft through the steps of a plan."""

    def __init__(self, astro: Astronomy, start: float, days: float, tick: Tick = lambda _a, _b: None) -> None:
        self.sky = Sky(astro, start, days * DAY)
        self.tick = tick
        self.out = Voyage()
        self.stack: list[Part] = []
        self.t = 0.0  # of the sky; lift-off is at self.out.lift_off
        self.world = "earth"
        self.state = np.zeros(6)  # about self.world, J2000
        self.ground: Pad | None = None  # standing there
        self.fresh: Callable[[float], tuple[float, np.ndarray]] | None = None  # just launched: the hour of launch is still free
        self.delays = np.zeros(1)  # the hours that may be chosen
        self.way: Leg | None = None  # the last piece of a transfer, past its lowest point
        self.waiting: dict[str, dict[str, Any]] = {}
        self.away: dict[str, dict[str, Any]] = {}  # craft of earlier flights at worlds not reached yet
        self.goal: Pad | None = None  # where a return is aimed at
        self.halo: Halo | None = None  # the halo orbit at the Moon, once a craft of this flight uses it
        self.inside = False  # whether this craft is in it now
        self.helpers: list[Part] = []  # the parts that go on with a burn when the one below them runs dry
        self.boiled = 0.0  # until when the loss from cold tanks is counted
        self.begin = 0.0  # when the last take-off from the Moon or Mars began
        self.bears: dict[str, Any] | None = None  # the walls of a rocket of the owner's own (D-119)
        self.ill: dict[str, Any] | None = None  # what is wrong with the craft in the step that is being flown (D-118)
        self.climbed = (0, 0, 0)  # stretches, events and entries of the ledger before it

    # -- the ledger ----------------------------------------------------------------------------------------------------------------
    @property
    def mass(self) -> float:
        return sum(p.mass for p in self.stack)

    def usable(self, p: Part) -> bool:
        return p.works and not (p.from_rocket and self.t - self.out.lift_off > STAGE_LASTS)

    def boil(self) -> None:
        """What has boiled out of very cold tanks since the last time."""
        for p in self.stack:
            since = max(self.boiled, self.out.lift_off)
            if p.boils and p.left > 0 and self.t > since:  # the share that the owner or a measurement states
                gone = min(p.boils * max(p.tank, p.propellant) * (self.t - since) / DAY, p.left)
                p.used += gone
                self.out.marks.setdefault("boiled", {})[p.name] = round(self.out.marks.get("boiled", {}).get(p.name, 0.0) + gone, 1)
        self.boiled = max(self.t, self.boiled)

    def note(self, kind: str, what: str, t: float | None = None, **more: Any) -> None:
        if kind in CHANGES:  # what the craft consists of from now on, from the bottom to the top
            more["stack"] = [p.name for p in self.stack]
        self.out.events.append({"t": round(float(self.t if t is None else t) - self.out.lift_off, 2), "kind": kind, "what": what, **more})

    def drop(self, part: Part, why: str = "", t: float | None = None) -> None:
        self.stack.remove(part)
        self.note("drop", f"{part.name} is left behind{why}.", t, name=part.name, mass_kg=round(part.mass, 1))

    def who(self, speed: float, what: str) -> Part:
        """The lowest part that can do this burn alone. What stands below it has done its work and is dropped."""
        if any(p.from_rocket and p.works for p in self.stack) and STAGE_NOTE not in self.out.notes:
            self.out.notes.append(STAGE_NOTE)
        if not any(self.usable(p) for p in self.stack):
            raise CortexaError(f"{what}: nothing on board has a working engine with propellant.")
        for i, p in enumerate(self.stack):
            above = sum(q.mass for q in self.stack[i + 1:]) + sum(q.mass for q in self.stack[:i] if q.stays)
            if self.usable(p) and p.speed(above) >= speed:
                for q in [q for q in self.stack[:i] if not q.stays]:
                    self.drop(q)
                return p
        best = max((p for p in self.stack if self.usable(p)), key=lambda p: p.speed(sum(q.mass for q in self.stack[self.stack.index(p) + 1:])))
        whole = best.mass + sum(q.mass for q in self.stack[self.stack.index(best) + 1:])
        raise Short(best.name, what, whole * (1 - math.exp(-speed / (best.isp * G0))), best.left, speed)

    def team(self, speed: float, what: str) -> tuple[Part, space.Power]:
        """Who does this burn. Where the lowest engine cannot do it alone, the parts above go on one after another, each when the one below
        it is empty: as transfer stages do, and as Orion did in April 2026 when the last stage of its rocket ran dry shortly before the end."""
        part, short = None, None
        first = next((p for p in self.stack if self.usable(p)), None)
        try:
            part = self.who(speed, what) if first is None or first.from_rocket or first.speed(sum(q.mass for q in self.stack[self.stack.index(first) + 1:])) >= speed else None
        except Short as e:
            short = e
        if part and not part.from_rocket:
            return part, part.engine
        part = part or first
        assert part
        row: list[Part] = []
        for p in self.stack[self.stack.index(part):]:
            if p.stays or not self.usable(p) or (part.from_rocket and len(row) == 2):
                break
            row.append(p)
        masses = [sum(q.mass for q in self.stack[self.stack.index(p) + 1:]) for p in row]
        rest = speed - sum(p.speed(m) for p, m in zip(row[:-1], masses[:-1], strict=True))
        if row[-1].speed(masses[-1]) < rest:
            raise short or Short(row[-1].name, what, (row[-1].mass + masses[-1]) * (1 - math.exp(-rest / (row[-1].isp * G0))), row[-1].left, speed)
        if len(row) == 1:
            return part, part.engine
        for q in [q for q in self.stack[:self.stack.index(part)] if not q.stays]:
            self.drop(q)
        self.helpers = row[1:]
        power: space.Power = row[-1].engine
        for p in reversed(row[:-1]):
            power = space.Team(p.engine, p.left, p.dry, power)
        return part, power

    def pay(self, part: Part, what: str, speed: float, burnt: float, seconds: float, t: float) -> None:
        speed, burnt, seconds = float(speed), float(burnt), float(seconds)
        self.out.ledger.append({"what": what, "part": part.name, "speed_ms": round(speed, 1), "burnt_kg": round(burnt, 1), "seconds": round(seconds, 1), "t": round(float(t) - self.out.lift_off, 1),
                                "left_kg": round(part.left - burnt, 1), "mass_kg": round(self.mass - burnt, 1), "spare_ms": 0.0})
        if burnt > part.left + 0.5:
            self.out.ledger.pop()
            raise Short(part.name, what, burnt, part.left, speed)
        part.used += burnt
        self.out.ledger[-1]["spare_ms"] = round(part.speed(sum(q.mass for q in self.stack[self.stack.index(part) + 1:])), 1)

    def burnt(self, part: Part, what: str, b: space.Burn) -> None:
        if self.ill:
            broken.burn(self, part, what, b, self.ill)
        t, rest, mass, row = float(b.leg.times[0]), b.speed, b.before, [part, *self.helpers]
        end = t + b.seconds
        for k, p in enumerate(row):
            own = p.speed(mass - p.mass)
            if rest <= own or k == len(row) - 1:
                self.pay(p, what, rest, mass - p.engine.after(mass, rest), end - t, t)
                self.note("burn", f"{what}: {p.name} fires for {_time(end - t)} and changes the speed by {rest:,.0f} m/s." if k == 0 else
                          f"{what}: {p.name} goes on for {_time(end - t)} and adds the last {rest:,.0f} m/s.", t, seconds=round(end - t, 1), speed=round(rest, 1), part=p.name)
                break
            burnt, seconds = p.left, p.left / p.engine.flow
            self.pay(p, what, own, burnt, seconds, t)
            self.note("burn", f"{what}: {p.name} {'fires' if k == 0 else 'goes on'} for {_time(seconds)}, until it is empty, and {'changes the speed by' if k == 0 else 'adds'} {own:,.0f} m/s.", t,
                      seconds=round(seconds, 1), speed=round(own, 1), part=p.name)
            t += seconds
            self.drop(p, ": it is empty", t)
            rest, mass = rest - own, mass - burnt - p.dry
        self.helpers = []

    # -- the drawing ------------------------------------------------------------------------------------------------------------------
    def draw(self, leg: Leg, kind: str, name: str, most: int = 2600, felt: Callable[[float], float] | None = None) -> None:
        """A piece of free path or a burn, as points close enough together that straight lines look round."""
        assert leg.solution
        times: list[float] = [float(leg.times[0])]
        for a, b, x, y in zip(leg.times[:-1], leg.times[1:], leg.states[:-1], leg.states[1:], strict=True):
            c = max(-1.0, min(1.0, float(x[:3] @ y[:3]) / float(np.linalg.norm(x[:3]) * np.linalg.norm(y[:3]))))
            d = max(-1.0, min(1.0, float(x[3:6] @ y[3:6]) / float(np.linalg.norm(x[3:6]) * np.linalg.norm(y[3:6]))))
            n = max(1, int(math.degrees(max(math.acos(c), math.acos(d))) / 2.5))
            times += list(np.linspace(a, b, n + 1)[1:])
        if len(times) > most:
            times = list(np.interp(np.linspace(0, len(times) - 1, most), np.arange(len(times)), times))
        s = np.array([leg.solution(t)[:6] for t in times])
        fine = 0 if float(np.abs(s[:, :3]).max()) > 1e9 else 1
        self.out.stretches.append({"world": leg.middle, "frame": "stars", "kind": kind, "name": name, "t": np.round(np.array(times) - self.out.lift_off, 4).tolist(),
                                   "path": np.round(s[:, :3], fine).tolist(), "v": np.round(s[:, 3:], 2).tolist(), "speed": np.round(np.linalg.norm(s[:, 3:], axis=1), 1).tolist(), "mass": round(self.mass, 1)}
                                  | ({"g": [round(felt(t) / G0, 3) for t in times]} if felt else {}))

    def fixed(self, state: np.ndarray, t: float, world: str) -> np.ndarray:
        """The state in the frame that turns with the world."""
        m = self.sky.turn(FRAMES[world], t)
        r = m @ state[:3]
        return np.concatenate([r, m @ state[3:6] - np.cross([0, 0, SPIN[world]], r)])

    def free(self, state: np.ndarray, t: float, world: str) -> np.ndarray:
        m = self.sky.turn(FRAMES[world], t)
        return np.concatenate([m.T @ state[:3], m.T @ (state[3:6] + np.cross([0, 0, SPIN[world]], state[:3]))])

    def orbit(self) -> dict[str, float]:
        p = space.extent(self.world, self.state[:3], self.state[3:], space.pole(self.sky, self.world, self.t))
        r = SHAPE[self.world][0]
        return {"low_m": round(p["low"] - r, 0), "high_m": round(p["high"] - r, 0) if math.isfinite(p["high"]) else -1.0, "inclination_deg": round(p["inclination"], 2), "period_s": round(p["period"], 0)}

    # -- craft from earlier flights -----------------------------------------------------------------------------------------------------
    def expect(self, name: str, craft: dict[str, Any]) -> None:
        """A craft that an earlier flight left behind. It takes its place when this flight comes to its world."""
        self.away[name] = craft
        self._arrived()

    def _arrived(self) -> None:
        """The craft of earlier flights at this world stand where they stood, seen from the ground of that world."""
        for name, c in list(self.away.items()):
            if c["world"] != self.world:
                continue
            del self.away[name]
            parts = [replace(p) for p in c["parts"]]
            if c.get("ground"):
                self.waiting[name] = {"world": self.world, "t": self.t, "ground": c["ground"], "parts": parts}
            else:
                self.waiting[name] = {"world": self.world, "t": self.t, "state": self.free(np.array(c["fixed"]), self.t, self.world), "parts": parts} | ({"halo": True} if c.get("halo") else {})

    def follow(self, ring: Halo) -> None:
        """Everything that waits in the halo orbit is on this path from now on."""
        self.halo = ring
        assert ring.leg.solution
        for c in self.waiting.values():
            if c.get("halo"):
                c["t"], c["state"] = self.t, np.asarray(ring.leg.solution(self.t))[:6]

    def resume(self, craft: dict[str, Any]) -> None:
        """Goes on with a craft that an earlier flight left behind."""
        self.stack = [replace(p) for p in craft["parts"]]
        self.world = craft["world"]
        if craft.get("ground"):
            self.ground = craft["ground"]
            self.state = self.free(np.concatenate([self.ground.place, np.zeros(3)]), self.t, self.world)  # type: ignore[union-attr]
        else:
            self.state = self.free(np.array(craft["fixed"]), self.t, self.world)
            if craft.get("halo"):
                cislunar.resume(self)
        self.out.pad = None
        self._arrived()
        self.note("start", f"The flight begins {'on the ground of' if self.ground else 'in orbit around'} {NAMES[self.world]}.")

    def left(self) -> dict[str, dict[str, Any]]:
        """What remains when the flight is over: craft in orbit or on the ground, as seen from the ground of their world."""
        out: dict[str, dict[str, Any]] = {}
        t = self.t
        if self.stack and (self.ground or math.isfinite(self.orbit()["period_s"]) and self.orbit()["high_m"] > 0):
            out[""] = {"world": self.world, "parts": self.stack} | ({"ground": self.ground} if self.ground else {"fixed": self.fixed(self.state, t, self.world).tolist(), "orbit": self.orbit()} | ({"halo": True} if self.inside else {}))
        for name, c in self.waiting.items():
            if c.get("ground"):
                out[name] = {"world": c["world"], "parts": c["parts"], "ground": c["ground"]}
                continue
            pole = space.pole(self.sky, c["world"], c["t"])
            if c.get("halo") and self.halo:
                c = {**c, "t": t, "state": cislunar.where(self.halo, t)}
            if t - c["t"] > 1 and math.isfinite(space.path(gm(c["world"]), c["state"][:3], c["state"][3:6], pole)["period"]):  # all of them as they stand at the end of the flight
                c = {**c, "t": t, "state": _drifted(c["world"], np.asarray(c["state"]), pole, t - c["t"])}
            q = space.extent(c["world"], np.asarray(c["state"][:3], float), np.asarray(c["state"][3:6], float), pole)
            base = SHAPE[c["world"]][0]
            out[name] = {"world": c["world"], "parts": c["parts"], "fixed": self.fixed(c["state"], c["t"], c["world"]).tolist(),
                         "orbit": {"low_m": round(q["low"] - base), "high_m": round(q["high"] - base), "inclination_deg": round(q["inclination"], 2), "period_s": round(q["period"])}} | ({"halo": True} if c.get("halo") else {})
        return out

    # -- steps ------------------------------------------------------------------------------------------------------------------------
    def launch(self, rocket: Vehicle, pad: Pad, craft: list[Part], goal: Goal, *, again: bool = True, ship: dict[str, Any] | None = None, back: list[recover.Plan] | None = None, day: Any = None, made: dict[str, Any] | None = None) -> None:
        """From the ground into an orbit. What is left in the last stage stays on the ledger. `ship`: the last stage is itself a craft and keeps working."""
        self.tick(0.05, "Climbing to orbit")
        self.out.rocket, self.out.pad = rocket, pad
        load = sum(p.mass for p in craft) if craft else rocket.payload
        rocket = replace(rocket, payload=load)
        self.out.rocket = rocket
        if back:
            c, rocket, self.out.homes = recover.climb(rocket, pad, goal, back, again=again, tick=self.tick)
            self.out.rocket = rocket
            for h in self.out.homes:
                s = rocket.stages[h.plan.stage]
                if h.out.ok:
                    self.out.notes.append(f"{s.name}: {h.out.used:,.0f} kg of propellant stay in its tanks for the way back. Without a return they would carry more payload.")
                else:
                    self.out.notes.append(f"{s.name}: no way back was found that ends softly at the landing place. It falls and is lost.")
                    self.out.marks.setdefault("lost", []).append(s.name)
            self.out.homes = [h for h in self.out.homes if h.out.ok]
        else:
            c = gentle(rocket, pad, goal, again=again)
        if c.fitted and pad.world == "earth":  # a stage that stops early: the same rocket, flown otherwise
            rocket = self.out.rocket = c.fitted
            c.fitted = None
        flown = made is not None and c.state is not None and c.ok and not c.fitted
        if flown or day is not None and day is not pad.wind and c.state is not None and c.ok:
            self.tick(0.8, "Flying it as it was built" if flown else "Flying it in the wind of the day")
            self.out.planned = c
            if flown:
                assert made is not None
                rocket = self.out.rocket = built.apply(rocket, made)
                c = built.fly(c, rocket, day, stuck=bool(made.get("stuck")))
                if (end := made.get("ends")) and (at := built.moment(c, end, rocket)) is not None:
                    c = built.break_off(c, at, str(end.get("kind", "broke")), str(end.get("why") or f"All signals end {at:,.0f} s after lift-off."))
                if made.get("no_landing") and self.out.homes:
                    for h in self.out.homes:
                        self.out.marks.setdefault("lost", []).append(rocket.stages[h.plan.stage].name)
                    self.out.homes = []
            else:
                c = blown(c, day)
            if self.out.homes and (c.ok or flown and c.series):
                kept = {h.plan.stage: h.out.used for h in self.out.homes}
                self.out.homes = [h for h in recover.blown(self.out.homes, c, rocket, pad.world, day)]
                for i in set(kept) - {h.plan.stage for h in self.out.homes}:  # the flight ended before it was let go
                    self.out.marks.setdefault("lost", []).append(rocket.stages[i].name)
                for h in self.out.homes:
                    s, more = rocket.stages[h.plan.stage], h.out.used - kept[h.plan.stage]
                    if not h.out.ok or more > SPARE * rocket.stages[h.plan.stage].propellant:
                        self.out.notes.append(f"{s.name}: in this wind its way back " + (f"takes {more:,.0f} kg more than planned. That is more than a reserve of one percent of its tanks; it is lost." if h.out.ok else "does not end softly at the landing place. It is lost."))
                        self.out.marks.setdefault("lost", []).append(s.name)
                        h.out.ok = False
                    elif abs(more) > 50:
                        self.out.notes.append(f"{s.name}: the wind makes its way back {abs(more):,.0f} kg of propellant {'dearer' if more > 0 else 'cheaper'}.")
                self.out.homes = [h for h in self.out.homes if h.out.ok]
        if (bears := self.bears) and c.series:  # a rocket of the owner's own, whose walls are known
            rows = bearing.bears(c, rocket, bears["walls"], bears["tall"], pad.world)
            self.out.marks["walls"] = bearing.told(rows)
            sound = {int(k): float(x["wall"]) for k, x in ((made or {}).get("stages") or {}).items() if x.get("wall")}
            if (hit := bearing.gives_way(rows, c.series["t"], sound)) and hit["at"] < c.end - 0.01:
                said = f"The wall of “{hit['name']}” {'buckles' if hit['kind'] == 'buckled' else 'tears'} {hit['at']:,.0f} s after lift-off."
                c = built.break_off(c, hit["at"], hit["kind"], said + (" It bore more than NASA's guide allows for such a wall; how much more it stands, only the test of a built one tells." if hit["kind"] == "buckled" else " The pressure in the tank was higher than its metal bears."))
                for h in self.out.homes:
                    self.out.marks.setdefault("lost", []).append(rocket.stages[h.plan.stage].name)
                self.out.homes = []
            for x in rows:
                if x["buckling"] > 1 or x["bursting"] > 1 / 1.25:
                    what, share = ("buckling", x["buckling"]) if x["buckling"] > 1 else ("bursting", x["bursting"])
                    self.out.notes.append(f"{x['name']}: its wall of {x['skin_mm']:.1f} mm is loaded with {share * 100:.0f} percent of what {'NASA’s guide allows' if what == 'buckling' else 'its metal bears'} against {what}. Choose a greater strength margin or another metal.")
        self.out.climb = c
        if c.note:
            self.out.notes.append(c.note)
        if c.peak_q > 1.02 * MOST_Q:
            self.out.notes.append(f"The air presses with up to {c.peak_q / 1000:.0f} kPa. NASA's design office keeps new rockets below 38 kPa (800 pounds per square foot); this one would have to be built stronger. "
                                  "Whether it withstands the pressure is not calculated.")
        if c.peak_g > 5.05:
            self.out.notes.append(f"The load rises to {c.peak_g:.1f} times the weight on Earth, because the engines cannot run slowly enough for so little mass. NASA's design office plans with 5 at most; rocket and cargo would have to be built for more.")
        if c.fitted:
            rocket = self.out.rocket = c.fitted
        if c.state is None or not c.ok:
            self.out.ok, self.out.why, self.out.kind = False, c.why, c.kind or "path"
            if back and self.out.kind == "short":
                self.out.why += " A stage that lands on a ship, or is used up, leaves more for the climb."
            if c.state is None:
                return
        last = rocket.last
        top = Part(last.name, last.dry * last.count + (last.propellant - last.usable) * last.count, 0.0, last.thrust * last.count, last.isp, from_rocket=True, basis=last.basis)
        carried = load + (rocket.fairing if not any(e["kind"] == "fairing off" for e in c.events) else 0.0)
        top.propellant = max(c.mass - carried - top.dry, 0.0)
        top.tank = last.propellant * last.count
        if ship:
            top = replace(top, name=str(ship.get("name") or top.name)[:60], from_rocket=False, look=str(ship.get("look") or "service")[:20], least=float(ship.get("least") or top.least), boils=float(ship.get("boils") or 0.0), model=str(ship.get("model") or "")[:80], basis=str(ship.get("basis") or top.basis))
            if rocket.entry.startswith("starship"):  # it can come home on its belly
                top = replace(top, shell="belly", diameter=9.0)
        self.stack = [top, *craft] if craft or load <= 0 else [top, Part("Cargo", load)]
        self.world = pad.world
        assert c.state is not None
        frozen = c.state  # the frame of the ground as it stood at lift-off

        def start(delay: float) -> tuple[float, np.ndarray]:
            m = self.sky.turn(FRAMES[pad.world], delay)
            return delay + c.end, np.concatenate([m.T @ frozen[:3], m.T @ frozen[3:]])

        self.t, self.state = start(0.0)
        self.fresh = start
        if not c.ok:
            return
        self.note("orbit", "The engine stops: orbit is reached.", c.end)
        if made and made.get("no_restart"):
            top.dead = True
            if c.second > 0.5:
                self.out.ok, self.out.kind = False, "limit"
                self.out.why = f"The engine of “{top.name}” does not light for its second burn. The craft stays in the orbit it has."
                return
        if c.second > 0.5:
            self._round_off(top, SHAPE[pad.world][0] + goal.height, start)

    def _round_off(self, part: Part, height: float, start: Callable[[float], tuple[float, np.ndarray]]) -> None:
        """The second burn of the last stage, at the highest point of the first orbit."""
        t, s = start(0.0)
        way, b = space.shape(self.sky, self.world, s, t, self.mass, part.engine, height, at="highest", after=-250.0)
        cut = float(b.leg.times[-1])
        end = b.leg.states[-1]

        def later(delay: float) -> tuple[float, np.ndarray]:
            turn = self.sky.turn(FRAMES[self.world], delay).T @ self.sky.turn(FRAMES[self.world], 0.0)
            return cut + delay, np.concatenate([turn @ end[:3], turn @ end[3:6]])

        self.burnt(part, "Rounding off the orbit", b)
        self.t, self.state, self.fresh = cut, end[:6], later
        self.draw(way, "coast", "Coasting up to the full height")
        self.draw(b.leg, "burn", "Rounding off the orbit", felt=b.felt)

    def _launch_at(self, delay: float) -> None:
        """The moment of launch is now known: everything drawn so far turns with the world."""
        if not delay:
            return
        turn = self.sky.turn(FRAMES["earth"], delay).T @ self.sky.turn(FRAMES["earth"], 0.0)
        for s in self.out.stretches:
            if s["frame"] == "stars":
                s["path"] = np.round(np.array(s["path"]) @ turn.T, 1).tolist()
                if "v" in s:
                    s["v"] = np.round(np.array(s["v"]) @ turn.T, 2).tolist()
        self.out.lift_off = delay

    def leave(self, target: str, *, days: float, height: float = 0.0, inclination: float = 90.0, site: Pad | None = None, straight_down: bool = False,
              stay: bool = True, high: float | None = None, to: str = "", aim: space.Aim | None = None) -> None:
        """To the Moon or Mars. With `site` the path is laid over that place; `straight_down`: into the air of Mars without an orbit.
        `stay`: the craft will brake there, into an orbit whose far side is `high`. `to`: a craft that waits there; the launch is then
        put on the day on which the way leads into its orbit. `aim`: how to pass, if that is known already."""
        self.world_needs("earth")
        g, r = gm("earth"), float(np.linalg.norm(self.state[:3]))
        name = NAMES[target]
        self.tick(0.25, f"Finding the way to {name}")
        if target == "moon":
            far = float(np.linalg.norm(self.sky.relative("moon", "earth", self.t + days * DAY)))
            found = orbits.reach(g, r, far, days * DAY)
            if found is None:
                raise CortexaError("That is too slow for the way to the Moon.")
            about, fast = found[0] - math.sqrt(g / r), 850.0
        else:
            a, b = self.sky.state("earth", "sun", self.t), self.sky.state("mars", "sun", self.t + days * DAY)
            v1, v2 = orbits.lambert(gm("sun"), a[:3], b[:3], np.array([days * DAY]))
            s = v1[0] - a[3:]
            fast = float(np.linalg.norm(v2[0] - b[3:]))
            if not np.isfinite(s).all():
                raise CortexaError("No path to Mars takes that many days.")
            about = math.sqrt(float(s @ s) + 2 * g / r) - math.sqrt(g / r)
        what = f"Leaving for {name}"
        part, engine = self.team(about, what)
        height = height or LOW[target]
        if stay and not straight_down and aim is None:
            height += self.higher(target, height, high, fast, part)
        if self.fresh is None:
            self._await(target, days)
        aim = aim or self._aim(target, height, inclination, site, straight_down)
        free, wait = self.fresh, 0.0
        go = space.to_moon if target == "moon" else space.to_mars
        if to:
            wait, aim = self._same_plane(to, target, days, aim)
        L = go(self.sky, (lambda d: free(d + wait)) if free else (lambda _d: (self.t, self.state)), self.mass, engine, days=days, aim=aim, ground=free is not None)
        if free:
            self._launch_at(L.delay + wait)
        self.fresh = None
        self.draw(L.park, "coast", "Once more round the Earth")
        self.burnt(part, what, L.burn)
        self.draw(L.burn.leg, "burn", what, felt=L.burn.felt)
        for leg in L.way:
            if leg is L.way[-1]:
                leg = _until(leg, L.closest_at)
            self.draw(leg, "coast", f"On the way to {name}")
        self.t = L.closest_at
        way = L.way[-1]
        assert way.solution
        self.world, self.state, self.way = target, way.solution(self.t)[:6], way
        self.out.marks["passing"] = {"closest_m": None if straight_down else round(L.found.closest - SHAPE[target][0], 0), "arrival_ms": round(float(np.linalg.norm(L.found.far)), 1), "days": round(float(self.t - L.burn.leg.times[-1]) / DAY, 3)}
        self._arrived()
        if part.from_rocket and part in self.stack:
            self.drop(part, ": it has done its part and flies on alone", float(L.burn.leg.times[-1]) + 600.0)

    def _await(self, target: str, days: float) -> None:
        """An orbit that already stands cannot be turned to where the way begins: the craft waits until the other world crosses its plane.
        The plane turns with the flattening of the Earth, and the Moon crosses it about every nine days."""
        k, most = space.pole(self.sky, "earth", self.t), {"moon": 12, "mars": 30}[target]

        def off(wait: float) -> float:
            s = _drifted("earth", self.state, k, wait)
            n = np.cross(s[:3], s[3:])
            far = space.ahead(self.sky, target, self.t + wait, days)
            return math.degrees(math.asin(float(n @ far) / float(np.linalg.norm(n) * np.linalg.norm(far))))

        now = off(0.0)
        spare = 0.45 if target == "moon" else 0.05  # days: the exact turn is chosen afterwards
        waits = np.arange(0, most * 8 + 1) * DAY / 8
        angles = np.array([now, *(off(float(w)) for w in waits[1:])])
        turns = np.nonzero(angles[:-1] * angles[1:] <= 0)[0]
        if turns.size:
            i = int(turns[0])
            wait = float(waits[i] + (waits[i + 1] - waits[i]) * angles[i] / (angles[i] - angles[i + 1]))
        else:
            i = int(np.argmin(np.abs(angles)))
            wait = float(waits[i])
            if abs(angles[i]) > 5:
                raise CortexaError(f"The plane of this orbit does not point to {NAMES[target]} within {most} days: at best {abs(angles[i]):.0f}° are missing. Begin from an orbit with another inclination, or launch directly.")
        wait = max(wait - spare * DAY, 0.0)
        if wait < 0.2 * DAY:
            return
        self.note("waits", f"{NAMES[target][0].upper() + NAMES[target][1:]} lies {abs(now):.0f}° beside the plane of this orbit. The craft waits {wait / DAY + spare:.1f} days until it crosses the plane.", self.t, days=round(wait / DAY, 2), beside=round(abs(now), 1))
        self.rest(wait, f"Waiting until {NAMES[target]} crosses the plane of the orbit")
        if WAIT_NOTE not in self.out.notes:
            self.out.notes.append(WAIT_NOTE)

    def around(self, *, height: float, days: float = 3.05) -> None:
        """Round the Moon and home without another burn: the free return of Apollo 8 to 13 and of Artemis II. The height at which the
        craft passes the Moon decides how long the way must take, so that the Moon itself throws the craft back into the air of the Earth."""
        self.world_needs("earth")
        self.tick(0.2, "Finding the way round the Moon")
        what = "Leaving for the Moon"
        part, engine = self.team(3120.0, what)
        radius, top = SHAPE["moon"][0] + height, RADIUS["earth"] + TOP["earth"]
        axis = space.pole(self.sky, "earth", self.t)
        free = self.fresh
        shell = self._shell("earth")
        slope = math.radians(-entry("earth", shell, shell.mass).slope)

        def attempt(x: np.ndarray) -> tuple[np.ndarray, space.Leave, list[Leg]]:
            """What the return lacks of the right turning about the Earth: forwards, as near to the equator as it can be, and just low enough."""
            L = space.to_moon(self.sky, free or (lambda _d: (self.t, self.state)), self.mass, engine, days=float(x[0]), aim=space.Aim(radius, roll=float(x[1])), ground=free is not None)
            way = L.way[-1]
            assert way.solution
            legs = coast.fly(self.sky, "moon", way.solution(L.closest_at)[:6], L.closest_at, L.closest_at + 9 * DAY, until_low="earth", floor=-1.6e6)
            f, s = legs[-1].states[0], legs[-1].states[-1]
            if legs[-1].middle != "earth":
                raise CortexaError("Passing the Moon at that height does not lead back to the Earth.")
            u = f[:3] / float(np.linalg.norm(f[:3]))
            n = axis - float(axis @ u) * u
            n /= np.linalg.norm(n)
            h = np.cross(s[:3], s[3:6])
            energy = float(s[3:6] @ s[3:6]) / 2 - gm("earth") / float(np.linalg.norm(s[:3]))
            low = orbits.lowest_for(gm("earth"), energy, top, slope)
            return np.array([float(h @ n) - math.sqrt(2 * low * low * (energy + gm("earth") / low)), float(h @ np.cross(u, n))]) / 1e9, L, legs

        x = np.array([days + 5.0e-8 * height, 0.12])
        fb = attempt(x)
        jac = np.stack([attempt(x + d)[0] - fb[0] for d in np.diag([0.02, 0.02])], 1) / 0.02
        for k in range(14):
            if float(np.abs(fb[0]).max()) < (0.004 if k < 3 else 0.015):  # five kilometres in the lowest point are 0.03 here
                break
            self.tick(min(0.22 + 0.02 * k, 0.4), "Finding the way round the Moon")
            step = np.linalg.solve(jac, -fb[0])
            step *= min(1.0, 0.3 / float(np.abs(step).max()))
            x = x + step
            if not 2.3 < x[0] < 6.0:
                raise CortexaError("Passing the Moon at that height does not lead back to the Earth without another burn. Choose a height between about 100 and 10,000 km.")
            old, fb = fb[0], attempt(x)
            jac += np.outer(fb[0] - old - jac @ step, step) / float(step @ step)
        else:
            raise CortexaError("No free return was found for that height.")
        _, L, legs = fb
        if free:
            self._launch_at(L.delay)
        self.fresh = None
        self.draw(L.park, "coast", "Once more round the Earth")
        self.burnt(part, what, L.burn)
        self.draw(L.burn.leg, "burn", what, felt=L.burn.felt)
        for leg in L.way:
            self.draw(_until(leg, L.closest_at) if leg is L.way[-1] else leg, "coast", "On the way to the Moon")
        way = L.way[-1]
        assert way.solution
        near = float(np.linalg.norm(way.solution(L.closest_at)[:3])) - SHAPE["moon"][0]
        self.note("passing", f"The craft passes the far side of the Moon, {near / 1000:,.0f} km above the ground.", L.closest_at, height=round(near))
        if part.from_rocket and part in self.stack:
            self.drop(part, ": it has done its part and flies on alone", float(L.burn.leg.times[-1]) + 600.0)
        far = 0.0
        for leg in legs:
            self.draw(leg, "coast", "On the way home")
            for t in np.linspace(leg.times[0], leg.times[-1], 60):
                assert leg.solution
                far = max(far, float(np.linalg.norm(leg.solution(t)[:3] + (0 if leg.middle == "earth" else self.sky.relative("moon", "earth", t)))))
        self.out.marks["passing"] = {"closest_m": round(near), "days": round(float(L.closest_at - L.burn.leg.times[-1]) / DAY, 3), "farthest_m": round(far)}
        self.way = legs[-1]
        t1, s1 = space.entry_point([self.way], TOP["earth"])
        n = np.cross(s1[:3], s1[3:6])
        u = _spin(s1[:3] / float(np.linalg.norm(s1[:3])), n / np.linalg.norm(n), math.radians(FLOWN["earth"]))
        u = self.sky.turn(FRAMES["earth"], t1 + 800.0) @ u
        self.world, self.t, self.state = "earth", t1, s1[:6]
        self.goal = Pad("earth", math.degrees(math.atan2(u[2], math.hypot(u[0], u[1]) * 0.99330562)), math.degrees(math.atan2(u[1], u[0])), 0.0)
        self.out.notes.append("On a free return the place of landing follows from the path. Real flights choose the hour of launch and small corrections on the way so that it lies in the sea.")

    def world_needs(self, world: str) -> None:
        if self.ground:
            raise CortexaError("The craft stands on the ground: it must take off first.")
        if self.world != world:
            raise CortexaError(f"The craft is at {NAMES[self.world]}, not at {NAMES[world]}.")

    def _aim(self, target: str, height: float, inclination: float, site: Pad | None, straight_down: bool) -> space.Aim:
        if straight_down:
            assert site
            return self._down(target, site)
        radius = SHAPE[target][0] + height
        if site:
            way = site_way(self.sky, site)
            return space.Aim(radius, place=lambda t: way(t + 14400.0), turn=-1 if target == "moon" else 1)
        return space.Aim(radius, inclination)

    def _same_plane(self, name: str, target: str, days: float, aim: space.Aim) -> tuple[float, space.Aim]:
        """The day of launch on which the way to the Moon comes in along the orbit of a craft that waits there: in its plane and with
        the lowest point on the same side."""
        other = self.away.get(name)
        if other is None or other.get("ground") or other["world"] != target:
            raise CortexaError(f"No craft called {name} waits in orbit around {NAMES[target]}.")
        if self.fresh is None or target != "moon":
            raise CortexaError("The day can only be chosen for a launch from the Earth to the Moon.")
        g, fixed = gm(target), np.array(other["fixed"])

        def state(t: float) -> np.ndarray:
            """Where it stands when this craft arrives: as it stood before, seen from the ground of the Moon (`_arrived`)."""
            return self.free(fixed, t, target)

        r0 = float(np.linalg.norm(self.state[:3]))
        best: tuple[float, float] | None = None
        for d in np.arange(0.0, 28.0, 0.125):
            s = state(self.t + (d + days) * DAY)
            flat = normal(s)
            lean = np.cross(s[3:6], np.cross(s[:3], s[3:6])) / g - s[:3] / np.linalg.norm(s[:3])  # towards its lowest point, as long as the orbit is stretched
            m = self.sky.state("moon", "earth", self.t + (d + days) * DAY)
            far = float(np.linalg.norm(m[:3]))
            found = orbits.reach(gm("earth"), r0, far, days * DAY)
            if found is None:
                raise CortexaError("That is too slow for the way to the Moon.")
            side = r0 * found[0] / far
            out = math.sqrt(max(found[0] ** 2 - 2 * gm("earth") * (1 / r0 - 1 / far) - side**2, 0.0))
            n = np.cross(m[:3], m[3:])
            v = out * m[:3] / far + side * np.cross(n / np.linalg.norm(n), m[:3] / far) - m[3:]
            way = v / np.linalg.norm(v)
            beside = math.degrees(abs(math.asin(float(flat @ way))))
            own = flat - (flat @ way) * way
            own /= np.linalg.norm(own)
            open_ = math.acos(-1 / (1 + aim.closest * float(v @ v) / g))
            low = -way * math.cos(open_) + np.cross(own, -way) * math.sin(open_)
            turned = math.degrees(math.acos(max(-1.0, min(1.0, float(low @ lean) / max(float(np.linalg.norm(lean)), 1e-9))))) * float(np.linalg.norm(lean))
            cost = beside + turned + 0.3 * d
            if best is None or cost < best[0]:
                best = (cost, float(d))
        assert best
        wait = max(best[1] - 0.25, 0.0) * DAY  # of the two moments of each day the nearer one is taken
        if wait > DAY:
            self.note("waits", f"The launch waits {best[1]:.0f} days, until the way to the Moon leads into the orbit of {name}.")
        return wait, replace(aim, place=None, angle=None, found=None, flat=lambda t: normal(state(t)))

    def higher(self, target: str, height: float, high: float | None, fast: float, gone: Part | None) -> float:
        """How much higher than `height` to pass, because the orbit sinks during a long burn."""
        stack = [p for p in self.stack if p is not gone] if gone and gone.from_rocket else self.stack
        base = SHAPE[target][0]
        x = 0.0
        for _ in range(4):
            x = self._braking(target, height + x, high, fast, stack)[2] if stack else 0.0
        return x if x > 0.002 * base else 0.0

    def _down(self, world: str, site: Pad | None) -> space.Aim:
        """Aiming an entry: the lowest point follows from the slope at the top of the air; the arrival hour from where the place then is."""
        shell = self._shell(world)
        e = entry(world, shell, self._entering(shell))
        top = RADIUS[world] + TOP[world]
        g = gm(world)
        flown = {"angle": math.radians(FLOWN[world]), "seconds": 420.0 if world == "mars" else 900.0}
        spread = SPREAD[world]
        if e.long:
            flown, spread = {"angle": math.radians(e.long.flown), "seconds": e.long.seconds}, e.long.spread
        way = site_way(self.sky, site) if site else None
        first = 4.5e6 if world == "mars" else -1.05e6  # energy of a usual arrival, for the first guess of the lowest point
        slope = math.radians(-e.slope)

        def angle(energy: float) -> float:
            return orbits.sweep(g, energy, orbits.lowest_for(g, energy, top, slope), top) + flown["angle"]

        return space.Aim(orbits.lowest_for(g, first, top, slope), place=(lambda t: way(t + flown["seconds"] - 100.0)) if way else None, turn=0, angle=angle, over=angle(first) > math.pi, spread=tuple(math.radians(x) for x in spread))  # type: ignore[arg-type]

    def _shell(self, world: str) -> Part:
        want = "cone" if world == "mars" else "capsule"
        p = next((p for p in reversed(self.stack) if p.shell == want), None)
        if p is None and world == "earth":
            p = next((p for p in reversed(self.stack) if p.shell == "belly"), None)
        if p is None:
            raise CortexaError(f"Nothing on board can enter the air of {NAMES[world]}: a part with a {'blunt cone' if want == 'cone' else 'capsule'} is needed.")
        return p

    def _entering(self, shell: Part) -> float:
        """What goes into the air: a capsule alone, a cone with everything it holds."""
        return shell.mass if shell.shell == "capsule" else shell.mass + sum(p.mass for p in self.stack[self.stack.index(shell) + 1:])

    def _braking(self, world: str, height: float, high: float | None, fast: float, stack: list[Part]) -> tuple[Part, float, float]:
        """Which part brakes, into which far side (from the centre), and how much higher the craft must pass so that the near end of
        the orbit ends at `height`. A weak engine first goes into a long orbit, as the probes at Mars did, and lowers it later."""
        base, g = SHAPE[world][0], gm(world)
        low = base + height
        fars = [base + high] if high else [base + x for x in (max(height + 200e3, 300e3), 2e6, 5e6, 10e6, *((20e6, 45e6, 80e6) if world == "mars" else ()))]
        v = math.sqrt(fast**2 + 2 * g / low)
        best: tuple[Part, float, float] | None = None
        for far in fars:
            speed = v - math.sqrt(2 * g * (1 / low - 1 / (low + far)))
            for i, p in enumerate(stack):
                whole = p.mass + sum(q.mass for q in stack[i + 1:])
                if not p.works or p.speed(whole - p.mass) < speed:
                    continue
                seconds, sink = space.sinking(world, low, fast, far, whole, p.engine)
                if best is None or sink < best[2]:
                    best = p, far, sink
                if seconds < 900 and sink < 0.05 * low:
                    return p, far, sink
                break
        if best is None:  # nothing on board suffices: the arrival itself will say how much is missing
            p = max((p for p in stack if p.works), key=lambda p: p.left, default=stack[-1])
            return p, fars[-1], 0.0
        return best

    def stop(self, *, height: float | None = None, high: float | None = None) -> None:
        """Braking into orbit at the lowest point. A round orbit takes two or more burns, as those of Apollo, Chang'e and the Mars
        probes: the first leaves the far side high, the others bring it down."""
        world, name = self.world, NAMES[self.world]
        self.tick(0.5, f"Going into orbit around {name}")
        if self.way is None:
            raise CortexaError(f"The craft is not arriving at {name}.")
        base, g = SHAPE[world][0], gm(world)
        r = float(np.linalg.norm(self.state[:3]))
        height = height or r - base
        fast = math.sqrt(max(float(self.state[3:] @ self.state[3:]) - 2 * g / r, 0.0))
        _, far, _ = self._braking(world, height, high, fast, self.stack)
        speed = float(np.linalg.norm(self.state[3:])) - math.sqrt(2 * g * (1 / r - 1 / (r + far)))
        what = f"Braking into orbit around {name}"
        part = self.who(speed, what)
        b = space.capture(self.sky, world, self.way, self.t, self.mass, part.engine, far)
        self.cut(float(b.leg.times[0]), self.way)
        self.burnt(part, what, b)
        self.draw(b.leg, "burn", what, felt=b.felt)
        self.t, self.state, self.way = float(b.leg.times[-1]), b.leg.states[-1][:6], None
        if self.orbit()["low_m"] < {"moon": 15e3, "mars": 120e3, "earth": 140e3}[world]:
            raise CortexaError(f"The engine of {part.name} is too weak: braking takes {_time(b.seconds)}, and in that time the orbit sinks too low.")
        if not high:
            self.round_off(height)
        self.out.marks["orbit"] = self.orbit()

    def round_off(self, height: float) -> None:
        """Brings the far side down to `height`, in burns of at most a quarter of an hour, each at the lowest point."""
        g, base = gm(self.world), SHAPE[self.world][0]
        for k in range(12):
            now = self.orbit()
            if now["high_m"] - height < 8e3:
                return
            low, high = base + now["low_m"], base + now["high_m"]
            v = math.sqrt(2 * g * (1 / low - 1 / (low + high)))
            whole = v - math.sqrt(2 * g * (1 / low - 1 / (low + base + height)))
            part = self.who(whole, "Rounding off the orbit")
            step = min(whole, part.isp * G0 * math.log(self.mass / max(self.mass - part.engine.flow * 900.0, 1.0)))
            other = base + height if step >= whole else 1 / (1 / low - (v - step) ** 2 / (2 * g)) - low
            self.move(other, "Rounding off the orbit" if step >= whole else "Lowering the far side", at="lowest", after=now["period_s"] * (1.0 if k == 0 else 0.0))

    def move(self, other: float, what: str, *, at: str = "lowest", after: float = 0.0) -> None:
        """A burn at the lowest (or highest) point that moves the other side of the orbit to a distance from the centre."""
        now = space.path(gm(self.world), self.state[:3], self.state[3:], space.pole(self.sky, self.world, self.t))
        r = now["low" if at == "lowest" else "high"]
        g = gm(self.world)
        speed = abs(math.sqrt(2 * g * (1 / r - 1 / (r + other))) - math.sqrt(2 * g * (1 / r - 1 / (now["low"] + now["high"]))))
        if speed < 0.5:
            return
        part = self.who(speed, what)
        way, b = space.shape(self.sky, self.world, self.state, self.t, self.mass, part.engine, other, at=at, after=after)
        self.draw(way, "coast", f"In orbit around {NAMES[self.world]}")
        self.burnt(part, what, b)
        self.draw(b.leg, "burn", what, felt=b.felt)
        self.t, self.state = float(b.leg.times[-1]), b.leg.states[-1][:6]

    def cut(self, t: float, way: Leg) -> None:
        """The last piece drawn ends at the moment `t` instead."""
        assert way.solution
        s, y = self.out.stretches[-1], way.solution(t)
        k = next((i for i, x in enumerate(s["t"]) if x >= t - self.out.lift_off - 0.005), len(s["t"]))
        s["v"] = [*s["v"][:k], np.round(y[3:6], 2).tolist()]
        s["t"], s["path"], s["speed"] = [*s["t"][:k], round(t - self.out.lift_off, 4)], [*s["path"][:k], np.round(y[:3], 1).tolist()], [*s["speed"][:k], round(float(np.linalg.norm(y[3:6])), 1)]

    # -- several craft --------------------------------------------------------------------------------------------------------------------
    def split(self, names: list[str], keep: str) -> None:
        """The parts named fly on alone. The others stay in this orbit under the name `keep`."""
        if self.ground:
            raise CortexaError("On the ground nothing can wait in orbit.")
        going = [p for p in self.stack if p.name in names]
        missing = [n for n in names if n not in {p.name for p in going}]
        if missing:
            raise CortexaError(f"{missing[0]} is not on board.")
        stay = [p for p in self.stack if p not in going]
        if not stay:
            raise CortexaError("Nothing would stay behind.")
        self.waiting[keep] = {"world": self.world, "t": self.t, "state": self.state.copy(), "parts": stay} | ({"halo": True} if self.inside else {})
        self.stack = going
        self.note("split", f"{' and '.join(p.name for p in going)} undock{'s' if len(going) == 1 else ''}. {keep} stays in orbit.", name=keep)

    def cast(self, names: list[str]) -> None:
        for n in names:
            p = next((p for p in self.stack if p.name == n), None)
            if p is None and n == "Cargo":
                continue  # it flies empty
            if p is None:
                raise CortexaError(f"{n} is not on board.")
            if len(self.stack) == 1:
                raise CortexaError("Nothing would be left of the craft.")
            self.drop(p)

    def fill(self, giver: str, into: str, *, kg: float | None = None, keep: float = 0.0, times: int = 1) -> None:
        """Propellant passes from one docked part to another. `times`: as many equal tankers did the same; only this one is calculated."""
        a, b = (next((p for p in self.stack if p.name == n), None) for n in (giver, into))
        if a is None or b is None or a is b:
            raise CortexaError(f"{giver if a is None else into} is not docked with this craft." if a is not b else "Propellant passes from one part to another.")
        spare, room = max(a.left - keep, 0.0), b.tank - b.left
        have = spare * times
        amount = min(have, room) if kg is None else kg
        if amount > have + 0.5:
            raise CortexaError(f"{a.name} can give {spare:,.0f} kg{f' on each of {times} flights' if times > 1 else ''}: {amount - have:,.0f} kg are missing.")
        if amount > room + 0.5:
            raise CortexaError(f"The tanks of {b.name} hold {b.tank:,.0f} kg and have room for {room:,.0f} kg. {amount:,.0f} kg do not fit.")
        if amount < 1:
            raise CortexaError(f"{a.name} has no propellant to give." if have < 1 else f"The tanks of {b.name} are full.")
        a.used += min(amount, spare)
        b.propellant = b.left + amount
        b.used = 0.0
        self.fresh = None
        self.note("filled", f"{amount:,.0f} kg of propellant pass from {a.name} to {b.name}{f', brought by {times} equal flights of which this one is calculated' if times > 1 else ''}. It now holds {b.left:,.0f} kg.",
                  name=b.name, giver=a.name, kg=round(amount, 1), each=round(min(amount, spare), 1), times=times)
        if FILL_NOTE not in self.out.notes:
            self.out.notes.append(FILL_NOTE)

    def turn(self, names: list[str]) -> None:
        """The ship lets go, turns round, docks with what stood below it and pushes it from then on, as Apollo did on the way to the Moon."""
        ship = [p for p in self.stack if p.name in names]
        missing = [n for n in names if n not in {p.name for p in ship}]
        if missing or not ship:
            raise CortexaError(f"{missing[0]} is not on board." if missing else "Name the parts of the ship that turns round.")
        if any(p.from_rocket for p in self.stack):
            raise CortexaError("The last stage of the rocket is still attached. Let go of it first.")
        rest = [p for p in self.stack if p not in ship]
        if not rest:
            raise CortexaError("There is nothing to dock with.")
        self.stack = ship + rest
        last = max((e["t"] for e in self.out.events), default=0.0) + self.out.lift_off
        when = min(self.t, last + TURNING)  # on the way, not at its end, where the next burn begins
        self.note("docked", f"{ship[0].name} turns round, docks with {rest[-1].name} and pushes from now on.", when, name=rest[-1].name)

    def meet(self, name: str, *, patience: float = 0.0, closing: float | None = None, blind: float | None = None) -> None:
        """To a craft that waits in orbit, and docking with it. `closing`: speed of the first touch, m/s; `blind`: how far beside the middle of the
        port the sensors believe it to be, m."""
        other = self.waiting.get(name)
        if other is None:
            raise CortexaError(f"No craft called {name} is waiting.")
        if self.ground:
            raise CortexaError("The craft stands on the ground: it must take off first.")
        if other["world"] != self.world:
            raise CortexaError(f"{name} is at {NAMES[other['world']]}, this craft at {NAMES[self.world]}.")
        if other.get("ground"):
            raise CortexaError(f"{name} stands on the ground: land beside it instead.")
        self.tick(0.82, f"Finding the way to {name}")
        if other.get("halo") and not self.inside:
            cislunar.rise(self, name)
        what = f"Setting out for {name}"
        part = self.who(20.0, what)
        chosen = ports.choose(self.stack, other["parts"], station=station_(other["parts"]), world=self.world, below=any(p.works for p in other["parts"]))
        beside = np.array(chosen[2].begin)
        start, delays = self.fresh or (lambda _d: (self.t, self.state)), self.delays
        if other.get("halo"):
            m = cislunar.meet(self, part, beside)
        elif self.fresh and self.world == "earth":
            m, _ = self._window(start, other, part, beside, patience or min(max(2 * DAY, 1.15 * lap(gm("earth"), start(0.0)[1], other["state"])), 8 * DAY))
        else:
            m = meet(self.sky, self.world, start, delays if self.fresh is not None else np.zeros(1), (other["t"], other["state"]), self.mass, part.engine, patience=patience, beside=beside)
        if self.fresh and self.world == "earth":
            self._launch_at(m.delay)
        elif self.fresh:
            self._lift_later(m.delay)
        self.fresh = None
        self.draw(m.wait, "coast", f"Catching up with {name}")
        self.burnt(part, what, m.first)
        self.draw(m.first.leg, "burn", what, felt=m.first.felt)
        self.draw(m.way, "coast", f"On the way to {name}")
        what = f"Matching the speed of {name}"
        part = self.who(m.second.speed, what)
        self.burnt(part, what, m.second)
        self.draw(m.second.leg, "burn", what, felt=m.second.felt)
        self.t = float(m.second.leg.times[-1])
        self.state = m.second.leg.states[-1][:6]
        self._dock(name, other, m, chosen, closing, blind)

    def _dock(self, name: str, other: dict[str, Any], m: Meeting, chosen: tuple[ports.Mechanism, bool, ports.Way, str, dock.Jets | None], closing: float | None, blind: float | None) -> None:
        """The last way to the port with the small thrusters, the first touch, and the closing of the hooks."""
        if self.ill:
            broken.dock(self, name, self.ill)
        how, known, way, ship, jets = chosen
        g, world, t0, mass = gm(self.world), self.world, self.t, self.mass
        self.tick(0.86, f"The last way to {name}")
        assert m.target.solution
        if jets is None:
            isp = min(max((p.isp for p in self.stack if p.works), default=290.0), 290.0)
            jets = dock.Jets(0.03 * mass, isp, 0.05, "No figures of the small thrusters of this craft are published. Thrusters that change its speed by 0.03 m/s in a second, with pulses from 0.05 s, are assumed.", "assumed")
        pieces = list(way.pieces)
        if closing is None and not how.arm:  # as the ship does it, but always within what this mechanism bears
            usual = min(max(pieces[-1].slow, 1.25 * how.closing[0]), 0.85 * how.closing[1])
            closing = usual if abs(usual - pieces[-1].slow) > 1e-6 else None
        if closing is not None and not how.arm:
            last = pieces[-1]
            pieces[-1] = replace(last, slow=closing, fast=max(closing * 1.05, min(last.fast, 3 * closing)), share=last.share if closing < last.fast else 0.0)
        start = np.asarray(m.target.solution(t0))[:6]
        long = sum(p.hold for p in pieces) + sum(float(np.linalg.norm(np.array(p.to) - np.array(q))) * 1.7 / max(p.fast, 1e-3) + 400 for p, q in zip(pieces, [way.begin, *(p.to for p in pieces)], strict=False)) + 3600.0
        if other.get("halo") and self.halo:
            assert self.halo.leg.solution
            solution = self.halo.leg.solution
        else:
            path = coast.fly(self.sky, world, start, t0, t0 + long + dock.DRIFT + 600, change=False, fine=1e-9, detail=8)[-1]
            assert path.solution
            solution = path.solution

        def target(t: np.ndarray) -> np.ndarray:
            return np.asarray(solution(t0 + t))[:6].T  # type: ignore[arg-type]

        axes, spin, _, _ = dock.frame(start[None], g)
        off = axes[0] @ (self.state[:3] - start[:3]) - np.array(way.begin)
        a = dock.approach(target, g, np.array(way.begin), pieces, mass, jets, blind=(way.blind[0] if blind is None else blind, way.blind[1]), off=off, drift=dock.DRIFT)
        what = f"The last way to {name}"
        part = self.who(a.spent, what)
        # the way as it is drawn: often enough near the port
        far = np.linalg.norm(a.at, axis=1)
        keep, last_t = [0], 0.0
        for i, t in enumerate(a.times):
            if t - last_t >= (20.0 if far[i] > 40 else 5.0 if far[i] > 3 else 2.0) or i == len(a.times) - 1:
                keep.append(i)
                last_t = float(t)
        ts = a.times[keep]
        there = target(ts)
        ax, sp, _, _ = dock.frame(there, g)
        own = np.array([there[k] + dock.outward(ax[k], float(sp[k]), a.at[i], a.speed[i]) for k, i in enumerate(keep)])
        lane = np.array([1.0, 0.0, 0.0]) if how.arm else np.array(pieces[-1].to) - np.array(pieces[-2].to)
        lane = lane / np.linalg.norm(lane)
        below = any(p.works for p in other["parts"])  # its engines push both from now on, so it is drawn below
        nose = station_(other["parts"]) or any(p.shell == "capsule" or p.look in ("ascent", "lander") for p in (*self.stack, *other["parts"]))  # nose to nose, as ships with a crew dock; else tail to nose
        if below and not nose:
            lane = -lane
        self.pay(part, what, a.spent, a.kg, float(a.times[-1]), t0)
        self.out.ledger[-1]["isp_s"] = jets.isp  # the small thrusters use the propellant otherwise than the main engine
        self.out.stretches.append({"world": world, "frame": "stars", "kind": "approach", "name": what, "t": np.round(ts + t0 - self.out.lift_off, 4).tolist(), "path": np.round(own[:, :3], 3).tolist(), "v": np.round(own[:, 3:], 5).tolist(),
                                   "speed": np.round(np.linalg.norm(a.speed[keep], axis=1), 3).tolist(), "far": np.round(far[keep], 2).tolist(), "nose": np.round(np.einsum("nij,i->nj", ax, lane), 5).tolist(), "to": name, "touch": "nose" if nose or not below else "tail", "mass": round(self.mass, 1)})
        for piece, begun, _ in a.marks:
            self.note("approach", f"{piece}.", t0 + begun, name=name)
        self.t = t0 + float(a.times[-1])
        wait = m.target.times[m.target.times < t0]
        self.out.others.append({"name": name, "world": world, "leg": Leg(world, np.append(wait, t0), np.vstack([m.target.states[:len(wait), :6], start]), m.target.solution), "fine": (t0 + ts, there), "touch": "top" if below or nose else "bottom", "turned": bool(nose and not below)})
        found = {"closing": round(a.closing, 3), "aside": round(a.aside, 3), "sideways": round(a.sideways, 4)}
        self.out.marks.setdefault("docking", []).append({
            "name": name, "t": round(self.t - self.out.lift_off, 1), "mechanism": how.name, "url": how.url, "note": how.note, "known": known, "arm": how.arm, "way": way.said, "jets": jets.said, "jets_basis": jets.basis,
            "limits": {"closing": list(how.closing), "aside": how.aside, "sideways": how.sideways, "tilt": how.tilt, "turning": how.turning}, "found": found, "spent_ms": round(a.spent, 2), "kg": round(a.kg, 1), "pulses": a.pulses,
            "minutes": round(float(a.times[-1]) / 60, 1), "closed_min": round(way.until_closed / 60), "open_min": round(way.until_open / 60), "speed_t": np.round(a.times[::20] / 60, 2).tolist(), "far": np.round(far[::20], 2).tolist(),
            "speed": np.round(np.linalg.norm(a.speed[::20], axis=1), 4).tolist(), "escape": [list(x) for x in a.escape]})
        bad = ports.judge(how, a)
        if bad:
            self.state = own[-1]
            raise CortexaError(f"The docking with {name} fails: {bad}")
        # both together from now on
        whole = mass + sum(p.mass for p in other["parts"])
        self.state = there[-1] + np.concatenate([np.zeros(3), (own[-1][3:] - there[-1][3:]) * self.mass / whole])
        del self.waiting[name]
        parts = other["parts"]
        self.stack = [*parts, *self.stack] if any(p.works for p in parts) else [*self.stack, *parts]
        touch = f"The arm takes the ship ten metres below {name}." if how.arm else f"First touch at {a.closing * 100:.0f} cm/s, {a.aside * 100:.0f} cm beside the middle of the port."
        self.note("docked", f"Docked with {name}. {touch}", name=name, miss=round(a.aside, 3), tilt=round(m.tilt, 2),
                  **({} if station_(parts) or not nose else {"turned": [p.name for p in (self.stack[len(parts):] if below else parts)]}))
        self.rest(way.until_closed, f"Docked with {name}")
        self.note("closed", "The ship is bolted to the station." if how.arm else "All hooks are closed: both craft are one body." + (f" The hatch is usually opened {way.until_open / 3600:.1f} hours after the first touch." if way.until_open and station_(parts) else ""), name=name)

    def under(self, name: str) -> None:
        """Launched at the hour at which the turning Earth carries the pad through the orbit of another craft, which then comes to this one."""
        other = self.waiting.get(name)
        if other is None or other.get("ground") or other["world"] != self.world:
            raise CortexaError(f"No craft called {name} is in orbit here.")
        if self.fresh is None or self.world != "earth":
            raise CortexaError("The hour of launch can only be chosen in the first step after a launch from the Earth.")
        tilt = self._tilt(self.fresh, other)
        ds = np.arange(max(0.0, other["t"] - self.t), DAY, 60.0)
        far = [tilt(float(x)) for x in ds]
        d = float(ds[int(np.argmin(far))])
        self.t, self.state = self.fresh(d)
        self._launch_at(d)
        self.fresh = None
        self.note("orbit", f"Launched {_time(d)} after the frozen moment, when the pad passes under the orbit of {name}. The two orbits lie {math.degrees(min(far)):.1f}° apart.", tilt=round(math.degrees(min(far)), 2))

    def _tilt(self, start: Callable[[float], tuple[float, np.ndarray]], other: dict[str, Any]) -> Callable[[float], float]:
        """The angle between the orbit of a launch at a given delay and that of the other craft."""
        a = coast.fly(self.sky, self.world, other["state"], other["t"], self.t + 1.05 * DAY, change=False, fine=1e-8, detail=4)[-1]

        def tilt(d: float) -> float:
            t, s = start(d)
            assert a.solution
            return math.acos(max(-1.0, min(1.0, float(normal(s) @ normal(np.asarray(a.solution(min(t, float(a.times[-1]))))[:6])))))

        return tilt

    def _window(self, start: Callable[[float], tuple[float, np.ndarray]], other: dict[str, Any], part: Part, beside: np.ndarray, patience: float) -> tuple[Meeting, float]:
        """The hour of launch at which the turning Earth carries the pad through the orbit of the other craft."""
        tilt = self._tilt(start, other)
        ds = np.arange(max(0.0, other["t"] - self.t), DAY, 300.0)
        d = float(ds[int(np.argmin([tilt(float(x)) for x in ds]))])
        shift = 0.0
        for _ in range(2):
            m = meet(self.sky, self.world, start, np.array([max(d + shift, 0.0)]), (other["t"], other["state"]), self.mass, part.engine, patience=patience, beside=beside)
            t1 = float(m.first.leg.times[0])

            def later(x: float, t1: float = t1, m: Meeting = m) -> float:
                """Angle between the two orbits at the burn, if the launch had been `x` seconds later."""
                assert m.wait.solution and m.target.solution
                n = normal(np.asarray(m.wait.solution(t1))[:6])
                k = space.pole(self.sky, "earth", t1)
                a = SPIN["earth"] * x
                n = n * math.cos(a) + np.cross(k, n) * math.sin(a) + k * (k @ n) * (1 - math.cos(a))
                return math.acos(max(-1.0, min(1.0, float(n @ normal(np.asarray(m.target.solution(t1))[:6])))))

            xs = np.linspace(-1500, 1500, 301)
            better = float(xs[int(np.argmin([later(float(x)) for x in xs]))])
            if abs(better) < 15:
                break
            shift += better
        return m, d + shift

    def join(self, name: str) -> None:
        """On the ground: over to a craft that stands near, with everything that is left in its tanks."""
        other = self.waiting.get(name)
        if other is None or not other.get("ground"):
            raise CortexaError(f"No craft called {name} stands on the ground of {NAMES[self.world]}.")
        if not self.ground:
            raise CortexaError("This craft is not on the ground.")
        far = float(np.linalg.norm(other["ground"].place - self.ground.place))
        if far > 10e3:
            raise CortexaError(f"{name} stands {far / 1000:,.0f} km away: too far to walk or drive to.")
        del self.waiting[name]
        self.stack = [*other["parts"], *self.stack]
        self.ground = other["ground"]
        self.note("joined", f"Over to {name}, {far:,.0f} m away.", name=name)

    def rest(self, seconds: float, name: str = "In orbit") -> None:
        """Time passes. During a long stay in orbit the orbit is carried on with the mean drift the flattening of the world gives it."""
        if self.ground:
            self.out.stretches.append({"world": self.world, "frame": "fixed", "kind": "ground", "name": "On the ground", "t": [round(self.t - self.out.lift_off, 2), round(self.t + seconds - self.out.lift_off, 2)],
                                       "path": [np.round(self.ground.place, 1).tolist()] * 2, "speed": [0, 0], "mass": round(self.mass, 1)})
            self.t += seconds
            return
        self.fresh = None
        if self.inside:
            cislunar.wait(self, self.t + seconds)
            return
        if seconds > LONG:
            self._drift(seconds - 0.2 * DAY)
            seconds = 0.2 * DAY
        leg = coast.fly(self.sky, self.world, self.state, self.t, self.t + seconds, change=False, fine=1e-10, detail=12)[-1]
        if leg.end == "ground":
            raise CortexaError("The orbit is too low: the craft comes down.")
        self.draw(leg, "coast", name)
        self.t, self.state = float(leg.times[-1]), leg.states[-1][:6]

    def _drift(self, seconds: float) -> None:
        """Carries an orbit on over weeks: the ellipse stays, its plane and its axis turn as the flattening of the world makes them."""
        k, before = space.pole(self.sky, self.world, self.t), self.state
        if space.path(gm(self.world), before[:3], before[3:], k)["low"] < SHAPE[self.world][0] + {"earth": 300e3, "moon": 40e3, "mars": 200e3}[self.world]:
            raise CortexaError(f"The orbit is too low for a stay of {seconds / DAY:,.0f} days: {'air drag' if self.world != 'moon' else 'the uneven gravity of the Moon'} would bring the craft down.")
        self.state = _drifted(self.world, before, k, seconds)
        self.out.stretches.append({"world": self.world, "frame": "stars", "kind": "wait", "name": f"Waiting in orbit around {NAMES[self.world]}", "t": [round(self.t - self.out.lift_off, 2), round(self.t + seconds - self.out.lift_off, 2)],
                                   "path": [np.round(before[:3], 1).tolist(), np.round(self.state[:3], 1).tolist()], "speed": [round(float(np.linalg.norm(x[3:])), 1) for x in (before, self.state)], "mass": round(self.mass, 1)})
        self.t += seconds
        self.out.notes.append("During a stay of more than ten days the orbit is not summed turn by turn; its plane and axis are moved by their mean drift.")

    # -- down ---------------------------------------------------------------------------------------------------------------------------
    def land(self, site: Pad | None = None, *, storm: bool = False) -> None:
        if self.ground:
            raise CortexaError("The craft already stands on the ground.")
        site = self.goal or site
        if site is None:
            raise CortexaError("Choose a landing place.")
        if site.world != self.world:
            raise CortexaError(f"The craft is at {NAMES[self.world]}; the landing place is on {NAMES[site.world]}.")
        self.fresh = None
        if self.world == "moon":
            self._land_moon(site)
        else:
            self._land_air(site, storm)

    def _pass(self, site: Pad, seconds: float, before: float, near: float = 0.0) -> tuple[Leg, float, float]:
        """The turn on which the orbit comes nearest to a place: the orbit, the moment, and how far to the side the place lies (radians).
        The first turn that comes nearer than `near` is taken."""
        way = site_way(self.sky, site)
        turn = self.orbit()["period_s"]
        leg = coast.fly(self.sky, self.world, self.state, self.t, self.t + seconds + 1.2 * turn, change=False, fine=1e-10, detail=12)[-1]
        assert leg.solution
        if leg.end == "ground":
            raise CortexaError("The orbit is too low: the craft comes down before it can land.")
        best: tuple[float, float] | None = None
        t = self.t + before
        while t < self.t + seconds + turn * 0.2:
            for _ in range(6):  # move to the moment at which the craft stands above the place
                s = leg.solution(min(t, float(leg.times[-1])))
                n = np.cross(s[:3], s[3:6])
                n /= np.linalg.norm(n)
                w = way(t)
                a = math.atan2(float(np.cross(s[:3], w) @ n), float(s[:3] @ w))
                t = max(t + a * turn / (2 * math.pi), self.t + 0.8 * before)
            side = abs(math.asin(max(-1.0, min(1.0, float(n @ w)))))
            if abs(a) < 0.02 and (best is None or side < best[1] - 1e-4):
                best = (t, side)
                if side < near:
                    break
            t += turn
        if best is None:
            raise CortexaError("The orbit does not come near that place.")
        return leg, best[0], best[1]

    def _land_moon(self, site: Pad) -> None:
        self.tick(0.6, "Choosing the turn on which to land")
        now = self.orbit()
        turn = now["period_s"]
        if now["high_m"] > 400e3:
            raise CortexaError("Landing begins from a low orbit around the Moon: bring the far side of the orbit below 400 km first.")
        leg, above, side = self._pass(site, 5 * turn, 1.3 * turn)
        if side > math.radians(8):
            raise CortexaError(f"The orbit passes {math.degrees(side) * 30.3:,.0f} km beside that place. Lay the way to the Moon over the landing place, or land elsewhere.")
        assert leg.solution
        what = "Lowering the orbit"
        ahead = 0.279  # radians before the place at which the braking begins, as Apollo 11; found exactly below
        low = float(np.linalg.norm(site.place)) + 15.0e3
        when = above - (math.pi + ahead) / (2 * math.pi) * turn
        s = leg.solution(when)
        r = float(np.linalg.norm(s[:3]))
        g = gm("moon")
        speed = float(np.linalg.norm(s[3:6])) - math.sqrt(2 * g * (1 / r - 1 / (r + low)))
        begins, part = self._landers(speed)
        lowers = begins or part
        b = space.burn(self.sky, "moon", leg.solution(when - lowers.engine.seconds(self.mass, speed) / 2)[:6], when - lowers.engine.seconds(self.mass, speed) / 2, self.mass, lowers.engine, speed, back=True)
        self.draw(_until(leg, float(b.leg.times[0])), "coast", "In orbit around the Moon")
        self.burnt(lowers, what, b)
        self.draw(b.leg, "burn", what, felt=b.felt)
        self.tick(0.7, "Finding the cheapest way down")
        t0 = float(b.leg.times[-1])
        way = coast.fly(self.sky, "moon", b.leg.states[-1], t0, t0 + 0.62 * turn, change=False, fine=1e-10, detail=12)[-1]
        assert way.solution
        # the states of the last quarter turn, by their distance from the place
        times = np.linspace(above - 0.22 * turn, above - 0.012 * turn, 700)
        rows = np.array([self.fixed(way.solution(t), t, "moon") for t in times])
        place = site.place / np.linalg.norm(site.place)
        units = rows[:, :3] / np.linalg.norm(rows[:, :3], axis=1)[:, None]
        far = np.arccos(np.clip(units @ place, -1, 1))
        order = np.argsort(far)

        def begin(a: np.ndarray) -> np.ndarray:
            a = np.clip(np.atleast_1d(a), far.min(), far.max())
            return np.stack([np.interp(a, far[order], rows[order, i]) for i in range(6)])

        lower = [p for p in self.stack[:self.stack.index(lowers)]]
        for p in lower:
            self.drop(p)
        gates = self._gates(part, self.mass - (begins.mass if begins else 0.0))
        engine = rockets(part)
        first = First(rockets(begins), begins.left, begins.dry) if begins else None
        trim = 26.0
        d, o, a, _ = brake("moon", site, begin, self.mass, engine, gates, trim=trim, begins=first)
        t1 = float(np.interp(a, far[order], times[order]))
        self.draw(_until(way, t1), "coast", "Down to 15 km")
        self.t = t1
        self._touch(d, o, part, site, "Landing on the Moon", begins)

    def _landers(self, speed: float) -> tuple[Part | None, Part]:
        """Who lands. Where the lowest engine cannot do it alone but the part above can finish, the lowest burns until it is empty and is left behind."""
        what, need = "Landing on the Moon", speed + 1900.0
        i = next((i for i, p in enumerate(self.stack) if self.usable(p)), None)
        if i is not None:
            low, above = self.stack[i], self.stack[i + 1:]
            own = low.speed(sum(q.mass for q in above))
            up = next((p for p in above if self.usable(p)), None)
            if up and speed + 200 < own < need and up is above[0] and own + up.speed(sum(q.mass for q in above[1:])) > need:
                return low, up
        return None, self.who(need, what)

    def _gates(self, part: Part, mass: float | None = None) -> tuple[Gate, ...]:
        """The points Apollo flew through, drawn wider for weaker engines so that they can follow."""
        g = gm(self.world) / SHAPE[self.world][0] ** 2
        light = (mass or self.mass) * math.exp(-1500.0 / (part.isp * G0))  # about what it weighs at the high gate
        push = 0.8 * part.thrust / light
        if push < 1.15 * g:
            raise CortexaError(f"The engine of {part.name} is too weak to land: near the ground, at about {light:,.0f} kg, it pushes with {part.thrust / light / g:.2f} times the weight there. A landing that can still be steered needs about 1.45 times.")
        can = math.sqrt(push * push - g * g)
        k = min(1.0, 0.75 * can / 2.37)
        first, second, last = APOLLO
        return (replace(first, back=first.back / k, height=max(first.height / k, 600), sink=first.sink, slow=first.slow * k),
                replace(second, back=second.back / k, height=second.height / k, seconds=second.seconds / k, slow=second.slow * k), replace(last, height=last.height, seconds=last.seconds / k))

    def _touch(self, d: Descent, o: dict[str, Any], part: Part, site: Pad, what: str, begins: Part | None = None) -> None:
        """Files a powered landing: path, propellant, touchdown."""
        if self.ill and begins is None:
            broken.touch(self, o, part, site, what, self.ill)
        rows = o["rows"]
        burnt, seconds, gained = self.mass - float(o["mass"][0]), float(o["seconds"][0]), float(o["gained"][0])
        if float(o["miss"][0]) > 60 or float(o["speed"][0]) > 3.5 or float(o["lowest"][0]) < np.linalg.norm(site.place) - 40:
            raise CortexaError(f"{part.name} cannot be brought to a stop at that place: its engine is too weak for this way down.")
        for name, at in o["marks"]:
            self.note("gate", f"{name}.", self.t + at)
        start = self.t
        if begins:
            if not o["switch"]:
                raise CortexaError(f"{begins.name} is not empty before the last part of the landing.")
            after, took = o["switch"]
            had = begins.left
            self.pay(begins, what, took, had, after, start)
            self.note("burn", f"{what}: {begins.name} burns for {_time(after)}, until it is empty, and takes away {took:,.0f} m/s.", start, seconds=round(after, 1), speed=round(took, 1), part=begins.name)
            burnt, gained = burnt - had - begins.dry, gained - took
            self.drop(begins, ": it is empty and falls to the Moon", start + after)
            self.pay(part, what, gained, burnt, seconds - after, start + after)
            self.note("burn", f"{what}: {part.name} goes on for {_time(seconds - after)} and takes away the last {gained:,.0f} m/s.", start + after, seconds=round(seconds - after, 1), speed=round(gained, 1), part=part.name)
        else:
            self.pay(part, what, gained, burnt, seconds, start)
            self.note("burn", f"{what}: {part.name} burns for {_time(seconds)} and takes away {gained:,.0f} m/s.", start, seconds=round(seconds, 1), speed=round(gained, 1), part=part.name)
        every = max(1, len(rows) // 900)
        rows = [x for i, x in enumerate(rows) if i % every == 0 or i == len(rows) - 1]
        place = np.array([x[1] for x in rows])
        v = np.array([x[2] for x in rows])
        push = np.array([x[6] for x in rows]) if len(rows[0]) > 6 else None
        radius = float(np.linalg.norm(site.place))
        self.out.stretches.append({
            "world": self.world, "frame": "fixed", "kind": "descent", "name": what, "t": [round(start + x[0] - self.out.lift_off, 4) for x in rows] + [round(start + seconds - self.out.lift_off, 4)],
            "path": [*np.round(place, 1).tolist(), np.round(site.place, 1).tolist()], "v": [*np.round(v, 3).tolist(), (-float(o["speed"][0]) * site.place / radius).round(3).tolist()], "speed": [*np.round(np.linalg.norm(v, axis=1), 2).tolist(), round(float(o["speed"][0]), 2)],
            "height": [*np.round(np.linalg.norm(place, axis=1) - radius, 1).tolist(), 0.0], "push": [round(x[4], 3) for x in rows] + [0.0], "pitch": [round(x[5], 1) for x in rows] + [0.0],
            "g": [round(x[7] / G0, 3) for x in rows] + [round(rows[-1][7] / G0, 3)],
            "nose": None if push is None else [*np.round(push, 4).tolist(), np.round(push[-1], 4).tolist()], "mass": round(self.mass, 1)})
        self.t = start + seconds
        self.ground = site
        self.state = self.free(np.concatenate([site.place, np.zeros(3)]), self.t, self.world)
        self.note("landed", f"Touchdown at {float(o['speed'][0]):.1f} m/s.", self.t, speed=round(float(o["speed"][0]), 2), at=[site.latitude, site.longitude], mass=round(self.mass))
        self.out.marks["landing"] = {"spare_kg": round(part.left, 1), "spare_ms": round(part.speed(sum(q.mass for q in self.stack[self.stack.index(part) + 1:])), 1), "hover_s": round(part.left / (self.mass * gm(self.world) / SHAPE[self.world][0] ** 2 / (part.isp * G0)), 0)}

    def _air(self, site: Pad, storm: bool = False) -> tuple[Layers, float]:
        """The air above a place at this moment, and how high the zero surface of the maps lies there above the ellipsoid."""
        w, rest = self.world, site.place / np.linalg.norm(site.place)
        off = field_of(w).level(rest, SPIN[w], EQUATOR[w]) - zero(w, site.place)
        air = layers(w, site.latitude, site.longitude, site.height - off, ls=self.sky.season(self.t) if w == "mars" else 0.0, hour=self.sky.hour(w, site.longitude, self.t), storm=storm)
        assert air
        return air, off

    def _land_air(self, site: Pad, storm: bool) -> None:
        world = self.world
        shell = self._shell(world)
        leg = self.way or self._deorbit(site, storm)
        self.way = None
        t1, s = space.entry_point([leg], TOP[world])
        self.t = t1
        if shell.shell == "belly" and shell.left > KEPT_FOR_LANDING:  # nobody comes down with full tanks
            gone = shell.left - KEPT_FOR_LANDING
            shell.used += gone
            self.note("vented", f"{shell.name} lets go of {gone / 1000:,.0f} t of propellant before the entry and keeps {KEPT_FOR_LANDING / 1000:.0f} t for the landing.", t1 - 300.0, name=shell.name, kg=round(gone))
        alone = shell.shell == "capsule"  # what is docked to its nose, such as the orbital module of a Soyuz, cannot come down either
        for p in list(self.stack[:self.stack.index(shell)]) + ([p for p in self.stack[self.stack.index(shell) + 1:]] if alone else []):
            self.drop(p, " before the entry")
        self.tick(0.75, "Coming down through the air")
        e = entry(world, shell, self.mass)
        self.out.notes += [n for n in e.notes if n not in self.out.notes]
        self.cut(t1, leg)
        y = self.fixed(s, t1, world)
        inertial = float(np.linalg.norm(s[3:6]))
        slope = math.degrees(math.asin(float(s[:3] @ s[3:6]) / float(np.linalg.norm(s[:3])) / inertial))
        self.note("entry", f"The craft enters the air at {inertial:,.0f} m/s, {-slope:.2f}° below the horizon.", t1, speed=round(inertial, 1), slope=round(slope, 3))
        air, off = self._air(site, storm)
        steep = slope < -4
        far = math.degrees(math.acos(max(-1.0, min(1.0, float(y[:3] @ site.place) / float(np.linalg.norm(y[:3]) * np.linalg.norm(site.place))))))
        long = bool(e.long and steep and far > 36)
        k_: dict[str, Any] = {"stop": e.stop, "off": off} | ({"hold": True, "first": 1.0} if e.hold and steep else {})
        fall, share, miss = skip(world, y, self.mass, e.shell, e.chutes, air, site, stop=e.stop, off=off) if long else steer(world, y, self.mass, e.shell, e.chutes, e.drops, air, site, **k_)
        if fall.end == "skipped" or abs(miss) > 30e3:
            raise CortexaError("The craft bounces off the air and does not come down." if fall.end == "skipped" else f"The craft can be steered no closer than {abs(miss) / 1000:,.0f} km to that place.")
        rows = np.array(fall.rows)
        peak = int(rows[:, 4].argmax())
        self.out.marks["entry"] = {"speed_ms": round(inertial, 1), "slope_deg": round(slope, 2), "peak_g": round(float(rows[peak, 4]), 2), "peak_q": round(float(rows[:, 5].max()), 0), "peak_heat": round(float(rows[:, 7].max()), 0),
                                   "heat_load": round(fall.heat_load, 0), "miss_m": round(abs(miss), 0), "lift_share": round(share, 3)}
        if self.ill:
            broken.air(self, fall, e.shell, shell.diameter, air, site, t1, self.ill)
        for x in fall.events:
            self.note(x["kind"], x["what"], t1 + x["at"], **{k: round(float(v), 2) for k, v in x.items() if k in ("height", "speed", "mach", "q")})
        self._draw_fall(fall, t1, "Through the air", belly=shell.shell == "belly")
        self.t = t1 + fall.time
        gone = self.mass - fall.mass
        shell.dry -= gone
        if shell.shell == "belly":
            self.note("flip", f"{shell.name} turns upright, {e.stop:,.0f} m above the ground, and lights its engines.", self.t, name=shell.name)
            near = Rockets(shell.thrust * SEA_ENGINES, shell.isp * 0.93, least=0.13)  # three of six engines work near the ground, in the end one at 40 percent
            d, o, _ = settle(world, site, fall.state, self.mass, near, (Gate("Slow", 0.0, 8.0, 0.0, 3.0, 0.0),), end_speed=1.0)
            self._touch(d, o, shell, site, "The landing burn")
        elif e.stop:  # the engine does the rest
            back = (shell.mass + gone + sum(p.mass for p in self.stack[self.stack.index(shell) + 1:])) * BACK
            shell.dry -= back
            self.note("drop", "Back shell and parachute are let go.", self.t, name="Back shell", mass_kg=round(back, 1))
            part = next((p for p in self.stack if p.works), None)
            if shell.dry <= 0:
                raise CortexaError(f"{shell.name} is too light: heat shield, back shell and parachute alone weigh more.")
            if part is None:
                raise CortexaError("Under its parachute it still falls at about 80 m/s: the air of Mars is too thin. An engine with propellant is needed for the last 2 km.")
            hung = 0.0
            d, o, _ = settle(world, site, fall.state, self.mass, rockets(part), (Gate("Slow", 0.0, 21.0, 0.0, 0.75, 0.0),), hang=hung, end_speed=0.75)
            self._touch(d, o, part, site, "The last two kilometres on the engine")
        else:
            self.ground = replace(site)
            at = spot(world, fall.state[:3])
            self.ground = Pad(world, at[0], at[1], site.height)
            v = float(rows[-1, 2])
            self.note("landed", f"It reaches the {'water or ground' if world == 'earth' else 'ground'} at {v:.1f} m/s, {abs(miss):,.0f} m from the place aimed at.", self.t, speed=round(v, 2), at=[round(x, 4) for x in at], mass=round(self.mass))
            self.out.marks["landing"] = {"speed_ms": round(v, 2), "miss_m": round(abs(miss), 0)}

    def _draw_fall(self, fall: Fall, t: float, name: str, belly: bool = False) -> None:
        rows = np.array(fall.rows)
        every = max(1, len(rows) // 1200)
        keep = np.unique(np.append(np.arange(0, len(rows), every), len(rows) - 1))
        path = np.array(fall.path)[keep]
        x = rows[keep]
        self.out.stretches.append({"world": self.world, "frame": "fixed", "kind": "entry", "name": name, "t": np.round(x[:, 0] + t - self.out.lift_off, 4).tolist(), "path": np.round(path, 1).tolist(),
                                   "speed": np.round(x[:, 2], 1).tolist(), "height": np.round(x[:, 1], 1).tolist(), "g": np.round(x[:, 4], 3).tolist(), "q": np.round(x[:, 5], 0).tolist(), "mach": np.round(x[:, 6], 2).tolist(),
                                   "heat": np.round(x[:, 7], 0).tolist(), "mass": round(self.mass, 1)})
        if belly:  # it lies across the stream, its nose raised
            ahead = np.gradient(path, x[:, 0], axis=0)
            ahead /= np.linalg.norm(ahead, axis=1)[:, None]
            up = path / np.linalg.norm(path, axis=1)[:, None]
            up = up - (up * ahead).sum(1)[:, None] * ahead
            size = np.linalg.norm(up, axis=1)[:, None]
            up = np.where(size > 0.05, up / np.maximum(size, 1e-9), 0.0)
            for i in range(1, len(up)):  # when it falls straight down, it keeps the side to which its nose pointed
                if not up[i].any():
                    up[i] = up[i - 1]
            angle = np.radians(np.interp(x[:, 6], [2.0, 4.0, 18.0, 22.0], [90.0, 53.0, 53.0, 70.0]))[:, None]
            nose = np.cos(angle) * ahead + np.sin(angle) * up
            slow = x[:, 6] < 1.5
            if slow.any() and not slow.all():  # below that it lies level, as it falls
                k = int(np.argmax(slow))
                flat = nose[k] - float(nose[k] @ path[k]) / float(path[k] @ path[k]) * path[k]
                flat /= np.linalg.norm(flat)
                share = np.clip((x[:, 0] - x[k, 0]) / 20.0, 0.0, 1.0)[:, None]
                nose = np.where(slow[:, None], nose * (1 - share) + flat * share, nose)
            self.out.stretches[-1]["nose"] = np.round(nose / np.linalg.norm(nose, axis=1)[:, None], 4).tolist()

    def _deorbit(self, site: Pad, storm: bool) -> Leg:
        """From orbit into the air: one burn, on the turn and at the moment that lead to the place."""
        world, g = self.world, gm(self.world)
        self.tick(0.6, "Choosing the turn on which to land")
        now = self.orbit()
        top = RADIUS[world] + TOP[world]
        reach = {"earth": 0.02, "mars": 0.03}[world]
        wait = {"earth": 3, "mars": 10}[world]
        leg, above, side = self._pass(site, min(wait * DAY, 150 * now["period_s"]), 1.2 * now["period_s"], 0.4 * reach)
        if side > reach and world == "earth":  # some orbits come back to the same places every few days: then the craft waits longer
            wait = 9
            leg, above, side = self._pass(site, wait * DAY, 1.2 * now["period_s"], 0.4 * reach)
        if side > reach:
            raise CortexaError(f"On no turn within {wait} days does the orbit come nearer than {math.degrees(side) * 111 * RADIUS[world] / 6371e3:,.0f} km to that place, and the craft cannot steer that far to the side. "
                               "Choose an orbit whose inclination is a little more than the latitude of the place.")
        assert leg.solution
        slope = math.radians((1.1 if self._shell(world).shell == "belly" else 1.6) if world == "earth" else 12.5 if now["high_m"] > 5000e3 else 6.0)
        s = leg.solution(above)
        r = float(np.linalg.norm(s[:3]))
        v = float(np.linalg.norm(s[3:6]))

        def path(dv: float) -> tuple[float, float]:
            """Slope at the top of the air, and the angle from the burn to there."""
            w = v - dv
            energy = w * w / 2 - g / r
            u = math.sqrt(2 * (energy + g / top))
            c = r * w / (top * u)
            if c >= 1:
                return 0.0, math.pi
            h2 = (r * w) ** 2
            e = math.sqrt(max(1 + 2 * energy * h2 / g / g, 0.0))
            nu = math.acos(max(-1.0, min(1.0, (h2 / g / top - 1) / e)))
            return math.acos(c), math.pi - nu if w < math.sqrt(g / r) else nu
        lo, hi = 0.0, 0.5 * v
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if path(mid)[0] < slope else (lo, mid)
        dv = hi
        down = math.radians(24.0 if world == "earth" else 9.0 if now["high_m"] > 5000e3 else 12.0)
        when = above - (path(dv)[1] + down) / (2 * math.pi) * now["period_s"]
        what = "Leaving orbit"
        part = self.who(dv, what)
        assert part.engine
        when -= 0.5 * self.mass * dv / part.engine.thrust  # a weak engine needs a good part of the turn: half of the burn before, half after
        for turn in range(4):
            b = space.burn(self.sky, world, leg.solution(when)[:6], when, self.mass, part.engine, dv, back=True)
            t0 = float(b.leg.times[-1])
            way = coast.fly(self.sky, world, b.leg.states[-1], t0, t0 + now["period_s"], change=False, fine=1e-10, detail=12, floor=TOP[world] - 60e3)[-1]
            t1, s1 = space.entry_point([way], TOP[world])
            if turn == 3:
                break
            # fly it once with half the lift, and move the burn so that it ends at the place
            shell = self._shell(world)
            e = entry(world, shell, self._entering(shell))
            air, off = self._air(site, storm)
            fall = through(world, self.fixed(s1, t1, world), self.mass, e.shell, e.chutes, e.drops, air, site, lift=0.8 if shell.shell == "belly" else 0.35, stop=e.stop, step=1.0, off=off)
            end, first = fall.state[:3] / np.linalg.norm(fall.state[:3]), self.fixed(s1, t1, world)
            goal = site.place / np.linalg.norm(site.place)
            n = np.cross(first[:3], first[3:6])
            n /= np.linalg.norm(n)
            long = math.atan2(float(np.cross(goal, end) @ n), float(goal @ end))
            when -= long / (2 * math.pi) * now["period_s"]
        self.draw(_until(leg, when), "coast", "In orbit")
        self.burnt(part, what, b)
        self.draw(b.leg, "burn", what, felt=b.felt)
        self.draw(_until(way, t1), "coast", "Falling towards the air")
        return way

    # -- up again and home ------------------------------------------------------------------------------------------------------------------
    def up(self, *, height: float | None = None, inclination: float | None = None, to: str = "", south: bool = False) -> None:
        """From the ground of the Moon or Mars into orbit, with what is still in the tanks. `to`: into the orbit of a craft that waits."""
        if not self.ground:
            raise CortexaError("The craft is not on the ground.")
        world, site = self.world, self.ground
        self.tick(0.8, f"Taking off from {NAMES[world]}")
        what = f"From {NAMES[world]} into orbit"
        delays = np.zeros(1)
        if to:
            other = self.waiting.get(to)
            if other is None or other["world"] != world:
                raise CortexaError(f"No craft called {to} is waiting at {NAMES[world]}.")
            if other.get("halo"):
                place = site_way(self.sky, site)
                n, _ = cislunar.plane_up(self, place)
                axis = space.pole(self.sky, world, self.t)
                self.up(height=height, inclination=math.degrees(math.acos(float(n @ axis))), south=float(np.cross(n, place(self.t)) @ axis) < 0)
                self.meet(to)
                return
            turn = space.path(gm(world), other["state"][:3], other["state"][3:6], np.array([0, 0, 1.0]))["period"]
            a = coast.fly(self.sky, world, other["state"], other["t"], self.t + 1.1 * turn + 900, change=False, fine=1e-9, detail=8)[-1]
            assert a.solution
            n, place, axis = normal(np.asarray(a.solution(self.t))[:6]), site_way(self.sky, site)(self.t), space.pole(self.sky, world, self.t)
            tilt = math.degrees(abs(math.asin(float(n @ place))))
            if tilt > 12:
                raise CortexaError(f"The orbit of {to} has moved {tilt:.0f}° away from this place. Take off when it passes overhead, or leave {to} in an orbit that passes over the landing place.")
            n = n - (n @ place) * place
            n /= np.linalg.norm(n)
            inclination = math.degrees(math.acos(float(n @ axis)))
            south = float(np.cross(n, place) @ axis) < 0
            delays = np.linspace(0, 1.02 * turn, 22)
        parts = self._lifters(what)
        above = sum(p.mass for p in self.stack[self.stack.index(parts[-1]) + 1:])
        heavy = self.mass * WEIGHT["moon"] / SHAPE["moon"][0] ** 2 if world == "moon" else math.inf

        def push(p: Part) -> float:
            """A craft with far more thrust than it needs lifts off from the Moon on as few engines as do: with all of them it would shoot over the low orbit."""
            return min(p.thrust, max(p.least * p.thrust, 2.5 * heavy)) if world == "moon" else p.thrust

        stages = tuple(Stage(p.name, p.dry, p.left, push(p), p.isp, role="core" if i == 0 else "stage", throttle=max(p.least, 0.1), basis=p.basis) for i, p in enumerate(parts))
        rocket = Vehicle(parts[0].name, stages, above, max((p.diameter for p in self.stack), default=0) or 4.0, most_g=6)
        far = height or (min(LOW["moon"], 83e3) if to and world == "moon" else LOW[world])
        goal = Goal(site.height + 18.0e3, inclination, south, apoapsis=site.height + far) if world == "moon" else Goal(far, inclination, south)
        c = climb(rocket, site, goal, again=world != "moon")
        if c.note:
            self.out.notes.append(c.note)
        last = parts[-1]
        if c.state is None:
            raise CortexaError(c.why or "No path was found.")
        if not c.ok:
            raise Short(last.name, what, last.left - c.margin_kg, last.left, c.losses["ideal"] + c.second)
        self.begin = self.t
        frozen = c.state

        def start(delay: float) -> tuple[float, np.ndarray]:
            m = self.sky.turn(FRAMES[world], self.begin + delay)
            return self.begin + delay + c.end, np.concatenate([m.T @ frozen[:3], m.T @ frozen[3:]])

        s = c.series
        angle = -SPIN[world] * s["t"]

        def fixed(r: np.ndarray) -> np.ndarray:
            return np.stack([r[:, 0] * np.cos(angle) - r[:, 1] * np.sin(angle), r[:, 0] * np.sin(angle) + r[:, 1] * np.cos(angle), r[:, 2]], 1)

        spin = SPIN[world]
        over = fixed(s["v"] - np.stack([-spin * s["r"][:, 1], spin * s["r"][:, 0], 0 * s["t"]], 1))
        self.climbed = (len(self.out.stretches), len(self.out.events), len(self.out.ledger))
        for p in parts[:-1]:
            self.pay(p, what, p.speed(self.mass - sum(q.mass for q in self.stack[:self.stack.index(p) + 1])), p.left, p.left / p.engine.flow, self.t)
            self.drop(p)
        burnt = self.mass - c.mass
        self.pay(last, what, last.isp * G0 * math.log(self.mass / c.mass), burnt, burnt / last.engine.flow, self.t)
        self.note("burn", f"{what}: the engine burns for {_time(c.end)}.", self.t, seconds=round(c.end, 1), speed=round(c.losses["ideal"], 1), part=last.name)
        self.out.stretches.append({"world": world, "frame": "fixed", "kind": "ascent", "name": what, "t": np.round(s["t"] + self.t - self.out.lift_off, 4).tolist(), "path": np.round(fixed(s["r"]), 1).tolist(), "v": np.round(over, 3).tolist(),
                                   "speed": np.round(s["speed"], 1).tolist(), "height": np.round(s["height"], 1).tolist(), "g": np.round(s["g"], 3).tolist(), "nose": np.round(fixed(s["nose"]), 4).tolist(),
                                   "push": (s["thrust"] > 0).astype(int).tolist(), "mass": round(self.mass, 1)})
        self.ground = None
        self.t, self.state = start(0.0)
        if to:
            self.fresh, self.delays = start, delays
            self.meet(to)
            return
        if world == "moon":
            self.move(SHAPE[world][0] + site.height + far, "Rounding off the orbit", at="highest", after=-250.0)
        elif c.second > 0.5:
            self.move(SHAPE[world][0] + far, "Rounding off the orbit", at="highest", after=-250.0)
        self.out.marks["orbit"] = self.orbit()

    def _lifters(self, what: str) -> list[Part]:
        """The parts that carry the craft up: one alone if one suffices, else all that have engines, one after the other."""
        need = {"moon": 1850.0, "mars": 4000.0, "earth": 9000.0}[self.world]
        g = gm(self.world) / SHAPE[self.world][0] ** 2
        works = [p for p in self.stack if p.works]
        if not works:
            raise CortexaError(f"{what}: nothing on board has an engine with propellant.")
        for p in works:
            i = self.stack.index(p)
            above = sum(q.mass for q in self.stack[i + 1:])
            if p.speed(above) >= need and p.thrust > 1.15 * (p.mass + above) * g:
                for q in self.stack[:i]:
                    self.drop(q, " on the ground")
                return [p]
        for q in self.stack[:self.stack.index(works[0])]:
            self.drop(q, " on the ground")
        return works

    def _lift_later(self, delay: float) -> None:
        """The take-off is put off until the other craft stands right: everything since then moves with it."""
        a, b, c = self.climbed
        for s in self.out.stretches[a:]:
            s["t"] = [round(x + delay, 2) for x in s["t"]]
        for e in [*self.out.events[b:], *self.out.ledger[c:]]:
            e["t"] = round(e["t"] + delay, 2)
        if a and self.out.stretches[a - 1]["kind"] == "ground":
            self.out.stretches[a - 1]["t"][-1] += delay

    def home(self, *, days: float, site: Pad | None = None, land: bool = True, search: float | None = None) -> None:
        """From an orbit around the Moon or Mars back to the Earth, straight into the air: down to `site`, or without one into the
        Pacific, where the recovery ship goes to the latitude this return brings. Without `land` it only comes back past the Earth."""
        if self.ground:
            raise CortexaError("The craft stands on the ground: it must take off first.")
        if self.world == "earth":
            raise CortexaError("The craft is already at the Earth.")
        world, once = self.world, self.inside
        self.tick(0.85, "Finding the way home")
        o = self.orbit()
        far, low, high = o["period_s"], SHAPE[world][0] + o["low_m"], SHAPE[world][0] + o["high_m"]

        def push(long: float) -> float:
            """What it takes from the lowest point, along the flight, for a way of so many days."""
            beyond = space.homeward(long) if world == "moon" else 2600.0  # speed that is left far away
            return math.sqrt(beyond**2 + 2 * gm(world) / low) - math.sqrt(2 * gm(world) * (1 / low - 1 / (low + high)))

        about = push(days)
        what = f"Leaving {NAMES[world]} for the Earth"
        search = search if search is not None else (26 * 3600.0 if world == "moon" else 2 * far)

        ship: dict[str, float] = {}
        shell = next((p for p in reversed(self.stack) if p.shell == "capsule"), None)
        way_in = entry("earth", shell, self._entering(shell)).long if shell else None
        lasts = way_in.seconds - 100.0 if way_in else 800.0

        def come_down(way: np.ndarray, t: float) -> float:
            """Where the capsule comes down if it arrives at `t`; and how much later the recovery ship's longitude lies there."""
            u = self.sky.turn(FRAMES["earth"], t + lasts) @ way
            ship["latitude"] = math.degrees(math.atan2(u[2], math.hypot(u[0], u[1]) * 0.99330562))
            off = (math.degrees(math.atan2(u[1], u[0])) - RECOVERY + 180) % 360 - 180  # degrees the world still has to turn
            return off / 360 * 0.99727 * DAY

        def seek(aim: space.Aim, patient: bool) -> tuple[space.Leave, Part]:
            """The cheapest way with this aim. `patient`: waiting for weeks and any push are allowed too."""
            if once:
                L = cislunar.leave(self, days=days, aim=aim)
                part = self.who(L.speed, what)
                if part.engine.after(self.mass, L.speed) < self.mass - part.left:
                    raise Short(part.name, what, self.mass - part.engine.after(self.mass, L.speed), part.left, L.speed)
                return L, part
            part = self.who(about, what)
            have = part.speed(self.mass - part.mass) * 0.99

            def fair(long: float) -> float:
                return min(max(1.2 * push(long), 800.0), have)  # out of a stretched orbit it is seldom done along the flight at the lowest point

            # The Moon carries the orbit around the Earth, so that within two weeks its plane points home at least once. Waiting is cheaper than turning.
            # A way that is half a day shorter or longer often fits at once.
            near = [x for x in (days, days - 0.5, days + 0.5, days - 1.0) if 2.5 <= x <= 6.0 or x == days]
            tries = [*((x, search, fair(x)) for x in near), *([*((x, 14.5 * DAY, fair(x)) for x in (days, days + 0.5, days + 1.0, days + 1.5) if x <= 4.6 or x == days), (days, 28.5 * DAY, fair(days)), (days, search, math.inf)] if patient else [])] if world == "moon" else [(days, search, math.inf)]
            first: CortexaError | None = None
            for long, wait, enough in tries:
                try:
                    L = space.home(self.sky, world, self.state, self.t, self.mass, part.engine, days=long, aim=aim, search=wait, enough=enough)
                    if part.engine.after(self.mass, L.speed) < self.mass - part.left:
                        raise Short(part.name, what, self.mass - part.engine.after(self.mass, L.speed), part.left, L.speed)
                    return L, part
                except CortexaError as e:
                    first = first or e
            raise first or CortexaError("No way home was found.")

        L: space.Leave | None = None
        if land and not site:
            capsule = self._shell("earth")
            if world == "moon" and entry("earth", capsule, self._entering(capsule)).long:  # the capsule of Artemis: first of all to where Artemis I came down
                try:
                    L, part = seek(self._down("earth", SAN_DIEGO), False)
                    site = SAN_DIEGO
                    self.out.notes.append("The capsule comes home as on Artemis I, with a skip on the upper air: to the sea off California, where that flight came down.")
                except CortexaError:
                    L = None
        if L is None:
            aim = self._down("earth", site) if site or land else space.Aim(RADIUS["earth"] + 40e3, 40.0)
            if land and not site:
                aim = replace(aim, inclination=40.0, place=None, found=come_down)
                for steep in (40.0, 65.0, 90.0) if world == "moon" else ():  # over which latitudes it comes home is free: the steeper ways may cost less
                    try:
                        L, part = seek(replace(aim, inclination=steep), False)
                        break
                    except CortexaError:
                        L = None
            if L is None:
                L, part = seek(aim, True)
        if L.coast > 1.5 * DAY and not once and world == "moon":
            self.note("waits", f"The way home lies beside the plane of this orbit. The craft waits {L.coast / DAY:.1f} days in orbit until the Moon has carried it round.")
        if land and not site:
            site = Pad("earth", ship["latitude"], RECOVERY, 0.0)
            self.out.notes.append(f"The recovery ship waits where this return comes down: {abs(site.latitude):.1f}° {'north' if site.latitude >= 0 else 'south'}, {abs(RECOVERY):.0f}° west, in the Pacific.")
        self.goal = site
        self.draw(L.park, "coast", f"In orbit around {NAMES[world]}")
        self.burnt(part, what, L.burn)
        self.draw(L.burn.leg, "burn", what, felt=L.burn.felt)
        for leg in L.way:
            self.draw(_until(leg, L.closest_at) if leg is L.way[-1] else leg, "coast", "On the way home")
        way = L.way[-1]
        assert way.solution
        self.world, self.t, self.way = "earth", L.closest_at, way
        self.state = way.solution(self.t)[:6]
        for name, other in list(self.waiting.items()):
            if other["world"] == world:
                self.note("stays", f"{name} stays in orbit around {NAMES[world]}.", name=name)


def finish(v: Voyage) -> None:
    """Events and burns in the order in which they happened."""
    v.events.sort(key=lambda e: e["t"])
    v.ledger.sort(key=lambda e: e["t"])


def _drifted(world: str, state: np.ndarray, k: np.ndarray, seconds: float) -> np.ndarray:
    """An orbit after a while, by the mean drift that the flattening of the world gives it. Air drag is left out."""
    g, r, v = gm(world), state[:3], state[3:6]
    q = space.path(g, r, v, k)
    a = (q["low"] + q["high"]) / 2
    e = (q["high"] - q["low"]) / (q["high"] + q["low"])
    n, i = math.sqrt(g / a**3), math.radians(q["inclination"])
    rate = 1.5 * J2[world] * (SHAPE[world][0] / (a * (1 - e * e))) ** 2 * n
    node, peri = -rate * math.cos(i), rate * (2 - 2.5 * math.sin(i) ** 2)
    h = np.cross(r, v)
    h /= np.linalg.norm(h)
    turns = seconds * n / (2 * math.pi)
    part = (turns - math.floor(turns)) * 2 * math.pi / n
    y = orbits.kepler(g, r, v, np.array([part]))[0]
    w = np.sqrt(max(2 * (g / float(np.linalg.norm(y)) - g / (2 * a)), 0.0))
    small = 0.5
    y1 = orbits.kepler(g, r, v, np.array([part + small]))[0]
    dv = y1 - y + 0.5 * g / float(np.linalg.norm(y)) ** 3 * y * small**2
    dv *= w / float(np.linalg.norm(dv))
    return np.concatenate([_spin(_spin(x, h, peri * seconds), k, node * seconds) for x in (y, dv)])


def _spin(x: np.ndarray, axis: np.ndarray, angle: float) -> np.ndarray:
    return x * math.cos(angle) + np.cross(axis, x) * math.sin(angle) + axis * float(axis @ x) * (1 - math.cos(angle))


def station_(parts: list[Part]) -> bool:
    return any(p.look == "station" for p in parts)


def _until(leg: Leg, t: float) -> Leg:
    assert leg.solution
    if t >= leg.times[-1]:
        return leg
    cut = leg.times < t - 1e-6
    return Leg(leg.middle, np.append(leg.times[cut], t), np.vstack([leg.states[cut], leg.solution(t)]), leg.solution, leg.end, leg.marks)


def _time(s: float) -> str:
    if s < 100:
        return f"{s:.1f} s" if s < 9.95 else f"{s:.0f} s"
    return f"{int(s // 60)} min {s % 60:.0f} s" if s < 5400 else f"{s / 3600:.1f} h"

