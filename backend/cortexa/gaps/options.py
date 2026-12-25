"""What could be put into an open place: parts of real rockets, ways to build it, and what follows from published figures.

A recommendation is a starting point, not a finding. Each one says where its figure is from, and whether the published facts leave room for it.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any

from cortexa.gaps import facts as F
from cortexa.gaps import ranges as G
from cortexa.gaps import usual
from cortexa.gaps.quick import G0
from cortexa.gaps.stages import SPACE, Rocket, Slot, every, told
from cortexa.industry.register import register
from cortexa.rocketry.rockets import METALS

MOST = 12


@dataclass(slots=True)
class Option:
    id: str
    group: str  # calculated, built, material, engine, own
    name: str
    why: str
    values: dict[str, float] = field(default_factory=dict)
    text: str = ""
    fits: str = ""  # yes, no, unknown

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def offer(rocket: Rocket, slot: Slot, values: dict[str, float], lat: float, *, own: list[dict[str, Any]] | None = None, offset: float = 0.0, without: tuple[str, ...] = (), exact: bool = False) -> tuple[G.Range, list[Option]]:
    """The range that is left for this place with everything else as it is, and what could fill it."""
    others = {k: v for k, v in values.items() if k != slot.id}
    loose = tuple(s.id for s in rocket.open if s.id not in others and s.id != slot.id)
    answer = G.explore(rocket, others, lat, offset=offset, free=(slot.id, *loose), without=without, exact=exact)
    rng = next(r for r in answer.ranges if r.slot.id == slot.id)
    middle = {r.slot.id: r.middle for r in answer.ranges if r.middle}
    out: list[Option] = []
    if slot.stage < 0:
        out = _wide(rocket, slot)
    elif slot.key == "dry_mass_kg":
        out = _dry(rocket, slot, others, middle, lat)
    elif slot.key == "propellant_kg":
        out = _propellant(rocket, slot, others, middle, lat)
    else:
        out = _engine(rocket, slot, others, middle, own or [])
    if rng.middle:
        out.insert(0, Option("middle", "calculated", "The middle of what is left", f"Half of the {answer.left:,} variants that no published fact excludes lie below it, half above.", {slot.id: G.neat(rng.middle)}))
    for o in out:
        v = o.values.get(slot.id)
        o.text = told(v, slot.key) if v is not None else ""
        if rng.low is not None and rng.high is not None and v is not None:
            o.fits = "yes" if rng.low * 0.98 <= v <= rng.high * 1.02 else "no"
        else:
            o.fits = "unknown"
    return rng, out[:MOST]


def _wide(rocket: Rocket, slot: Slot) -> list[Option]:
    out = []
    if nose := rocket.whole("fairing_diameter_m"):
        out.append(Option("nose", "calculated", "As wide as its nose", "Many rockets carry a nose of their own width.", {slot.id: nose}))
    tall = rocket.whole("height_m")
    if tall:
        shapes = sorted((r.whole("height_m") or 0) / (r.whole("diameter_m") or 1) for r in every() if r.whole("height_m") and r.whole("diameter_m"))
        out.append(Option("shape", "calculated", "As slender as most", f"Half of all rockets of the register are more than {shapes[len(shapes) // 2]:.0f} times as tall as wide.", {slot.id: G.neat(tall / shapes[len(shapes) // 2])}))
    return out


def _dry(rocket: Rocket, slot: Slot, values: dict[str, float], middle: dict[str, float], lat: float) -> list[Option]:
    i, s = slot.stage, rocket.stages[slot.stage]
    p = values.get(f"{i}.propellant_kg") or s.value("propellant_kg") or middle.get(f"{i}.propellant_kg")
    if not p:
        return []
    given = {k: v for k, v in middle.items() if k != slot.id} | values | {f"{i}.propellant_kg": p}
    x = G.columns(rocket, given | {slot.id: 1.0}, {}, lat, 1)
    expected = F.expect(rocket, i, x)
    out = []
    near = sorted((b for b in usual.built() if b.stage.solid == s.solid and SPACE.get(b.stage.propellants) == SPACE.get(s.propellants)), key=lambda b: abs(math.log(b.propellant / p)) + (0.0 if b.stage.engine and b.stage.engine == s.engine else 0.35))
    for b in near[:4]:
        name = register().get(b.rocket)["name"]
        same = abs(b.propellant / p - 1) < 0.02
        kg = b.dry if same else expected * b.share
        out.append(Option(f"built:{b.rocket}:{b.name}", "built", f"Built like {_stage(b.name)} of {name}",
                          f"The same amount of propellant{', the same engines' if b.stage.engine and b.stage.engine == s.engine else ''}: it weighs {told(b.dry, 'dry_mass_kg')} empty." if same else
                          f"That one weighs {told(b.dry, 'dry_mass_kg')} empty for {told(b.propellant, 'dry_mass_kg')} of propellant, {_percent(b.share)} what is expected of it. The same share is taken here.", {slot.id: G.neat(kg)}))
    if not s.solid:
        engine, where = usual.motor(s)
        for id, m in METALS.items():
            out.append(Option(f"metal:{id}", "material", f"Tanks of {m['name'].lower()}", f"{'The mean of real stages' if id == 'aluminium' else f'The wall weighs {m['mass']:.2f} times that of aluminium for the same strength'}. Engines: {told(G.neat(engine), 'dry_mass_kg')} ({where}).",
                              {slot.id: G.neat((expected - engine) * m["mass"] + engine)}))
    else:
        out.append(Option("solid", "calculated", "As heavy as solid motors of this size are", f"A line through the {len(usual._solids()[2])} solid motors of the register.", {slot.id: G.neat(expected)}))
    return out


def _percent(share: float) -> str:
    return "just" if abs(share - 1) < 0.03 else f"{abs(share - 1) * 100:.0f} % {'more' if share > 1 else 'less'} than"


def _stage(name: str) -> str:
    return f"the {name[0].lower() + name[1:]}" if name.split()[0] in ("First", "Second", "Third", "Fourth", "Upper", "Lower", "Core", "Boosters", "Side", "Centre", "Solid", "Equipped", "Common", "Five-segment") else name


def _propellant(rocket: Rocket, slot: Slot, values: dict[str, float], middle: dict[str, float], lat: float) -> list[Option]:
    i, s = slot.stage, rocket.stages[slot.stage]
    out = []
    f, isp, burn = (values.get(f"{i}.{k}") or s.value(k) or middle.get(f"{i}.{k}") for k in ("thrust_vac_n", "isp_vac_s", "burn_s"))
    if s.value("burn_s") and f and isp and burn:
        out.append(Option("burn", "calculated", "What the engines burn in the published time", f"{told(f, 'thrust_vac_n')} for {burn:g} s at {isp:.0f} s of specific impulse. Engines that are throttled burn less.", {slot.id: G.neat(f * burn / (isp * G0))}))
    whole = rocket.whole("liftoff_mass_kg")
    open_ = [x for x in rocket.open if x.key == "propellant_kg" and x.id not in values and x.id != slot.id]
    if whole and not open_:
        x = G.columns(rocket, {k: v for k, v in middle.items() if k != slot.id} | values | {slot.id: 1.0}, {}, lat, 1)
        rest = whole - (rocket.whole("payload_leo_kg") or 0.0) - float(x.mass[0]) + s.count
        if rest > 0:
            out.append(Option("rest", "calculated", "What is left of the mass at lift-off", "The published mass less the other stages, the nose and the published payload." + (" Shared among the boosters." if s.count > 1 else ""), {slot.id: G.neat(rest / s.count)}))
    if room := F.volume(rocket, i):
        out.append(Option("room", "calculated", "What the published size holds", "Seven tenths of its length and width: engines, domes and skirts take the rest, as in most real stages.", {slot.id: G.neat(room * 0.7)}))
    like = []
    for r in every():
        w, p = r.whole("liftoff_mass_kg"), None
        same = [x for x in r.stages if x.role == s.role]
        if r.id == rocket.id or not w or [x.role for x in r.stages] != [x.role for x in rocket.stages] or not same:
            continue
        mine = [k for k, x in enumerate(rocket.stages) if x.role == s.role].index(i)
        if mine < len(same):
            p = same[mine].value("propellant_kg")
        if p and SPACE.get(same[mine].propellants) == SPACE.get(s.propellants):
            like.append((abs(math.log(w / (G._first(rocket) or w))), r, same[mine], p * same[mine].count / w))
    for _, r, x, share in sorted(like, key=lambda y: y[0])[:3]:
        out.append(Option(f"like:{r.id}", "built", f"The same share as in {r.entry['name']}", f"There {_stage(x.name)} {'hold' if x.count > 1 else 'holds'} {share * 100:.0f} % of the whole mass as propellant.", {slot.id: G.neat(share * float(G._first(rocket) or 0.0) / s.count)}))
    return out


def _engine(rocket: Rocket, slot: Slot, values: dict[str, float], middle: dict[str, float], own: list[dict[str, Any]]) -> list[Option]:
    """Real engines with these propellants, and the owner's. An engine brings its thrust and its impulse with it, where both are open."""
    i, s = slot.stage, rocket.stages[slot.stage]
    upper = s.role not in ("booster", "core")
    want = values.get(f"{i}.thrust_vac_n") or s.value("thrust_vac_n") or middle.get(f"{i}.thrust_vac_n")
    both = rocket.slot(f"{i}.thrust_vac_n") is not None and rocket.slot(f"{i}.isp_vac_s") is not None
    fuels = {st.engine for r in every() for st in r.stages if st.engine and SPACE.get(st.propellants) == SPACE.get(s.propellants) and (st.propellants == "solid") == s.solid}
    found: list[tuple[float, Option]] = []

    def add(id: str, group: str, name: str, thrust: float, isp: float, space: bool, why: str) -> None:
        if slot.key == "thrust_vac_n" or both:
            n = max(1, round((want or thrust) / thrust)) if not s.solid else 1
        else:
            n = s.engines
        out = {slot.id: isp if slot.key == "isp_vac_s" else thrust * n}
        if both:
            out = {f"{i}.thrust_vac_n": G.neat(thrust * n), f"{i}.isp_vac_s": G.neat(isp)}
        far = abs(math.log(thrust * n / want)) if want else 0.0
        if n > max(9, 2 * s.engines) or far > 1.2:
            return
        found.append((far + (0.0 if space == upper else 0.6), Option(id, group, f"{n} × {name}" if n > 1 else name, why, out)))

    for id in sorted(fuels):
        e = register().get(id)
        f = e["figures"]
        thrust, isp = ((f.get(k) or {}).get("value") for k in ("thrust_vac_n", "isp_vac_s"))
        if thrust and isp:
            space = "thrust_sl_n" not in f
            found_why = f"{told(float(thrust), 'thrust_vac_n')} and {isp:g} s in vacuum, made for {'space' if space else 'the ground'}."
            add(f"engine:{id}", "engine", e["name"], float(thrust), float(isp), space, found_why)
    for e in own:
        if not s.solid and e.get("fuel") == SPACE.get(s.propellants):
            add(f"own:{e.get('id')}", "own", str(e.get("name") or "Your engine"), float(e["thrust_vac_n"]), float(e["isp_vac_s"]), not e.get("works_at_sea"), "Yours, from the rocket works." if not e.get("ready") else "A ready-made example of the rocket works.")
    out = [o for _, o in sorted(found, key=lambda y: y[0])]
    if slot.key == "isp_vac_s":
        low, high = usual.impulse(s.propellants, upper)
        out.insert(0, Option("usual", "calculated", "The mean of real engines", f"With these propellants the engines of the register {'made for space' if upper else 'lit on the ground'} reach {low:.0f} to {high:.0f} s.", {slot.id: G.neat((low + high) / 2)}))
    elif rocket.whole("liftoff_thrust_n") and not upper and not s.value("thrust_sl_n"):
        n = sum(rocket.stages[k].count for k in rocket.first)
        out.insert(0, Option("push", "calculated", "From the published thrust at lift-off", "A tenth more than at sea level, as engines gain in vacuum.", {slot.id: G.neat(float(rocket.whole("liftoff_thrust_n") or 0.0) / n * 1.1)}))
    return out
