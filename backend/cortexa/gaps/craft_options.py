"""What could be put into an open place of a lander or a ship (D-93). A recommendation is a starting point, not a finding."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from cortexa.flight.vehicle import G0
from cortexa.gaps import craft_ranges as R
from cortexa.gaps.crafts import Craft, Part, every, stack
from cortexa.gaps.options import MOST, Option
from cortexa.gaps.ranges import Range, neat
from cortexa.gaps.stages import Slot, told
from cortexa.gaps.usual import GOOD
from cortexa.gaps.way import GRAVITY, Stack
from cortexa.industry.register import register

SPARE = 0.10  # of the speed asked for: what the ascent stage of Apollo's lunar module had left
FUEL = {"nto/mmh": "storable", "nto/udmh": "storable", "lox/ch4": "methane", "lox/lh2": "hydrogen"}  # how the rocket works call them


def offer(c: Craft, slot: Slot, values: dict[str, float], *, own: list[dict[str, Any]] | None = None, without: tuple[str, ...] = ()) -> tuple[Range, list[Option]]:
    """The range that is left for this place with everything else as it is, and what could fill it."""
    others = {k: v for k, v in values.items() if k != slot.id}
    loose = tuple(s.id for s in c.open if s.id not in others and s.id != slot.id)
    a = R.explore(c, others, free=(slot.id, *loose), without=without)
    rng = next(r for r in a.ranges if r.slot.id == slot.id)
    middle = {r.slot.id: float(r.middle) for r in a.ranges if r.middle}
    given = {k: v for k, v in middle.items() if k != slot.id} | others
    out: list[Option] = []
    if rng.middle:
        out.append(Option("middle", "calculated", "The middle of what is left", f"Half of the {a.left:,} variants that no published fact excludes lie below it, half above.", {slot.id: neat(rng.middle)}))
    if slot.key in ("dry_mass_kg", "propellant_kg"):
        out += _mass(c, slot, given, others)
    elif slot.key in ("thrust_n", "isp_s"):
        out += _engine(c, slot, given, float(rng.middle or 0.0), own or [])
    elif c.whole("diameter_m"):
        out.append(Option("whole", "calculated", "As wide as the whole craft", "The published width.", {slot.id: float(c.whole("diameter_m") or 0)}))
    for o in out:
        v = o.values.get(slot.id)
        o.text = told(v, slot.key) if v is not None else ""
        o.fits = "unknown" if rng.low is None or rng.high is None or v is None else "yes" if rng.low * 0.98 <= v <= rng.high * 1.02 else "no"
    return rng, out[:MOST]


def _real(c: Craft, i: int) -> list[tuple[Craft, int, Part]]:
    """Parts of other craft of the same kind whose figures are known, those with the same propellants first."""
    mine, liquids = R.family(c, i), R.propellants(c)
    rows = [(o, k, p) for o in every() if o.id != c.id for k, p in enumerate(o.parts) if not p.passive and R.family(o, k) == mine]
    return sorted(rows, key=lambda r: R.propellants(r[0]) != liquids)


def _mass(c: Craft, slot: Slot, given: dict[str, float], others: dict[str, float]) -> list[Option]:
    i, p = slot.stage, c.parts[slot.stage]
    out: list[Option] = []
    pair = f"{i}.{'propellant_kg' if slot.key == 'dry_mass_kg' else 'dry_mass_kg'}"
    fixed = {**{f"{k}.{key}": q.value(key) for k, q in enumerate(c.parts) for key in ("dry_mass_kg", "propellant_kg") if q.value(key) is not None}, **others}
    masses = [f"{k}.{key}" for k in c.counted for key in ("dry_mass_kg", "propellant_kg") if not (c.parts[k].passive and key == "propellant_kg")]
    if c.mass and all(m in fixed for m in masses if m != slot.id):
        rest = c.mass - c.load - sum(float(fixed[m] or 0) for m in masses if m != slot.id)
        if rest > 0:
            out.append(Option("rest", "calculated", "What is left of the published mass", f"{told(c.mass, 'dry_mass_kg')} less everything else" + (f" and the load of {told(c.load, 'dry_mass_kg')}" if c.load else "") + ".", {slot.id: neat(rest)}))
    if c.legs and not p.passive:
        v = _flies(c, slot, given, pair, pair in fixed)
        if v:
            out.append(Option("way", "calculated", "What the way asks for, with a tenth to spare", "Worked out leg by leg. A tenth of the speed is what Apollo's ascent stage had left; most real craft have more.", v))
    other = given.get(pair) or p.value(pair.split(".")[1])
    # where only the two masses of this part are open, their sum follows from the published mass
    room = c.mass - c.load - sum(float(fixed[m] or 0) for m in masses if m not in (slot.id, pair)) if c.mass and pair not in fixed and all(m in fixed for m in masses if m not in (slot.id, pair)) else 0.0
    for o, _, q in _real(c, i):
        fuel, dry = q.value("propellant_kg"), q.value("dry_mass_kg")
        if not fuel or not dry or not other or q.basis("propellant_kg") not in GOOD and q.basis("dry_mass_kg") not in GOOD:
            continue
        share = dry / (dry + fuel)
        if room > 0:
            got = {f"{i}.dry_mass_kg": neat(share * room), f"{i}.propellant_kg": neat((1 - share) * room)}
        else:
            got = {slot.id: neat(other * share / (1 - share) if slot.key == "dry_mass_kg" else other * (1 - share) / share)}
        name = o.entry["name"] if len(o.parts) == 1 else f"{o.entry['name']}: {q.name[0].lower() + q.name[1:] if q.name.split()[0] in ('Descent', 'Ascent', 'Service') else q.name}"
        out.append(Option(f"like:{o.id}:{q.name}", "built", f"Built like {name}", f"There {told(dry, 'dry_mass_kg')} of structure hold {told(fuel, 'dry_mass_kg')} of propellant: {share * 100:.0f} % of the mass is structure. The same share is taken here.", got))
        if len(out) >= 9:
            break
    return out


def _flies(c: Craft, slot: Slot, given: dict[str, float], pair: str, fast: bool) -> dict[str, float] | None:
    """The mass with which the way is flown with a tenth of the speed to spare. Where the other mass of the part is open too, and the whole is
    published, the two together keep their sum."""
    i, n = slot.stage, 400
    base = stack(c, given | {slot.id: 1.0})
    if base is None:
        return None
    x = Stack(*(np.repeat(a, n, 1) for a in (base.dry, base.propellant, base.thrust, base.isp)), base.load)
    mine, other = (x.dry, x.propellant) if slot.key == "dry_mass_kg" else (x.propellant, x.dry)
    whole = float(c.mass or 0.0)
    if c.mass and not fast:
        room = whole - c.load - sum(float(base.dry[k, 0] + base.propellant[k, 0]) for k in c.counted if k != i)
        if room <= 0:
            return None
        tried = np.linspace(0.02, 0.98, n) * room
        mine[i], other[i] = tried, room - tried
    else:
        tried = np.geomspace(0.01, 30.0, n) * max(float(other[i, 0]), 1.0)
        mine[i] = tried
    with np.errstate(all="ignore"):
        m = R.measure(c, x)
    good = np.where((m.ratio >= 1 + SPARE) & (m.way.short < 0.5))[0]
    if not len(good):
        return None
    k = int(good[-1] if slot.key == "dry_mass_kg" else good[0])
    if k in (0, n - 1):
        return None
    out = {slot.id: neat(float(tried[k]))}
    return out | ({pair: neat(float(other[i, k]))} if c.mass and not fast else {})


def _engine(c: Craft, slot: Slot, given: dict[str, float], middle: float, own: list[dict[str, Any]]) -> list[Option]:
    """Engines of real craft and of the register, and the owner's. An engine brings its thrust and its impulse with it, where both are open."""
    i, p, liquids = slot.stage, c.parts[slot.stage], R.propellants(c)
    both = all((s := c.slot(f"{i}.{k}")) is not None and s.state == "open" for k in ("thrust_n", "isp_s"))
    x = stack(c, given | {slot.id: 1.0})
    heavy = float(sum(x.dry[k, 0] + x.propellant[k, 0] for k in c.counted if k >= i)) + c.load if x is not None else c.mass or 0.0
    out: list[Option] = []
    if slot.key == "isp_s":
        low, high = R.IMPULSE[liquids]
        out.append(Option("usual", "calculated", "The mean of real engines", f"{R.IMPULSE_WHY[liquids]} They reach {low:.0f} to {high:.0f} s.", {slot.id: neat((low + high) / 2)}))
    elif heavy:
        ends = max(heavy * (0.5 if c.way["start"] in ("moon", "moon-way", "earth") else 0.672 if c.way["start"] == "mars" else 1.0), 1.0)
        if c.way["start"] in ("moon", "moon-way", "earth", "mars") and any(leg["do"] in ("land", "mars") for leg in c.legs):
            world, times = ("mars", 2.4) if c.way["start"] == "mars" else ("moon", 3.0)
            out.append(Option("push", "calculated", f"Strong enough to land as real ones do: {times:g} times the weight there", "Measured in Blue Ghost and Apollo's lunar module, 3.0 and 3.6 times the weight at touchdown." if world == "moon" else "Between Tianwen-1 and Perseverance, 2.3 and 3.1 times the weight when the parachute is gone.",
                              {slot.id: neat(ends * GRAVITY[world] * times)}))
    want = middle if slot.key == "thrust_n" else given.get(f"{i}.thrust_n") or p.value("thrust_n")
    seen: list[tuple[float, Option]] = []

    def add(id: str, group: str, name: str, thrust: float, isp: float, why: str, far: float = 0.0) -> None:
        n = max(1, round(want / thrust)) if want and (slot.key == "thrust_n" or both) else 1
        if n > 12:
            return
        away = far + (abs(math.log(thrust * n / want)) if want else 0.0)
        got = {f"{i}.thrust_n": neat(thrust * n), f"{i}.isp_s": neat(isp)} if both else {slot.id: neat(isp) if slot.key == "isp_s" else neat(thrust * n)}
        seen.append((away, Option(id, group, f"{n} × {name}" if n > 1 else name, why, got)))
    for o in every():
        for q in o.parts:
            thrust, isp = q.value("thrust_n"), q.value("isp_s")
            if o.id == c.id or q.passive or not thrust or not isp or FUEL.get(R.propellants(o), R.propellants(o)) != FUEL.get(liquids, liquids):
                continue
            add(f"craft:{o.id}:{q.name}", "engine", f"Engines of {o.entry['name']}" + (f", {q.name[0].lower() + q.name[1:]}" if len([y for y in o.parts if not y.passive]) > 1 else ""), thrust, isp, f"{told(thrust, 'thrust_n')} and {isp:g} s, all its engines together.")
    for id, e in register().entries.items():
        f = e.get("figures", {})
        if e["kind"] != "engine" or "thrust_sl_n" in f:
            continue
        thrust, isp = ((f.get(k) or {}).get("value") for k in ("thrust_vac_n", "isp_vac_s"))
        text = str((e.get("facts") or {}).get("propellants", "")).lower()
        burns = "lox/lh2" if "hydrogen" in text and "oxygen" in text else "lox/ch4" if "methane" in text else "nto/mmh" if "tetroxide" in text else ""
        if thrust and isp and burns and FUEL.get(burns) == FUEL.get(liquids):
            add(f"engine:{id}", "engine", e["name"], float(thrust), float(isp), f"{told(float(thrust), 'thrust_n')} and {isp:g} s in vacuum, made for space.")
    for e in own:
        if e.get("fuel") == FUEL.get(liquids):
            add(f"own:{e.get('id')}", "own", str(e.get("name") or "Your engine"), float(e["thrust_vac_n"]), float(e["isp_vac_s"]), "Yours, from the rocket works." if not e.get("ready") else "A ready-made example of the rocket works.", 0.3)
    return out + [o for a, o in sorted(seen, key=lambda y: y[0]) if a < 1.2 or slot.key == "isp_s"][:9]


def spare_load(c: Craft, values: dict[str, float]) -> float | None:
    """The greatest load with which the way is still flown, with nothing to spare; by the quick estimate."""
    x = stack(c, values)
    if x is None or not c.legs:
        return None
    n = 400
    loads = np.linspace(0.0, 4.0 * float(x.mass[0]), n)
    lo = None
    for _ in range(3):
        y = Stack(*(np.repeat(a, n, 1) for a in (x.dry, x.propellant, x.thrust, x.isp)), 0.0)
        y.load = loads  # type: ignore[assignment]
        with np.errstate(all="ignore"):
            short = R.march(y, c.legs).short
        good = np.where(short < 0.5)[0]
        if not len(good):
            return None if lo is None else lo
        k = int(good[-1])
        lo = float(loads[k])
        if k == n - 1:
            return lo
        loads = np.linspace(loads[k], loads[k + 1], n)
    return lo


__all__ = ["G0", "offer", "spare_load"]
