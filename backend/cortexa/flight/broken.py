"""What a fault of the craft itself does after the climb: in a burn, beside a station, in the air, on the last kilometres (D-118).

The plan tells in which step something is wrong. Everything that follows is calculated: how long an engine still burnt, in which orbit the
craft is left, how long it falls and how fast it strikes. A flight ends where its plan can no longer be followed.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.flight import coast, space
from cortexa.flight.ascent import SHAPE, SPIN, Pad
from cortexa.flight.landing import Fall, Layers, Shell, look, spot, zero
from cortexa.flight.sky import gm
from cortexa.flight.vehicle import G0

if TYPE_CHECKING:
    from cortexa.flight.craft import Part
    from cortexa.flight.voyage import Pilot

NAMES = {"earth": "the Earth", "moon": "the Moon", "mars": "Mars"}
GONE = ("dead", "crashed", "torn")  # nothing of the craft works any more
SOFT = 3.5  # m/s: what legs still bear
TERRAIN = 5000.0  # metres above the ground at which Hakuto-R 1 believed that it had arrived
BLIND = 250.0  # metres by which a lander without its range finder is wrong; an assumption
TOO_LONG = 127 / 84 - 1  # Luna 25: 127 seconds instead of 84
FALSE_TOUCH = 40.0  # metres: Mars Polar Lander
EARLY = 3700.0  # metres: Schiaparelli
HOURS = 7.0  # until a battery without solar cells is empty; an assumption


class Broke(Exception):
    """The plan can no longer be followed. `how`: fault (the craft still answers), dead, crashed, torn. Not one of the errors that a search for a cheaper way
    may pass over: once something has broken, the flight is over."""

    def __init__(self, how: str, message: str) -> None:
        super().__init__(message)
        self.message, self.how = message, how


# -- falling ---------------------------------------------------------------------------------------------------------------------------
def fall(world: str, r: np.ndarray, v: np.ndarray, mass: float, floor: float, *, drag: Callable[[float], float] | None = None, air: Layers | None = None, longest: float = 20000.0) -> dict[str, np.ndarray]:
    """Down to the ground without an engine, in the frame that turns with the world. `floor`: the ground, metres from the centre. `drag`: area times coefficient by Mach number."""
    g, spin = gm(world), np.array([0.0, 0.0, SPIN[world]])
    y = np.concatenate([r, v]).astype(float)
    t = 0.0
    rows = [(0.0, *y)]

    def rate(y: np.ndarray) -> np.ndarray:
        d = math.sqrt(float(y[:3] @ y[:3]))
        a = -g / d**3 * y[:3] - 2 * np.cross(spin, y[3:]) - np.cross(spin, np.cross(spin, y[:3]))
        if air is not None and drag is not None:
            rho, sound, *_ = air.at(d - zero(world, y[:3]))
            s = math.sqrt(float(y[3:] @ y[3:]))
            a = a - 0.5 * rho * drag(s / sound) / mass * s * y[3:]
        return np.concatenate([y[3:], a])

    while t < longest:
        d = math.sqrt(float(y[:3] @ y[:3]))
        down = -float(y[3:] @ y[:3]) / d
        dt = 0.05 if d - floor < 300 else 0.25 if air is not None else min(2.0, max(0.05, (d - floor) / max(20 * abs(down), 200.0)))
        k1 = rate(y)
        k2 = rate(y + dt / 2 * k1)
        k3 = rate(y + dt / 2 * k2)
        k4 = rate(y + dt * k3)
        new = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        e = math.sqrt(float(new[:3] @ new[:3]))
        if e <= floor:
            f = (d - floor) / max(d - e, 1e-9)
            y, t = y + f * (new - y), t + f * dt
            rows.append((t, *y))
            break
        y, t = new, t + dt
        rows.append((t, *y))
    a = np.array(rows)
    return {"t": a[:, 0], "r": a[:, 1:4], "v": a[:, 4:7]}


def hover(mass: float, dry: float, isp: float, gravity: float) -> float:
    """Seconds that a craft can hang on its engine until its tanks are empty."""
    return isp * G0 / gravity * math.log(mass / max(dry, 1e-6))


def overrun(world: str, far: float, low: float, more: float) -> tuple[float, float]:
    """A round orbit `far` above the ground, a burn that should bring the other side down to `low` and lasts `more` times too long:
    the lowest point of the new orbit above the ground, and the seconds until it meets the ground (inf: never)."""
    g, base = gm(world), SHAPE[world][0]
    r1, r2 = base + far, base + low
    v = math.sqrt(g / r1)
    dv = v - math.sqrt(2 * g * (1 / r1 - 1 / (r1 + r2)))
    slow = v - dv * (1 + more)
    a = 1 / (2 / r1 - slow * slow / g)
    lowest = 2 * a - r1
    if lowest >= base:
        return lowest - base, math.inf
    e = 1 - lowest / a
    E = math.acos((1 - base / a) / e)  # from the lowest point; the burn stands at the highest
    return lowest - base, math.sqrt(a**3 / g) * (math.pi - (E - e * math.sin(E)))


# -- where it acts ----------------------------------------------------------------------------------------------------------------------
def _mark(p: Pilot, a: float, b: float, at: float, end: float) -> None:
    """For the instruments: when the phase was to begin and to end, when the fault acted, when the record ends. Seconds after lift-off."""
    o = p.out.lift_off
    p.out.marks["afar"] = {"a": round(float(a - o), 2), "b": round(float(max(b, a + 1.0) - o), 2), "at": round(float(at - o), 2), "end": round(float(max(end, at + 1.0) - o), 2)}


def _main(p: Pilot) -> Part | None:
    return max((q for q in p.stack if q.works and not q.from_rocket), key=lambda q: q.left, default=None)


def before(p: Pilot, s: dict[str, Any], ill: dict[str, Any]) -> None:
    """At the beginning of the step in which something is wrong."""
    cause, size, t = ill["cause"], float(ill.get("size", 1.0)), p.t
    if cause in ("rupture", "clock"):
        part = _main(p)
        if part is None:
            return
        gone = part.left * (min(0.97, 0.95 * size) if cause == "rupture" else min(0.9, 0.7 * size))
        part.used += gone
        p.note("fault", f"{part.name} loses {gone:,.0f} kg of propellant." if cause == "rupture" else f"The small thrusters fire far more often than planned and use {gone:,.0f} kg of propellant.", t)
        _mark(p, t - 900, t + 900, t, t + 900)
        return
    if cause == "wings":
        if p.ground is None and p.way is None:
            p.rest(HOURS * 3600 * size)
        _mark(p, t, t + HOURS * 3600 * size, t, p.t if p.t > t else t + HOURS * 3600 * size)
        for q in p.stack:
            q.dead = True
        raise Broke("dead", f"All signals end {(p.t - p.out.lift_off) / 3600:,.1f} hours after lift-off. The craft flies on and does not answer any more.")
    if cause == "spark" and s.get("do") == "up":
        _mark(p, t, t + 120, t, t + 120)
        for q in p.stack:
            q.dead = True
        raise Broke("fault", f"The engine does not light. The craft stands on {NAMES[p.world]} and cannot leave.")


def burn(p: Pilot, part: Part, what: str, b: space.Burn, ill: dict[str, Any]) -> None:
    """In the middle of a burn. Returns only if this fault has nothing to do with it."""
    cause, size = ill["cause"], float(ill.get("size", 1.0))
    if cause not in ("spark", "blocked", "restart", "overrun"):
        return
    if what == "Lowering the orbit" and cause in ("blocked", "restart"):  # these two act in the landing that follows
        return
    leg = b.leg
    assert leg.solution
    t0, whole = float(leg.times[0]), float(b.seconds)
    p.helpers, p.way, p.fresh, p.world = [], None, None, leg.middle
    share = 0.0 if cause == "spark" else 1.0 if cause == "overrun" else float(np.clip(ill.get("at", 0.5), 0.05, 0.95))
    lasted = share * whole
    p.t, p.state = t0, np.asarray(leg.states[0])[:6].copy()
    if lasted > 0:
        end = t0 + lasted
        burnt = min(part.engine.flow * lasted, part.left)
        speed = part.isp * G0 * math.log(p.mass / (p.mass - burnt))
        p.pay(part, what, speed, burnt, lasted, t0)
        cut = leg.times < end - 1e-6
        short = coast.Leg(leg.middle, np.append(leg.times[cut], end), np.vstack([leg.states[cut], leg.solution(end)]), leg.solution, leg.end, leg.marks)
        p.draw(short, "burn", what, felt=b.felt)
        p.t, p.state = end, np.asarray(leg.solution(end))[:6].copy()
    if cause == "spark":
        p.note("fault", f"{what}: the engine gives no thrust.", t0)
    elif cause == "overrun":
        extra = min(whole * TOO_LONG * size, 0.98 * part.left / part.engine.flow)
        h = min(1.0, whole / 50)
        a = (np.asarray(leg.solution(t0 + whole))[3:6] - np.asarray(leg.solution(t0 + whole - h))[3:6]) / h
        a = a + gm(p.world) * p.state[:3] / float(np.linalg.norm(p.state[:3])) ** 3
        way = a / max(float(np.linalg.norm(a)), 1e-9)
        rows, t, y, m = [], 0.0, p.state.copy(), p.mass
        n = max(4, int(extra))
        for _ in range(n + 1):
            rows.append((p.t + t, *y))
            dt = extra / n
            g = -gm(p.world) * y[:3] / float(np.linalg.norm(y[:3])) ** 3
            push = part.thrust / (m - part.engine.flow * (t + dt / 2)) * way
            y = np.concatenate([y[:3] + y[3:] * dt + 0.5 * (g + push) * dt * dt, y[3:] + (g + push) * dt])
            t += dt
        z = np.array(rows)
        burnt = part.engine.flow * extra
        p.pay(part, what, part.isp * G0 * math.log(p.mass / (p.mass - burnt)), burnt, extra, p.t)
        p.draw(coast.Leg(p.world, z[:, 0], z[:, 1:], lambda u: np.array([np.interp(u, z[:, 0], z[:, i]) for i in range(1, 7)]), "time", {}), "burn", what)
        p.t, p.state = float(z[-1, 0]), z[-1, 1:].copy()
        p.note("fault", f"{what}: the engine burns {whole + extra:,.0f} s instead of {whole:,.0f}.", p.t)
    else:
        p.note("fault", f"{what}: the engine stops after {lasted:,.0f} of {whole:,.0f} s.", p.t)
    if cause != "spark":
        p.inside = False  # what still burnt has carried it out of the halo orbit
    at = p.t if cause != "spark" else t0
    _mark(p, t0, t0 + whole, at if cause != "overrun" else t0 + whole, max(p.t, t0 + whole) + 60)
    for q in p.stack:
        q.dead = q.dead or q is part and cause in ("spark", "blocked")
    _drift(p, what)


def _drift(p: Pilot, what: str) -> None:
    """What becomes of the craft on the path it has now."""
    q = space.path(gm(p.world), p.state[:3], p.state[3:], np.array([0, 0, 1.0]))
    seconds = 1.05 * q["period"] if math.isfinite(q["period"]) and q["period"] < 3 * 86400 else 2 * 86400.0
    leg = coast.fly(p.sky, p.world, p.state, p.t, p.t + seconds, change=False, fine=1e-9, detail=8)[-1]
    p.draw(leg, "coast", "After the failure")
    p.t, p.state = float(leg.times[-1]), np.asarray(leg.states[-1])[:6]
    now = p.orbit()
    if leg.end != "ground" and p.world != "earth" and (now["low_m"] < 0 or now["high_m"] > 8e6):  # so far out the Earth and the Sun pull at it: it may still come down
        on = coast.fly(p.sky, p.world, p.state, p.t, p.t + 10 * 86400.0, change=False, fine=1e-9, detail=8)[-1]
        if on.end == "ground":
            leg = on
            p.draw(leg, "coast", "After the failure")
            p.t, p.state = float(leg.times[-1]), np.asarray(leg.states[-1])[:6]
    if leg.end == "ground":
        v = float(np.linalg.norm(p.fixed(p.state, p.t, p.world)[3:]))
        p.note("crashed", f"It strikes {NAMES[p.world]} at {v:,.0f} m/s.", p.t, speed=round(v, 1))
        p.out.marks["crash"] = {"speed_ms": round(v, 1), "world": p.world}
        p.stack = []
        raise Broke("crashed", f"{what} did not go as planned. {(p.t - p.out.lift_off) / 3600:,.1f} hours after lift-off the craft strikes {NAMES[p.world]} at {v:,.0f} m/s.")
    o = p.orbit()
    if not math.isfinite(q["period"]) or o["high_m"] < 0:
        around = "the Sun"
        if p.world == "moon":
            v = p.state[:6] + p.sky.state("moon", "earth", p.t)[:6]
            if float(v[3:] @ v[3:]) / 2 < gm("earth") / float(np.linalg.norm(v[:3])):
                around = "the Earth, in a wide orbit"
        raise Broke("fault", f"{what} did not go as planned. The craft is not caught by {NAMES[p.world]} and flies on around {around}.")
    raise Broke("fault", f"{what} did not go as planned. The craft is left {o['low_m'] / 1000:,.0f} × {o['high_m'] / 1000:,.0f} km above {NAMES[p.world]}, and the plan cannot be followed any further.")


def dock(p: Pilot, name: str, ill: dict[str, Any]) -> None:
    """Beside the port."""
    if ill["cause"] != "latch":
        return
    _mark(p, p.t - 900, p.t + 300, p.t, p.t + 300)
    p.note("fault", f"The first latches catch, the others do not close. The craft lets go of {name} and moves away.", p.t)
    raise Broke("fault", f"The docking with {name} fails: the latches do not close. The craft moves away and is left in the orbit of {name}.")


def _strike(p: Pilot, name: str, times: np.ndarray, r: np.ndarray, v: np.ndarray, push: np.ndarray, said: str) -> None:
    """Files the way down to the ground, and ends the flight."""
    radius = float(np.linalg.norm(r[-1]))
    speed = float(np.linalg.norm(v[-1]))
    keep = np.unique(np.append(np.arange(0, len(times), max(1, len(times) // 900)), len(times) - 1))
    times, r, v, push = times[keep], r[keep], v[keep], push[keep]
    up = r / np.linalg.norm(r, axis=1)[:, None]
    p.out.stretches.append({
        "world": p.world, "frame": "fixed", "kind": "descent", "name": name, "t": np.round(times - p.out.lift_off, 4).tolist(), "path": np.round(r, 1).tolist(), "v": np.round(v, 3).tolist(),
        "speed": np.round(np.linalg.norm(v, axis=1), 2).tolist(), "height": np.round(np.linalg.norm(r, axis=1) - radius, 1).tolist(), "push": np.round(push, 3).tolist(), "pitch": [0.0] * len(times),
        "g": np.round(push * 0.0, 3).tolist(), "nose": np.round(up, 4).tolist(), "mass": round(p.mass, 1)})
    lat, lon = spot(p.world, r[-1])
    p.t = float(times[-1])
    p.note("crashed", f"It strikes the ground at {speed:,.0f} m/s.", p.t, speed=round(speed, 1), at=[round(lat, 4), round(lon, 4)])
    p.out.marks["crash"] = {"speed_ms": round(speed, 1), "world": p.world, "at": [round(lat, 4), round(lon, 4)]}
    p.stack = []
    p.ground, p.way = None, None
    raise Broke("crashed", f"{said} It strikes {NAMES[p.world]} at {speed:,.0f} m/s ({speed * 3.6:,.0f} km/h).")


def touch(p: Pilot, o: dict[str, Any], part: Part, site: Pad, what: str, ill: dict[str, Any]) -> None:
    """On a landing with an engine. `o`: the landing as it was planned."""
    cause, size = ill["cause"], float(ill.get("size", 1.0))
    if cause not in ("spark", "blocked", "restart", "terrain", "laser", "touch"):
        return
    rows = o["rows"]
    t = np.array([x[0] for x in rows])
    r = np.array([x[1] for x in rows])
    v = np.array([x[2] for x in rows])
    push = np.array([x[4] for x in rows])
    base = float(np.linalg.norm(site.place))
    up = r / np.linalg.norm(r, axis=1)[:, None]
    height = np.linalg.norm(r, axis=1) - base
    start, seconds = p.t, float(o["seconds"][0])
    g = gm(p.world) / base**2
    air = drag = None
    if p.world != "moon":
        air, _ = p._air(site)
        wide = 0.6 * math.pi * max((q.diameter for q in p.stack), default=2.0) ** 2 / 4
        drag = lambda _m: 1.0 * wide  # noqa: E731

    def grows(u: np.ndarray) -> np.ndarray:
        """The error of the height comes little by little, so that the way that is drawn does not jump."""
        x = np.clip((u - u[0]) / max(0.6 * (u[-1] - u[0]), 1.0), 0, 1)
        return x * x * (3 - 2 * x)

    def drop(k: int, moment: float, said: str, end: float | None = None) -> None:
        mass = float(rows[k][3])
        f = fall(p.world, r[k], v[k], mass, base, drag=drag, air=air)
        part.used += min(max(p.mass - mass, 0.0), part.left)
        _mark(p, start, start + seconds, start + moment, end if end is not None else start + float(t[k] + f["t"][-1]))
        p.note("fault", "The engine stops.", start + float(t[k]))
        _strike(p, what, np.concatenate([start + t[:k], start + t[k] + f["t"]]), np.vstack([r[:k], f["r"]]), np.vstack([v[:k], f["v"]]), np.concatenate([push[:k], 0 * f["t"]]),
                f"{said} {f['t'][-1]:,.0f} s of falling follow, from {height[k] / 1000:,.1f} km.")

    if cause == "spark" and p.world == "moon":
        _mark(p, start, start + seconds, start, start + 120)
        part.dead = True
        p.note("fault", f"{what}: the engine gives no thrust.", start)
        raise Broke("fault", f"The engine for the landing does not light. The craft flies past the landing place, {height[0] / 1000:,.0f} km above it, and is left in its orbit.")
    if cause == "spark":
        drop(0, 0.0, "The engine for the landing does not light.")
    if cause in ("blocked", "restart"):
        k = int(np.searchsorted(t, float(np.clip(ill.get("at", 0.5), 0.05, 0.95)) * seconds))
        drop(min(k, len(t) - 2), float(t[min(k, len(t) - 2)]), "The engine stops during the landing.")
    if cause == "touch":
        k = min(int(np.argmax(height <= FALSE_TOUCH * size)), len(t) - 2)
        drop(k, float(t[k]), f"The engine is shut down {height[k]:,.0f} m above the ground.")
    if cause == "laser":
        off = BLIND * size
        k = int(np.argmax(height <= off))
        speed = float(np.linalg.norm(v[k]))
        if speed <= SOFT:
            return
        _mark(p, start, start + seconds, start, start + float(t[k]))
        part.used += min(p.mass - float(rows[k][3]), part.left)
        _strike(p, what, start + t[: k + 1], r[: k + 1] - off * grows(t[: k + 1])[:, None] * up[: k + 1], v[: k + 1], push[: k + 1], f"The craft comes to the ground {seconds - t[k]:,.0f} s too early, while it is still braking.")
    if cause == "terrain":
        high = TERRAIN * size
        above = r + high * grows(t)[:, None] * up
        after = float(o["mass"][0])
        dry = after - max(part.left - (p.mass - after), 0.0)
        left = hover(after, dry, part.isp, g)
        sink = min(1.0, 0.5 * high / max(left, 1.0))
        n = max(2, int(left / 2))
        tt = np.linspace(0, left, n)
        d = site.place / base
        hang = site.place[None, :] + (high - sink * tt)[:, None] * d
        f = fall(p.world, hang[-1], -sink * d, dry, base, drag=drag, air=air)
        _mark(p, start, start + seconds, start + seconds, start + seconds + min(left, 900.0))
        p.note("fault", f"The craft hangs {high / 1000:,.1f} km above the ground.", start + seconds)
        part.used += min(p.mass - dry, part.left)
        still = np.full(n, after * g / part.thrust)
        _strike(p, what, np.concatenate([start + t, start + seconds + tt, start + seconds + left + f["t"][1:]]), np.vstack([above, hang, f["r"][1:]]), np.vstack([v, np.repeat(-sink * d[None, :], n, 0), f["v"][1:]]),
                np.concatenate([push, still, 0 * f["t"][1:]]), f"The craft hangs {high / 1000:,.1f} km above the ground for {left:,.0f} s, until its tanks are empty, and falls.")


ROLLS, ROUND = 0.9, 0.63  # Mach number below which a blunt body without a parachute begins to roll over, and its drag from then on, of the area of its front: Genesis, by radar and infrared film (Desai and others, NASA, 2008)


def rolling(shell: Shell) -> Callable[[float], float]:
    """Area times drag of a capsule whose parachute stays shut: its blunt front ahead while it is fast, then over and over."""
    return lambda m: shell.area * (ROUND if m < ROLLS else look(shell.drag, m))


def air(p: Pilot, way: Fall, shell: Any, wide: float, layers: Layers, site: Pad, t1: float, ill: dict[str, Any]) -> None:
    """In the air: heat shield, parachute, or a wrong sum of the height."""
    cause, size = ill["cause"], float(ill.get("size", 1.0))
    if cause not in ("shield", "chute", "spin"):
        return
    rows, path = np.array(way.rows), np.array(way.path)
    base = float(np.linalg.norm(site.place))

    def cut(k: int) -> None:
        for e in way.events:
            if e["at"] <= rows[k, 0]:
                p.note(e["kind"], e["what"], t1 + e["at"])
        way.rows, way.path = way.rows[: k + 1], way.path[: k + 1]
        p._draw_fall(way, t1, "Through the air")

    if cause == "shield":
        k = max(int(rows[:, 7].argmax()), 2)
        _mark(p, t1, t1 + float(rows[-1, 0]), t1 + float(rows[k, 0]), t1 + float(rows[k, 0]))
        cut(k)
        p.t = t1 + float(rows[k, 0])
        p.stack = []
        raise Broke("torn", f"All signals end {rows[k, 1] / 1000:,.0f} km high, at {rows[k, 2]:,.0f} m/s: the craft breaks up in the air.")
    chute = next((e for e in way.events if e["kind"] == "chute"), None)
    if chute is None:
        return
    k = int(np.argmax(rows[:, 0] >= chute["at"]))
    if cause == "spin":
        low = np.flatnonzero((np.arange(len(rows)) > k) & (rows[:, 1] - site.height <= EARLY * size))
        k = int(low[0]) if len(low) else len(rows) - 2
    v = (path[k + 1] - path[k - 1]) / (rows[k + 1, 0] - rows[k - 1, 0])
    mass = float(rows[k, 8]) if cause == "chute" else float(p.mass * 0.6)
    drag = rolling(shell) if cause == "chute" else (lambda _m: 1.0 * 0.5 * math.pi * wide**2 / 4)
    f = fall(p.world, path[k], v, mass, base, drag=drag, air=layers)
    _mark(p, t1 + float(rows[0, 0]), t1 + float(rows[-1, 0]), t1 + float(rows[k, 0]), t1 + float(rows[k, 0] + f["t"][-1]))
    high = rows[k, 1] - site.height
    cut(k)
    p.note("fault", "The lines of the parachute stay without load." if cause == "chute" else f"The parachute is let go {high / 1000:,.1f} km above the ground; the engines fire for three seconds.", t1 + float(rows[k, 0]))
    _strike(p, "Falling", t1 + rows[k, 0] + f["t"], f["r"], f["v"], 0 * f["t"], f"{'The parachute does not open.' if cause == 'chute' else 'The parachute is let go too early.'} {f['t'][-1]:,.0f} s of falling follow, from {high / 1000:,.1f} km.")
