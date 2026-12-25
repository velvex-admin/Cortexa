"""What the published facts say to a completed rocket.

A fact can prove a part wrong. It can never prove one right: other parts may agree with the same facts just as well. So there are three
answers and no fourth: it contradicts, it is doubtful, it agrees.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from cortexa.gaps import usual
from cortexa.gaps.quick import G0, Line
from cortexa.gaps.stages import Rocket, Stage, told

MASS = (0.955, 1.055)  # sum of the stages against the published lift-off mass: 0.971 to 1.041 among 27 rockets with known stages
LEAST = 0.92  # calculated against published payload: no rocket with known stages lies lower than 0.94
OFTEN = 1.6  # above this it is doubtful: five in 23 lie higher
NEVER = 2.7  # and none higher than this
SLACK = 0.85  # the quick calculation misses the full one by up to a seventh: before the full test the limits are wider by that
RISE = (1.1, 2.5)  # thrust against weight at lift-off: 1.17 to 2.05 in the register
BURN = (0.8, 1.15)  # burn time at full thrust against the published one: 0.82 to 1.14 in the register; engines are throttled, and pages round
BESIDE = 0.55  # a core that is throttled beside its boosters: 0.62 in Angara A5
NAMES = {"leo": ("payload_leo_kg", "Payload to low orbit"), "sso": ("payload_sso_kg", "Payload to a Sun-synchronous orbit"), "gto": ("payload_gto_kg", "Payload to geostationary transfer orbit")}
STATES = ("agrees", "doubtful", "contradicts")


@dataclass(slots=True)
class Fact:
    id: str
    name: str
    published: str
    calculated: str
    state: str  # agrees, doubtful, contradicts, unknown
    means: str
    slot: str = ""  # the open place that this speaks of, if it is only one
    short: str = ""  # within a sentence
    label: str = "Published"  # what the first figure is: published, needed, usual

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def orbits(rocket: Rocket, latitude: float) -> list[str]:
    """The payloads that can be compared. From far north the way to the geostationary orbit costs a turn that is not calculated here."""
    out = [k for k in ("leo", "sso") if rocket.whole(NAMES[k][0])]
    return out + (["gto"] if rocket.whole(NAMES["gto"][0]) and abs(latitude) < 32 else [])


def payload_states(share: np.ndarray, exact: bool) -> np.ndarray:
    """0 agrees, 1 doubtful, 2 contradicts, for calculated against published payloads."""
    s = 1.0 if exact else SLACK
    return np.where(share < LEAST * s, 2, np.where(share > NEVER / s, 2, np.where((share > OFTEN) | (share < LEAST), 1, 0)))


def judge(rocket: Rocket, x: Line, loads: dict[str, float], entered: dict[str, float], *, exact: bool, k: int = 0) -> list[Fact]:
    """`x`: variants, of which `k` is judged. `loads`: what it lifts to each orbit. `exact`: from the full calculation of the climb."""
    out: list[Fact] = []
    whole = rocket.whole("liftoff_mass_kg")
    leo = rocket.whole("payload_leo_kg") or loads.get("leo") or 0.0
    total = float(x.mass[k]) + leo
    if whole:
        s = total / whole
        state = "agrees" if MASS[0] <= s <= MASS[1] else "doubtful" if 0.9 <= s <= 1.12 else "contradicts"
        out.append(Fact("mass", "Mass at lift-off", told(whole, "dry_mass_kg"), told(round(total, -2), "dry_mass_kg"), state,
                        "The stages, the nose and the published payload together. In rockets whose parts are known the sum lies between 3 % below and 4 % above." if state == "agrees" else
                        f"The parts together are {abs(s - 1) * 100:.0f} % too {'heavy' if s > 1 else 'light'}. In rockets whose parts are known the difference is never above 4 %."))
    push = float(sum(x.sea[i, k] * x.count[i] for i in rocket.first) / (total * G0)) if rocket.first else 0.0
    if push:
        state = "contradicts" if push < 1.02 else "agrees" if RISE[0] <= push <= RISE[1] else "doubtful"
        out.append(Fact("push", "Thrust against weight at lift-off", "1.17 to 2.05 in real rockets", f"{push:.2f}", state,
                        "It would not rise from the pad." if push < 1.02 else "It rises as real rockets do." if state == "agrees" else "No rocket of the register rises like this.", label="Usual"))
    for orbit, kg in loads.items():
        key, name = NAMES[orbit]
        real = rocket.whole(key)
        if not real:
            out.append(Fact(orbit, name, "not published", told(round(kg, -1), "dry_mass_kg"), "unknown", "There is nothing to compare it with."))
            continue
        s = kg / real
        state = STATES[int(payload_states(np.array([s]), exact)[0])]
        text = {
            "agrees": f"{abs(s - 1) * 100:.0f} % {'more' if s >= 1 else 'less'} than published. For rockets whose parts are known the calculation gives between 6 % less and 100 % more, because makers hold something back.",
            "doubtful": f"{(s - 1) * 100:.0f} % more than published. That happens with real rockets too, but seldom. The rocket may be heavier or weaker than this." if s > 1 else
                        f"{(1 - s) * 100:.0f} % less than its makers promise. The first estimate can be wrong by a seventh. Only the full test decides.",
            "contradicts": f"{(1 - s) * 100:.0f} % less than its makers promise. The calculation has never given so little for a rocket whose parts are known: this version is too heavy or too weak." if s < 1 else
                           f"{s:.1f} times what its makers promise. No rocket whose parts are known lies so high: this version is too light or too strong.",
        }[state]
        out.append(Fact(orbit, name + ("" if exact else ", first estimate"), told(real, "dry_mass_kg"), told(round(kg, -1), "dry_mass_kg"), state, text))
    out.extend(_parts(rocket, x, entered, k))
    return out


def _parts(rocket: Rocket, x: Line, entered: dict[str, float], k: int) -> list[Fact]:
    """Each part by itself: burn time, room in the tanks, and whether anything of the kind was ever built."""
    out = []
    for i, s in enumerate(rocket.stages):
        p, d, f, isp = (float(c[i, k]) for c in (x.propellant, x.dry, x.thrust, x.isp))
        burn = s.value("burn_s")
        touched = [key for key in ("propellant_kg", "thrust_vac_n", "isp_vac_s") if f"{i}.{key}" in entered]
        if burn and touched and not (s.solid and s.value("thrust_vac_n") is None):
            mean = p * isp * G0 / f
            low = BESIDE if s.role == "core" and len(rocket.first) > 1 else BURN[0]
            state = "agrees" if low <= mean / burn <= BURN[1] else "doubtful" if low * 0.8 <= mean / burn <= BURN[1] * 1.1 else "contradicts"
            out.append(Fact(f"{i}.burn", f"{s.name}: burn time", f"{burn:g} s", f"{mean:.0f} s at full thrust", state,
                            "Engines are throttled for part of the way, so the time at full thrust may be shorter than the published one, but not longer." if state != "contradicts" else
                            f"With this propellant the engines would burn for {mean:.0f} s. The published time is {burn:g} s.", f"{i}.propellant_kg" if f"{i}.propellant_kg" in entered else "", f"the burn time of {_stage(s)}"))
        room = volume(rocket, i)
        if room and f"{i}.propellant_kg" in entered:
            share = p / room
            state = "agrees" if share <= 1.0 else "doubtful" if share <= 1.1 else "contradicts"
            out.append(Fact(f"{i}.room", f"{s.name}: room in the tanks", f"at most {told(round(room, -2), 'dry_mass_kg')}", told(p, "dry_mass_kg"), state,
                            "The published length and width would hold it." if state == "agrees" else "The stage is too small for this much propellant.", f"{i}.propellant_kg", f"the propellant of {_stage(s)}", "Room"))
        if f"{i}.dry_mass_kg" in entered:
            expected = expect(rocket, i, x, k)
            low, a, b, high = usual.spread(s.solid)
            share = d / expected
            state = "agrees" if a <= share <= b else "doubtful" if low <= share <= high else "contradicts"
            word = "lighter" if share < 1 else "heavier"
            out.append(Fact(f"{i}.built", f"{s.name}: how it is built", f"{told(round(expected * a, -1), 'dry_mass_kg')} to {told(round(expected * b, -1), 'dry_mass_kg')} are usual", told(d, "dry_mass_kg"), state,
                            "Real stages of this size and with these propellants weigh about as much." if state == "agrees" else
                            f"{abs(share - 1) * 100:.0f} % {word} than expected. Few real stages are." if state == "doubtful" else f"{abs(share - 1) * 100:.0f} % {word} than expected. No stage of the register was ever built so {'light' if share < 1 else 'heavy'}.", f"{i}.dry_mass_kg", f"the empty mass of {_stage(s)}", "Usual"))
    return out


def _stage(s: Stage) -> str:
    return f"the {s.name[0].lower()}{s.name[1:]}"


def volume(rocket: Rocket, i: int) -> float | None:
    """The propellant that would fill the whole published length of a stage. Engines and skirts need some of it, so this is an upper limit."""
    s = rocket.stages[i]
    d, length = s.value("diameter_m"), s.value("length_m")
    if not d or not length:
        return None
    density = 1750.0 * 0.95 if s.solid else usual.FUELS[usual.SPACE[s.propellants]].density * 0.96
    return float(0.7854 * d * d * length * density)


def expect(rocket: Rocket, i: int, x: Line, k: int = 0) -> float:
    s = rocket.stages[i]
    p = float(x.propellant[i, k])
    if s.solid:
        return float(usual.case(p))
    above = 0.0 if s.role == "booster" else (rocket.whole("payload_leo_kg") or 0.0) + x.fairing + sum(float(x.dry[j, k] + x.propellant[j, k]) * x.count[j] for j in range(i + 1, len(rocket.stages)))
    return float(usual.body(s.propellants, p, s.value("diameter_m") or rocket.whole("diameter_m") or 3.0, above)) + usual.motor(s)[0]


def verdict(facts: list[Fact], left_open: int, thing: str = "rocket") -> tuple[str, str]:
    """The whole answer in one word and one sentence. `thing`: what is being completed."""
    against = [f for f in facts if f.state == "contradicts"]
    doubtful = [f for f in facts if f.state == "doubtful"]
    compared = [f for f in facts if f.state != "unknown" and f.published != "not published" and "." not in f.id and not f.id.startswith("push") and f.id != "hover"]
    if left_open:
        return "incomplete", f"{left_open} {'part is' if left_open == 1 else 'parts are'} still open."
    if against:
        return "contradicts", f"This cannot be the real {thing}: {_and([_short(f) for f in against])} {'does' if len(against) == 1 else 'do'} not fit what is published."
    if not compared:
        return "nothing", f"Nothing is published that this {thing} could be compared with. It may {'work' if thing == 'suit' else 'fly'}, but nobody can say whether the real one is like it."
    n = len(compared)
    what = "published facts" if thing == "rocket" else "things that can be compared"
    if doubtful:
        return "doubtful", f"No published fact excludes it, but {_and([_short(f) for f in doubtful])} {'is' if len(doubtful) == 1 else 'are'} unusual."
    return "agrees", f"It agrees with {f'the only {what[:-1] if thing == 'rocket' else 'thing that can be compared'}' if n == 1 else f'both {what}' if n == 2 else f'all {n} {what}'}{' about the whole rocket' if thing == 'rocket' else ''}. That does not prove that the real one is built like this: other parts may agree as well."


def _short(f: Fact) -> str:
    return f.short or "the " + (f.name[0].lower() + f.name[1:]).removesuffix(", first estimate")


def _and(x: list[str]) -> str:
    return x[0] if len(x) == 1 else ", ".join(x[:-1]) + " and " + x[-1]
