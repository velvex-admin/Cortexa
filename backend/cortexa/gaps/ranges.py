"""What could stand in the open places: many variants, and those that no published fact excludes.

The variants are spread evenly over everything that was ever built (a Sobol sequence, always the same one: nothing by chance). What is
left after the published facts have spoken is the range. Every place that the owner fills narrows the others, as in a puzzle.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.stats import qmc

from cortexa.gaps import facts as F
from cortexa.gaps import usual
from cortexa.gaps.quick import G0, Line, most
from cortexa.gaps.stages import Rocket, Slot, Stage
from cortexa.industry.register import register

MANY = 4096
FEW = 25  # fewer variants than this say nothing about a range
FAIRING = 72.0  # kg for each square metre of its width: that of Falcon 9
WHOLE, TIMES, SEVERAL = "the published mass at lift-off", "the published burn times", "several facts together"
PLACE = 28.6  # degrees: used when no pad of the rocket is known


@dataclass(slots=True)
class Prior:
    slot: Slot
    low: float
    high: float
    why: str


@dataclass(slots=True)
class Range:
    slot: Slot
    prior: Prior
    low: float | None = None  # not excluded
    high: float | None = None
    middle: float | None = None
    from_: float | None = None  # not even doubtful
    to: float | None = None

    @property
    def told(self) -> float:
        """How much the facts narrow it: 0 nothing, 1 to a single figure."""
        if self.low is None or self.high is None or self.prior.high <= self.prior.low:
            return 0.0
        return max(0.0, 1 - math.log(self.high / self.low) / math.log(self.prior.high / self.prior.low))


@dataclass(slots=True)
class Answer:
    ranges: list[Range]
    left: int  # variants that no fact excludes
    tried: int
    version: dict[str, float] = field(default_factory=dict)  # one of them, from the middle
    blocked: str = ""  # why none is left
    ignored: list[str] = field(default_factory=list)  # published facts that contradict the others and were left aside


def latitude(rocket: Rocket, pads: list[dict[str, Any]]) -> float:
    own = [abs(p["lat"]) for p in pads if rocket.id in p.get("rockets", [])]
    return min(own) if own else PLACE


def nose(rocket: Rocket) -> float:
    given = rocket.whole("fairing_mass_kg")
    if given is not None:
        return given
    wide = rocket.whole("fairing_diameter_m") or rocket.whole("diameter_m") or 3.0
    return FAIRING * wide**2


def sea(s: Stage) -> float | None:
    """Thrust at sea level, published for the stage or for its engine."""
    own = s.value("thrust_sl_n")
    if own is None and s.engine:
        one = (register().entries.get(s.engine, {}).get("figures", {}).get("thrust_sl_n") or {}).get("value")
        own = one * s.engines if one else None
    return own


def _first(rocket: Rocket) -> float | None:
    """The mass at lift-off, published or from the thrust."""
    whole = rocket.whole("liftoff_mass_kg")
    if whole:
        return whole
    thrust = rocket.whole("liftoff_thrust_n") or sum((sea(rocket.stages[i]) or 0.0) * rocket.stages[i].count for i in rocket.first)
    if thrust:
        return thrust / (1.4 * G0)
    held = [s.value("propellant_kg") for s in rocket.stages]
    if held and all(held):
        return sum(float(p or 0) * s.count for p, s in zip(held, rocket.stages, strict=True)) / 0.9
    leo = rocket.whole("payload_leo_kg")
    return leo * 32 if leo else None


def priors(rocket: Rocket) -> dict[str, Prior]:
    """What was ever built, for every open place."""
    whole = _first(rocket)
    out: dict[str, Prior] = {}
    for slot in rocket.slots:
        if slot.stage < 0:
            tall = rocket.whole("height_m")
            guess = tall / 15 if tall else ((whole or 3e5) / 3e5) ** (1 / 3) * 3.4
            out[slot.id] = Prior(slot, guess * 0.75, guess * 1.45, "Real rockets are 10 to 20 times as tall as they are wide.")
            continue
        s, i = rocket.stages[slot.stage], slot.stage
        upper = s.role not in ("booster", "core")
        if slot.key == "isp_vac_s":
            low, high = usual.impulse(s.propellants, upper)
            ground = s.value("isp_sl_s")
            if ground and not s.solid:  # what the same engine gains in vacuum, from the register: 4 to 25 %, with hydrogen 24 to 35 %
                gain = (1.15, 1.42) if "lh2" in s.propellants else (1.03, 1.27)
                low, high = max(low, ground * gain[0]), max(min(high, ground * gain[1]), ground * gain[0] * 1.03)
            out[slot.id] = Prior(slot, low * 0.99, high * 1.01, "Real engines with these propellants" + (", made for space." if upper else ", lit on the ground."))
        elif slot.key == "thrust_vac_n":
            ground = sea(s)
            if ground and not upper:
                out[slot.id] = Prior(slot, ground * 1.04, ground * 1.18, "The published thrust at sea level, and what engines gain in vacuum.")
            elif not upper:
                share = 1.0 / max(sum(rocket.stages[k].count for k in rocket.first), 1)
                f = (rocket.whole("liftoff_thrust_n") or (whole or 1e5) * G0 * 1.5) * share
                out[slot.id] = Prior(slot, f * 0.85, f * 1.4, "The thrust that lifts a rocket of this mass as real ones rise.")
            else:
                behind = len([k for k in range(i) if rocket.stages[k].role != "booster"])
                f = (whole or 1e5) * G0 * 0.22 ** max(behind, 1)
                out[slot.id] = Prior(slot, f * 0.25, f * 3.5, "Upper stages of real rockets push with 0.3 to 1.5 times the weight they carry.")
        elif slot.key == "propellant_kg":
            low, high, why = _propellant(rocket, i, whole)
            out[slot.id] = Prior(slot, low, high, why)
        elif slot.key == "dry_mass_kg":
            low, _, _, high = usual.spread(s.solid)
            p = s.value("propellant_kg")
            ends = (p, p) if p is not None else _propellant(rocket, i, whole)[:2]
            wide = s.value("diameter_m") or rocket.whole("diameter_m") or 3.0
            expected = [float(usual.case(q)) if s.solid else float(usual.body(s.propellants, q, wide, usual.carried(rocket, i))) + usual.motor(s)[0] for q in ends]
            out[slot.id] = Prior(slot, expected[0] * low, expected[1] * high, "Real stages with these propellants, from the lightest to the heaviest ever built.")
    return out


def _propellant(rocket: Rocket, i: int, whole: float | None) -> tuple[float, float, str]:
    s = rocket.stages[i]
    burn, f, isp = s.value("burn_s"), s.value("thrust_vac_n") or ((sea(s) or 0.0) * 1.1 or None), s.value("isp_vac_s") or (sum(usual.impulse(s.propellants, s.role not in ("booster", "core"))) / 2)
    if burn and f:
        full = f * burn / (isp * G0)
        return full * (F.BESIDE if s.role == "core" and len(rocket.first) > 1 else F.BURN[0]), full * F.BURN[1], "The published thrust and burn time. Throttled engines burn less."
    m = whole or 1e5
    sides = sum(x.count for x in rocket.stages if x.role == "booster")
    if s.role == "booster":
        low, high = 0.12 * m / s.count, 0.8 * m / s.count
    elif s.role == "core":
        low, high = (0.15 * m, 0.6 * m) if sides else (0.5 * m, 0.88 * m)
    else:
        behind = len([k for k in range(i) if rocket.stages[k].role != "booster"])
        low, high = m * 0.03 / 3.0 ** max(behind - 1, 0), m * 0.34 / 2.2 ** max(behind - 1, 0)
    if (room := F.volume(rocket, i)) and room > low:
        high = min(high, room)
        return low, high, "The share of the whole mass that stages in this place have, and the room that the published length gives."
    return low, high, "The share of the whole mass that stages in this place have in real rockets."


def columns(rocket: Rocket, given: dict[str, float], free: dict[str, np.ndarray], lat: float, n: int, target: np.ndarray | None = None) -> Line:
    """The stages as columns. `given`: single figures; `free`: whole columns, an empty mass there as a share of what is expected.
    `target`: masses at lift-off that the open propellants together have to make up."""
    count = len(rocket.stages)
    out = {k: np.zeros((count, n)) for k in ("propellant_kg", "dry_mass_kg", "thrust_vac_n", "isp_vac_s", "thrust_sl_n")}
    for i, s in enumerate(rocket.stages):
        for key in ("propellant_kg", "isp_vac_s", "thrust_vac_n"):
            v = free.get(f"{i}.{key}")
            if v is None:
                v = given.get(f"{i}.{key}", s.value(key))
            out[key][i] = np.nan if v is None else v
        if s.solid:  # as in the flight: the whole push spread over the burn
            burn = s.value("burn_s")
            if burn:
                out["thrust_vac_n"][i] = out["propellant_kg"][i] * out["isp_vac_s"][i] * G0 / burn
    fairing, payload = nose(rocket), rocket.whole("payload_leo_kg") or 0.0
    loose = [i for i in range(count) if f"{i}.propellant_kg" in free]
    for _ in range(4 if target is not None and loose else 1):
        above = np.full(n, payload + fairing)
        for i in range(count - 1, -1, -1):
            s, p = rocket.stages[i], out["propellant_kg"][i]
            share = free.get(f"{i}.dry_mass_kg")
            if share is not None:
                expected = usual.case(p) if s.solid else usual.body(s.propellants, p, given.get("rocket.diameter_m") or s.value("diameter_m") or rocket.whole("diameter_m") or 3.0, 0.0 if s.role == "booster" else above) + usual.motor(s)[0]
                out["dry_mass_kg"][i] = expected * share
            else:
                v = given.get(f"{i}.dry_mass_kg", s.value("dry_mass_kg"))
                out["dry_mass_kg"][i] = np.nan if v is None else v
            if s.role != "booster":
                above = above + (p + out["dry_mass_kg"][i]) * s.count
        if target is None or not loose:
            break
        counts = np.array([s.count for s in rocket.stages])[:, None]
        whole = ((out["propellant_kg"] + out["dry_mass_kg"]) * counts).sum(0) + fairing + payload
        mine = (out["propellant_kg"][loose] * counts[loose]).sum(0)
        k = np.clip((mine + target - whole) / mine, 0.05, 20.0)
        out["propellant_kg"][loose] *= k
    if target is not None and loose:  # solid motors: their thrust follows from the propellant
        for i, s in enumerate(rocket.stages):
            if s.solid and s.value("burn_s"):
                out["thrust_vac_n"][i] = out["propellant_kg"][i] * out["isp_vac_s"][i] * G0 / float(s.value("burn_s") or 100.0)
    for i, s in enumerate(rocket.stages):
        if i not in rocket.first:
            continue
        ground, vac = sea(s), out["thrust_vac_n"][i]
        if s.solid:
            known = s.value("thrust_vac_n")
            out["thrust_sl_n"][i] = vac * (min(ground / known, 0.95) if ground and known else 0.92)
        else:
            out["thrust_sl_n"][i] = ground if ground else vac * (0.7 if "lh2" in s.propellants else 0.9)
    return Line(out["dry_mass_kg"], out["propellant_kg"], out["thrust_vac_n"], out["isp_vac_s"], out["thrust_sl_n"], tuple(s.count for s in rocket.stages), tuple(s.role for s in rocket.stages),
                tuple(s.solid for s in rocket.stages), fairing, lat)


def fixed(rocket: Rocket, id: str, masses: np.ndarray, lat: float) -> Line:
    """Variants that differ in one empty mass only, given in kilograms."""
    x = columns(rocket, {id: 1.0}, {}, lat, len(masses))
    x.dry[int(id.split(".")[0])] = masses
    return x


def one(rocket: Rocket, values: dict[str, float], lat: float) -> Line | None:
    """A single variant, if nothing is open any more."""
    x = columns(rocket, values, {}, lat, 1)
    whole = all(np.isfinite(c).all() and (c > 0).all() for c in (x.dry, x.propellant, x.thrust, x.isp))
    return x if whole and (rocket.whole("diameter_m") or values.get("rocket.diameter_m")) else None


def explore(rocket: Rocket, values: dict[str, float], lat: float, *, offset: float = 0.0, free: tuple[str, ...] | None = None, many: int = MANY, without: tuple[str, ...] = (), exact: bool = False) -> Answer:
    """The ranges of the places that `values` leaves open. `free`: these places instead, whatever is known of them. `without`: facts left aside.
    `exact`: `offset` comes from a full test of this very rocket, so that no allowance for the quick estimate is needed."""
    before = priors(rocket)
    loose = [s for s in rocket.slots if (s.id in free if free is not None else s.id not in values and s.state == "open")]
    if not loose:
        return Answer([], 0, 0)
    sampled = [s for s in loose if s.stage >= 0]
    whole = rocket.whole("liftoff_mass_kg")
    dims = max(len(sampled) + (1 if whole else 0), 1)
    u = (qmc.Sobol(dims, scramble=False).random(many) + 0.5 / many) % 1.0
    columns_: dict[str, np.ndarray] = {}
    for k, s in enumerate(sampled):
        p = before[s.id]
        if s.key == "dry_mass_kg":
            low, _, _, high = usual.spread(rocket.stages[s.stage].solid)
        else:
            low, high = p.low, p.high
        columns_[s.id] = low * (high / low) ** u[:, k]
    target = whole * (F.MASS[0] + (F.MASS[1] - F.MASS[0]) * u[:, -1]) if whole and WHOLE not in without else None
    with np.errstate(all="ignore"):
        x = columns(rocket, values, columns_, lat, many, target)
        good, firm, why = _hold(rocket, x, before, {s.id for s in sampled}, lat, offset, without, exact)
    plain = np.ones(many, bool)  # built as most real stages are
    for s in sampled:
        if s.key == "dry_mass_kg":
            _, a, b, _ = usual.spread(rocket.stages[s.stage].solid)
            plain &= (columns_[s.id] >= a) & (columns_[s.id] <= b)
        elif s.key == "thrust_vac_n" and s.stage not in rocket.first:
            above = (rocket.whole("payload_leo_kg") or 0.0) + x.fairing + sum((x.dry[k] + x.propellant[k]) * x.count[k] for k in range(s.stage, len(rocket.stages)))
            plain &= x.thrust[s.stage] / (above * G0) > 0.6
    out = []
    n = int(good.sum())
    keys = {"propellant_kg": x.propellant, "dry_mass_kg": x.dry, "thrust_vac_n": x.thrust, "isp_vac_s": x.isp}
    picked = np.flatnonzero(good)
    for s in loose:
        r = Range(s, before[s.id])
        if s.stage < 0:
            r.low, r.high, r.middle = before[s.id].low, before[s.id].high, math.sqrt(before[s.id].low * before[s.id].high)
        elif n >= FEW:
            c = keys[s.key][s.stage][picked]
            r.low, r.middle, r.high = (float(q) for q in np.quantile(c, (0.01, 0.5, 0.99)))
            if firm.sum() >= FEW:
                r.from_, r.to = (float(q) for q in np.quantile(keys[s.key][s.stage][firm], (0.05, 0.95)))
        out.append(r)
    answer = Answer(out, n, many)
    if n >= FEW:
        spots = np.array([np.log(keys[s.key][s.stage][picked] / float(r.middle or 1)) / math.log((r.high or 1) / (r.low or 1) + 1e-9) for s, r in zip(loose, out, strict=True) if s.stage >= 0])
        far = (spots**2).sum(0) + np.where(plain[picked], 0.0, 2e3) + np.where(firm[picked], 0.0, 1e3)
        best = picked[int(np.argmin(far))]
        answer.version = {s.id: neat(float(keys[s.key][s.stage][best])) if s.stage >= 0 else neat(float(r.middle or 0)) for s, r in zip(loose, out, strict=True)}
    else:
        answer.blocked = why
    answer.ignored = list(without)
    return answer


def consistent(rocket: Rocket, lat: float) -> tuple[str, ...]:
    """Published facts of this rocket that contradict its other published facts, before the owner has entered anything."""
    without: tuple[str, ...] = ()
    for _ in range(3):
        a = explore(rocket, {}, lat, without=without, many=2048)
        if not a.blocked:
            break
        names = [WHOLE, *(f"the published {F.NAMES[k][1][0].lower() + F.NAMES[k][1][1:]}" for k in F.orbits(rocket, lat)), TIMES]
        worst = next((n for n in names if n not in without), "") if a.blocked == SEVERAL else a.blocked.split(" and ")[0]
        if not worst or worst in without:
            break
        without = (*without, worst)
    return without


def neat(v: float) -> float:
    """Three figures: more would claim what nobody knows."""
    return float(f"{v:.3g}")


def _hold(rocket: Rocket, x: Line, before: dict[str, Prior], sampled: set[str], lat: float, offset: float, without: tuple[str, ...] = (), exact: bool = False) -> tuple[np.ndarray, np.ndarray, str]:
    """Which variants no published fact excludes, and which fact excludes most of those that everything else would allow."""
    n = x.dry.shape[1]
    tests: dict[str, np.ndarray] = {}
    sure = np.ones(n, bool)  # variants that no fact calls doubtful
    leo = rocket.whole("payload_leo_kg") or 0.0
    total = x.mass + leo
    if whole := rocket.whole("liftoff_mass_kg"):
        tests[WHOLE] = (total / whole >= F.MASS[0] - 0.005) & (total / whole <= F.MASS[1] + 0.005)
    push = sum(x.sea[i] * x.count[i] for i in rocket.first) / (total * G0) if rocket.first else np.ones(n) * 1.5
    tests["the push at lift-off that every real rocket has"] = (push >= F.RISE[0]) & (push <= F.RISE[1])
    for k in F.orbits(rocket, lat):
        share = most(x, k, offset) / float(rocket.whole(F.NAMES[k][0]) or 1)
        tests[f"the published {F.NAMES[k][1][0].lower() + F.NAMES[k][1][1:]}"] = F.payload_states(share, exact) < 2
        sure &= (share >= 1.0) & (share <= F.OFTEN)
    fine, times = np.ones(n, bool), np.ones(n, bool)
    for i, s in enumerate(rocket.stages):
        if f"{i}.propellant_kg" in sampled:
            p = before[f"{i}.propellant_kg"]
            holds = (x.propellant[i] >= p.low * 0.98) & (x.propellant[i] <= p.high * 1.02)
            if s.value("burn_s"):
                times &= holds
            else:
                fine &= holds
        if s.solid and s.value("burn_s") is None and {f"{i}.propellant_kg", f"{i}.thrust_vac_n"} & sampled:
            burn = x.propellant[i] * x.isp[i] * G0 / x.thrust[i]
            fine &= (burn > 38) & (burn < 165)
        elif not s.solid and s.role not in ("booster", "core") and f"{i}.thrust_vac_n" in sampled:
            above = leo + x.fairing + sum((x.dry[k] + x.propellant[k]) * x.count[k] for k in range(i, len(rocket.stages)))
            fine &= x.thrust[i] / (above * G0) > 0.15
    tests[TIMES] = times
    tests["what stages in this place were ever like"] = fine
    tests = {k: v for k, v in tests.items() if k not in without}
    good = np.logical_and.reduce(list(tests.values()))
    if good.sum() >= FEW:
        return good, good & sure, ""
    alone = {k: int(np.logical_and.reduce([v for j, v in tests.items() if j != k]).sum()) for k in tests}
    ranked = sorted(alone, key=lambda k: -alone[k])
    if alone[ranked[0]] < FEW:
        return good, good & sure, SEVERAL
    against = [k for k in ranked if alone[k] >= FEW]
    return good, good & sure, " and ".join(against[:2])
