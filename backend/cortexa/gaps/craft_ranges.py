"""What could stand in the open places of a lander or a ship, and what the published facts say to it (D-93).

The judges are few, because little is published: the whole mass, the way that the craft has to fly with its propellant, the push that a
landing needs, a published change of speed, and what craft of this kind were ever like.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.flight.vehicle import G0
from cortexa.gaps import puzzle
from cortexa.gaps.crafts import KEYS, START, Craft, every, stack
from cortexa.gaps.facts import STATES, Fact
from cortexa.gaps.ranges import Answer, Prior
from cortexa.gaps.stages import Slot, told
from cortexa.gaps.way import LEGS, WEAK, Flown, Stack, march
from cortexa.industry.register import register

# measured on craft whose figures are published (`craft_trial.py`)
MASS, MASS_WIDE = (0.955, 1.045), (0.93, 1.08)  # sum of the parts against the published mass: 0.978 to 1.005
LACKS = 0.03  # share of the speed asked for that may be missing before it is called impossible
SPARE = {"moon": (1.45, 1.9), "mars": (2.4, 3.4), "station": (3.2, 6.0)}  # speed that the parts have, as a share of what the way asks: usual, and the most. Real craft: 1.10 to 1.43; 1.35 and 2.35; 1.16 to 2.95
SPEED, SPEED_WIDE = (0.94, 1.2), (0.9, 1.3)  # calculated against published change of speed: 0.96 to 1.19
PUSH = 7.0  # times the weight at touchdown: the most that is usual; 2.0 to 3.6 in real landers
CLASSES: dict[str, tuple[float, float, str]] = {  # empty mass as a share of empty mass and propellant, in real ones
    "lander": (0.15, 0.45, "Real landers for the Moon: a fifth to a third of the mass without load is structure, the rest propellant."),
    "ascent": (0.28, 0.62, "Real craft that rise from the Moon: half of the mass is structure, cabin or samples."),
    "tug": (0.08, 0.50, "Real craft that push others to the Moon: a tenth to a half of the mass is structure."),
    "service": (0.45, 0.88, "Real service modules for stations: two thirds of the mass is structure, one third propellant."),
    "cargo": (0.60, 0.93, "Real cargo ships for stations: three quarters to nine tenths of the mass without load is structure."),
    "capsule": (0.60, 0.92, "Real capsules with engines of their own: three quarters of the mass is structure."),
    "cone": (0.78, 0.95, "Real landers for Mars: nine tenths of the entry mass are shell, parachute and lander."),
}
IMPULSE = {"nto/mmh": (285.0, 330.0), "nto/udmh": (285.0, 325.0), "monopropellant": (212.0, 238.0), "lox/ch4": (310.0, 383.0), "lox/lh2": (438.0, 467.0), "other": (255.0, 330.0)}
IMPULSE_WHY = {"nto/mmh": "Real engines of spacecraft with two liquids that light by themselves.", "nto/udmh": "Real engines of spacecraft with two liquids that light by themselves.", "monopropellant": "Real engines that let one liquid break down over a catalyst.",
               "lox/ch4": "From small engines without pumps to the best with methane.", "lox/lh2": "Real engines with hydrogen for space.", "other": "Small engines with liquids that keep at room temperature."}
WHOLE, WAY, CHANGE, KIND, LANDS, THROW = "the published mass", "the way that it has to fly", "the published change of speed", "what craft of this kind were ever like", "the push that a landing needs", "what its rocket can throw"
ORDER = [CHANGE, WHOLE, THROW, WAY]


def shares(c: Craft, i: int) -> tuple[float, float, str]:
    """How much of a part is structure in real ones of its kind."""
    if like := c.way.get("like"):
        p, d = twin(like)
        s = d / (p + d)
        name = register().get(like["entry"])["name"]
        return s * 0.7, 1 - (1 - s) * 0.88 if s < 0.3 else min(s * 1.4, 0.95), f"It is said to be built like {name}, where {s * 100:.0f} % of the mass is structure."
    return CLASSES[family(c, i)]


def family(c: Craft, i: int) -> str:
    p, start = c.parts[i], c.way.get("start")
    if p.shell == "cone":
        return "cone"
    if p.shell == "capsule":
        return "capsule"
    if p.look == "ascent":
        return "ascent"
    if start == "station":
        return "cargo" if len(c.parts) == 1 else "service"
    return "tug" if p.look == "service" else "lander"


def propellants(c: Craft) -> str:
    return str(c.way.get("propellants") or "nto/mmh")


@dataclass(slots=True)
class Drawn:
    """Variants, and the figure of every open place in each of them."""

    x: Stack
    columns: dict[str, np.ndarray]


def bounds(c: Craft) -> tuple[float, float, str]:
    """The whole mass, where it is not published."""
    if like := c.way.get("like"):
        p, d = twin(like)
        return (p + d) * 0.7, (p + d) * 1.25, "It is built like a craft whose masses are known."
    known = sum(p.value("dry_mass_kg") or 0.0 for p in c.parts) + c.load
    if c.load and not known > 1.5 * c.load:
        low, high = {"moon": (2.6, 9.0), "moon-way": (4.5, 15.0), "mars": (4.0, 9.0), "station": (2.0, 5.0)}.get(str(c.way.get("start")), (3.0, 12.0))
        low, high = c.load * low, c.load * high
        if c.carrier:
            high = max(min(high, c.carrier[1] * 1.1), low * 1.5)
        return low, high, "Real craft weigh several times what they carry, on this way."
    return known * 1.3, known * 6.5, "The empty mass, and the propellant that real craft of this kind hold with it."


def twin(like: dict[str, Any]) -> tuple[float, float]:
    """Propellant and empty mass of the real thing that this one is said to be built like."""
    e = register().get(like["entry"])
    p = (e.get("parts") or e.get("stages"))[like["part"]]["figures"]
    return float(p["propellant_kg"]["value"]), float(p["dry_mass_kg"]["value"])


def draw(c: Craft, values: dict[str, float], loose: list[Slot], many: int, without: tuple[str, ...] = ()) -> Drawn:
    """Variants spread over everything that was ever built; what is published, or entered, stands fast in all of them."""
    masses = [s for s in loose if s.key in ("propellant_kg", "dry_mass_kg")]
    dims = len(loose) + 1
    u = puzzle.spread(dims, many)
    ids = {s.id: k for k, s in enumerate(loose)}
    n = len(c.parts)
    x = {k: np.zeros((n, many)) for k in KEYS}
    fixed = np.full(many, c.load)
    free: list[tuple[int, str]] = []
    known = c.mass if WHOLE not in without else None
    if known:
        whole = known * (MASS[0] + (MASS[1] - MASS[0]) * u[:, -1])
    else:
        low, high, _ = bounds(c)
        whole = low * (high / low) ** u[:, -1]
    counted = c.counted
    fast = sum(values.get(f"{i}.{k}", c.parts[i].value(k)) or 0.0 for i in counted for k in ("propellant_kg", "dry_mass_kg") if f"{i}.{k}" not in ids and not (c.parts[i].passive and k == "propellant_kg"))
    for i, p in enumerate(c.parts):
        for k in ("propellant_kg", "dry_mass_kg"):
            v = values.get(f"{i}.{k}", p.value(k))
            if f"{i}.{k}" in ids:
                continue
            x[k][i] = 0.0 if v is None or (p.passive and k == "propellant_kg") else v
            if i in counted:
                fixed = fixed + x[k][i]
        a, b, _ = shares(c, i)
        dry, fuel = ids.get(f"{i}.dry_mass_kg"), ids.get(f"{i}.propellant_kg")
        if p.passive:
            if dry is not None:
                if i in counted:
                    x["dry_mass_kg"][i] = whole * (0.15 + 0.5 * u[:, dry])
                    free.append((i, "dry_mass_kg"))
                else:  # a cruise stage: a seventh to a fifth of what it carries, in real ones
                    x["dry_mass_kg"][i] = whole * 0.08 * 4.0 ** u[:, dry]
        elif dry is not None and fuel is not None:
            share = a + (b - a) * u[:, dry]
            size = np.maximum(whole - fast - c.load, 1.0) * 0.12 * (1 / 0.12) ** u[:, fuel]  # how the free mass is shared among the parts
            x["dry_mass_kg"][i], x["propellant_kg"][i] = share * size, (1 - share) * size
            free += [(i, "dry_mass_kg"), (i, "propellant_kg")]
        elif dry is not None:
            share = a + (b - a) * u[:, dry]
            x["dry_mass_kg"][i] = x["propellant_kg"][i] * share / (1 - share)
            free.append((i, "dry_mass_kg"))
        elif fuel is not None:
            share = a + (b - a) * u[:, fuel]
            x["propellant_kg"][i] = x["dry_mass_kg"][i] * (1 - share) / share
            free.append((i, "propellant_kg"))
    if masses and (known or any(sum(1 for i, _ in free if i == j) == 2 for j, _ in free)):  # the free masses together make up the whole
        rest = np.maximum(whole - fixed, 1e-3)
        now = sum(x[k][i] for i, k in free if i in counted)
        for i, k in free:
            x[k][i] = x[k][i] * rest / np.maximum(now, 1e-9)
    for i, p in enumerate(c.parts):
        if p.passive:
            continue
        low, high = IMPULSE[propellants(c)]
        k = ids.get(f"{i}.isp_s")
        x["isp_s"][i] = low * (high / low) ** u[:, k] if k is not None else values.get(f"{i}.isp_s", p.value("isp_s")) or np.nan
        k = ids.get(f"{i}.thrust_n")
        if k is not None:
            total = (x["dry_mass_kg"] + x["propellant_kg"])[[j for j in counted if j >= i]].sum(0) + c.load  # what stands on this engine
            a, b = {"moon-way": (0.09, 1.1), "moon": (0.2, 1.4), "mars": (0.45, 1.6), "station": (0.003, 0.35), "earth": (0.1, 1.2)}[str(c.way["start"])]
            x["thrust_n"][i] = total * G0 * a * (b / a) ** u[:, k]
        else:
            x["thrust_n"][i] = values.get(f"{i}.thrust_n", p.value("thrust_n")) or np.nan
    s = Stack(x["dry_mass_kg"], x["propellant_kg"], x["thrust_n"], x["isp_s"], c.load)
    out = {f"{i}.{k}": x[k][i] for i in range(n) for k in KEYS}
    for slot in loose:
        if slot.key == "diameter_m":
            wide = c.whole("diameter_m") or 3.5
            out[slot.id] = wide * (0.6 + 0.9 * u[:, ids[slot.id]])
    return Drawn(s, out)


@dataclass(slots=True)
class Measure:
    """Everything that is compared with a published fact, for each variant."""

    mass: np.ndarray
    way: Flown
    longest: Flown  # with the legs of which nobody has said who flies them
    ratio: np.ndarray  # speed that is there against speed that is asked, for the part that is nearest to its limit
    most: np.ndarray  # the same against the longest way, for the part with most to spare
    speed: np.ndarray  # change of speed of all parts, one after the other
    share: dict[int, np.ndarray]  # empty mass of each part against empty mass and propellant


def measure(c: Craft, x: Stack) -> Measure:
    counted = c.counted
    mass = (x.dry + x.propellant)[counted].sum(0) + c.load
    with np.errstate(all="ignore"):
        way, far = march(x, c.legs), march(x, c.legs, all_=True)
        n = len(mass)
        ratio, most = np.full(n, np.inf), np.zeros(n)
        for i in range(len(c.parts)):
            asked = way.asked[i]
            mine = [g for g in c.legs if i in g["by"]]
            if not (asked > 0).any() or mine and mine[-1]["by"][-1] != i:  # a part that is burnt empty before the next takes over has nothing to spare, by design
                continue
            left = np.nan_to_num(way.spare[i])
            ratio = np.minimum(ratio, 1 + left / np.maximum(asked, 1e-9))
            stays = far.short < 0.5  # it could fly even the longest way: only what is left after that is too much
            wide = np.where(stays, 1 + np.nan_to_num(far.spare[i]) / np.maximum(far.asked[i], 1e-9), 1.0) if any(g.get("maybe") for g in c.legs) else 1 + left / np.maximum(asked, 1e-9)
            most = np.maximum(most, wide)
        whole = sum(way.asked) + 1e-9
        ratio = np.where(way.short > 0.5, 1 - way.short / whole, ratio)
        speed, m = np.zeros(n), mass.copy()
        for i, p in enumerate(c.parts):
            if p.passive or i not in counted:
                continue
            speed += x.isp[i] * G0 * np.log(m / np.maximum(m - x.propellant[i], 1e-9))
            m = m - x.propellant[i] - x.dry[i]
        share = {i: x.dry[i] / np.maximum(x.dry[i] + x.propellant[i], 1e-9) for i, p in enumerate(c.parts) if not p.passive}
    return Measure(mass, way, far, ratio, most, speed, share)


def _grade(v: np.ndarray, usual: tuple[float, float], wide: tuple[float, float]) -> np.ndarray:
    """0 agrees, 1 doubtful, 2 contradicts."""
    return np.where((v >= usual[0]) & (v <= usual[1]), 0, np.where((v >= wide[0]) & (v <= wide[1]), 1, 2))


def world(c: Craft) -> str:
    return {"mars": "mars", "station": "station"}.get(str(c.way.get("start")), "moon")


def grades(c: Craft, m: Measure) -> dict[str, np.ndarray]:
    """What each published fact says to each variant."""
    n = len(m.mass)
    out: dict[str, np.ndarray] = {}
    if c.mass:
        out[WHOLE] = _grade(m.mass / c.mass, MASS, MASS_WIDE)
    elif c.carrier:
        out[THROW] = _grade(m.mass / c.carrier[1], (0.0, 1.05), (0.0, 1.25))
    if c.delta_v:
        out[CHANGE] = _grade(m.speed / c.delta_v, SPEED, SPEED_WIDE)
    if c.legs:
        usual, most = SPARE[world(c)]
        out[WAY] = np.where(m.ratio < 1 - LACKS, 2, np.where(m.most > most, 2, np.where((m.ratio < 1.0) | (m.most > usual), 1, 0)))
    if m.way.push:
        worst = np.zeros(n, int)
        for do, _, push in m.way.push:
            weak = WEAK[do]
            worst = np.maximum(worst, np.where(push < 0.9 * weak, 2, np.where((push < weak) | (push > PUSH * (3 if do == "mars" else 1)), 1, 0)))
        out[LANDS] = worst
    return out


def explore(c: Craft, values: dict[str, float], *, free: tuple[str, ...] | None = None, many: int = puzzle.MANY, without: tuple[str, ...] = ()) -> Answer:
    loose = [s for s in c.slots if (s.id in free if free is not None else s.id not in values and s.state == "open")]
    if not loose:
        return Answer([], 0, 0)
    with np.errstate(all="ignore"):
        d = draw(c, values, loose, many, without)
        m = measure(c, d.x)
        g = grades(c, m)
    tests = {k: v < 2 for k, v in g.items()}
    sure = np.logical_and.reduce([v < 1 for v in g.values()]) if g else np.ones(many, bool)
    kind, plain = np.ones(many, bool), np.ones(many, bool)
    for i, share in m.share.items():
        if any(s.stage == i and s.key in ("dry_mass_kg", "propellant_kg") for s in loose):
            a, b, _ = shares(c, i)
            kind &= (share >= a) & (share <= b)
            plain &= (share >= a + 0.2 * (b - a)) & (share <= b - 0.2 * (b - a))
    for s in loose:
        if s.key == "dry_mass_kg":
            kind &= d.columns[s.id] > 0
    tests[KIND] = kind
    for s in loose:  # what cannot be a figure at all
        tests[KIND] &= np.isfinite(d.columns[s.id])
    before = puzzle.priors(loose, d.columns, lambda s: why(c, s))
    return puzzle.answer(loose, d.columns, puzzle.Judged(tests, sure, plain), before, without)


def why(c: Craft, s: Slot) -> str:
    """Where the ends of the range come from."""
    if s.key == "isp_s":
        return IMPULSE_WHY[propellants(c)]
    if s.key == "thrust_n":
        return {"station": "Real ships for stations push with a three-hundredth to a third of their weight on Earth.", "mars": "Real Mars landers push with half to one and a half times their weight on Earth."}.get(
            str(c.way.get("start")), "Real craft on this way push with a tenth to the whole of their weight on Earth.")
    if s.key == "diameter_m":
        return "Three fifths to one and a half times the width of the whole craft."
    text = shares(c, s.stage)[2] if not c.parts[s.stage].passive else "The share of the whole mass that such a part has."
    return text + ("" if c.mass else " " + bounds(c)[2])


def priors(c: Craft) -> dict[str, Prior]:
    """What was ever built, for every place, with only the published figures fast."""
    return _priors(c.id)


@lru_cache(maxsize=128)
def _priors(id: str) -> dict[str, Prior]:
    c = next(x for x in every() if x.id == id)
    out: dict[str, Prior] = {}
    for loose in ([s for s in c.slots if s.state == "open"], *([s] for s in c.slots if s.state == "estimate")):
        if loose:
            with np.errstate(all="ignore"):
                d = draw(c, {}, loose, 1024)
            out |= puzzle.priors(loose, d.columns, lambda s: why(c, s))
    return out


@lru_cache(maxsize=128)
def ignored(id: str) -> tuple[str, ...]:
    c = next(x for x in every() if x.id == id)
    return puzzle.consistent(explore, c, ORDER) if c.open else ()


# -- one variant, in words ---------------------------------------------------------------------------------------------------------------

def judge(c: Craft, values: dict[str, float], *, k: int = 0, x: Stack | None = None, exact: dict[str, Any] | None = None) -> list[Fact]:
    """What the published facts say to one version. `exact`: what the full test found, in place of the first estimate."""
    x = x or stack(c, values)
    if x is None:
        return []
    with np.errstate(all="ignore"):
        m = measure(c, x)
        g = grades(c, m)
    out: list[Fact] = []

    def add(id: str, name: str, published: str, calculated: str, grade: int, texts: tuple[str, str, str], short: str = "") -> None:
        out.append(Fact(id, name, published, calculated, STATES[grade], texts[grade], short=short, label="Needed" if id.startswith("push") else "Published"))
    mass = float(m.mass[k])
    if c.mass:
        s = mass / c.mass
        far = f"The parts together are {abs(s - 1) * 100:.0f} % too {'heavy' if s > 1 else 'light'}."
        add("mass", "Mass of the whole craft", told(c.mass, "dry_mass_kg"), told(round(mass, 1 if mass < 100 else 0), "dry_mass_kg"), int(g[WHOLE][k]),
            ("In craft whose parts are known the sum differs by up to 2 %.", far + " In craft whose parts are known it is never more than 2 %; published masses are often rounded.", far + " In craft whose parts are known it is never more than 2 %."), "the mass of the whole craft")
    elif c.carrier:
        s = mass / c.carrier[1]
        add("throw", f"What {c.carrier[0]} can throw there", told(c.carrier[1], "dry_mass_kg"), told(round(mass), "dry_mass_kg"), int(g[THROW][k]),
            ("The rocket can carry it.", "A little more than the published figure of the rocket.", f"The rocket that is to carry it can throw no more than {told(c.carrier[1], 'dry_mass_kg')} there."), "its weight on the rocket")
    if c.delta_v:
        v = float(m.speed[k])
        s = v / c.delta_v
        add("change", "Change of speed with full tanks", f"{c.delta_v:,.0f} m/s", f"{v:,.0f} m/s", int(g[CHANGE][k]),
            ("In craft whose figures are known the calculation gives between 4 % less and 19 % more, because makers hold something back.", f"{abs(s - 1) * 100:.0f} % {'more' if s > 1 else 'less'} than published. That is unusual.",
             f"{abs(s - 1) * 100:.0f} % {'more' if s > 1 else 'less'} than published. No craft whose figures are known lies so far away."), "the change of speed")
    if c.legs:
        out.append(_way(c, m, g, k, exact))
    for do, i, push in m.way.push:
        p, weak = float(push[k]), WEAK[do]
        name = {"land": "Push at touchdown", "rise": "Push at lift-off from the Moon", "mars": "Push when the parachute is gone"}[do]
        where = "there" if do == "mars" else "on the Moon"
        grade = 2 if p < 0.9 * weak else 1 if p < weak or p > PUSH * (3 if do == "mars" else 1) else 0
        add(f"push-{do}", name, f"at least {weak:g} times the weight {where}", f"{p:.1f} times", grade,
            ("The engine is strong enough to steer.", f"Hardly enough to steer: about {weak:g} times the weight is needed." if p < weak else "Far more than real craft have. The engine could hardly be throttled low enough.",
             f"Too weak. {c.parts[i].name} could not be brought to a stop above the ground." if do != "rise" else "Too weak to lift off."), {"land": "the push of its engine at touchdown", "rise": "the push at lift-off", "mars": "the push of its engine"}[do])
        low = c.parts[i].value("throttle_min_pct")
        if do == "land" and low and low / 100 * p > 1.0:
            add("hover", "Throttled down, near the ground", f"down to {low:g} % of full thrust", f"{low / 100 * p:.1f} times the weight", 1, ("", "Even at its lowest thrust it would rise again. It could not hover, and would have to switch its engine off in time.", ""), "the lowest thrust")
    out.extend(_parts(c, x, m, values, k))
    return out


def _way(c: Craft, m: Measure, g: dict[str, np.ndarray], k: int, exact: dict[str, Any] | None) -> Fact:
    grade = int(g[WAY][k])
    asked = float(sum(s[k] for _, s in m.way.legs))
    parts = " and ".join(f"{LEGS[do][0].lower()}{LEGS[do][1:]} {s[k]:,.0f}" for do, s in m.way.legs)
    short, spare = float(m.way.short[k]), float(m.ratio[k]) - 1
    open_ = [x for x in c.legs if x.get("maybe")]
    if exact and "spare_ms" in exact:
        short, left = float(exact.get("short_ms") or 0.0), float(exact["spare_ms"])
        done = f"{short:,.0f} m/s too few" if short > 0 else f"arrives with {left:,.0f} m/s to spare"
        grade = 2 if short > 0 else grade if grade != 2 or m.ratio[k] > 1 else 1
    else:
        done = f"{short:,.0f} m/s too few" if short > 0.5 else f"{spare * 100:.0f} % to spare"
    usual = {"moon": "Real craft on such ways have 10 to 43 % to spare.", "mars": "Real landers for Mars have a third to more than as much again to spare, because they also hover.", "station": "Real ships for stations have a sixth to twice as much to spare."}[world(c)]
    extra = f" Whether it or its rocket gives the push towards the Moon, or a part of it, is not published; {3142:,} m/s more would be the whole of it." if open_ else ""
    texts = (f"Asked for, in m/s: {parts}. {usual}{extra}",
             (f"It falls short by less than {LACKS * 100:.0f} %, about what this estimate can be wrong." if short > 0 else f"More to spare than real craft have. {usual}") + extra,
             (f"The propellant does not last. Asked for, in m/s: {parts}." if short > 0 else f"Far more propellant than the way needs. {usual} No maker would carry it.") + extra)
    return Fact("way", f"The way: from {START[c.way['start']]}, {'landing' if any(x['do'] in ('land', 'mars') for x in c.legs) else 'there and back'}" + (" and back" if any(x["do"] == "rise" for x in c.legs) else "") + ("" if exact else ", first estimate"),
                f"{asked:,.0f} m/s", done, STATES[grade], texts[grade], short="the way that it has to fly", label="Needed")


def _parts(c: Craft, x: Stack, m: Measure, values: dict[str, float], k: int) -> list[Fact]:
    """Each part by itself: is anything of the kind known?"""
    out = []
    for i, p in enumerate(c.parts):
        if p.passive:
            continue
        name = p.name[0].lower() + p.name[1:] if p.name.split()[0] in ("Descent", "Ascent", "Service") else p.name
        if f"{i}.dry_mass_kg" in values or f"{i}.propellant_kg" in values:
            a, b, text = shares(c, i)
            s = float(m.share[i][k])
            grade = 0 if a <= s <= b else 1 if a * 0.8 <= s <= 1 - (1 - b) * 0.6 else 2
            slot = f"{i}.dry_mass_kg" if f"{i}.dry_mass_kg" in values else f"{i}.propellant_kg"
            out.append(Fact(f"{i}.built", f"{p.name}: how it is built", f"{a * 100:.0f} to {b * 100:.0f} % structure is usual", f"{s * 100:.0f} %", STATES[grade],
                            text if grade == 0 else f"{'Lighter' if s < a else 'Heavier'} than any real one that is known. {text}", slot, f"the structure of {name}", "Usual"))
        if f"{i}.isp_s" in values:
            low, high = IMPULSE[propellants(c)]
            v = values[f"{i}.isp_s"]
            grade = 0 if low * 0.99 <= v <= high * 1.01 else 1 if low * 0.95 <= v <= high * 1.03 else 2
            out.append(Fact(f"{i}.impulse", f"{p.name}: engine", f"{low:.0f} to {high:.0f} s", f"{v:g} s", STATES[grade], IMPULSE_WHY[propellants(c)] if grade == 0 else "No engine with these propellants is known to reach that." if v > high else "Worse than any engine with these propellants that is known.",
                            f"{i}.isp_s", f"the specific impulse of {name}", "Usual"))
    return out
