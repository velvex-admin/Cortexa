"""The ways that lead to the halo orbit at the Moon, out of it, down to a low orbit and up again (`halo.py`).

Every way is first looked for with impulses, over all hours of a round, and then flown with real burns under the pull of all worlds.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import numpy as np

from cortexa.core.errors import CortexaError
from cortexa.flight import halo, orbits, space
from cortexa.flight.coast import Leg, fly
from cortexa.flight.meet import Meeting, bridge, normal
from cortexa.flight.sky import gm

if TYPE_CHECKING:
    from cortexa.flight.ascent import Pad
    from cortexa.flight.voyage import Pilot

DAY, HOUR = 86400.0, 3600.0
MOON = 1737.4e3
PASS = 130e3  # height of the low pass on the way there and home, m
BEFORE = 2 * HOUR  # so long before the low pass the search for the way home begins
ROUNDS = 7  # so many rounds are calculated: about six weeks
APART = np.array([0.0, -50e3, 0.0])  # where a craft enters the orbit when another waits in it: behind it


def _roll(far: np.ndarray, n: np.ndarray, axis: np.ndarray) -> float:
    """The `space.Aim.roll` of a pass that turns about `n`."""
    way = far / np.linalg.norm(far)
    k = (axis @ way) * way - axis
    k /= np.linalg.norm(k)
    return math.atan2(float(n @ np.cross(way, k)), float(n @ k))


def arrive(p: Pilot, *, days: float, longest: float = 1.5, to: str = "") -> None:
    """From an orbit around the Earth to the Moon, round it at a low height with a burn there, and into the halo orbit."""
    p.world_needs("earth")
    p.tick(0.2, "Finding the way into the halo orbit")
    free, closest, aside = p.fresh, MOON + PASS, None
    axis = space.pole(p.sky, "moon", p.t + days * DAY)
    _, engine = p.team(3150.0, "Leaving for the Moon")
    first = space.to_moon(p.sky, free or (lambda _d: (p.t, p.state)), p.mass, engine, days=days, aim=space.Aim(closest, roll=1.6), ground=free is not None) if free else None
    far = first.found.far if first else _coming(p, days)
    at = first.closest_at if first else p.t + days * DAY
    best = min(halo.link(p.sky, at, far, closest, axis, longest=longest), key=lambda x: x.cost)
    p.leave("moon", days=days, aim=space.Aim(closest, roll=best.roll))
    p.tick(0.45, "Entering the halo orbit")
    now = orbits.passing(gm("moon"), p.state[:3], p.state[3:], axis)
    best = min(halo.link(p.sky, p.t, now.far, now.closest, axis, longest=longest, roll=_roll(now.far, normal(p.state), axis)), key=lambda x: x.cost)
    ring = halo.ride(p.sky, p.t, ROUNDS, low_at=best.low_at)
    if to:
        aside = APART
        if not (p.waiting.get(to) or {}).get("halo"):
            raise CortexaError(f"No craft called {to} waits in the halo orbit.")
    ahead = p.state[3:] / np.linalg.norm(p.state[3:])
    kick = ahead * (best.speed - float(np.linalg.norm(p.state[3:])))
    assert p.way
    _fly(p, p.way, ring, p.t, best.when, kick, "Burn at the low pass of the Moon", "Entering the halo orbit", "On the way to the halo orbit", aside, spread=6 * HOUR, before=False)
    p.follow(ring)
    p.inside = True
    low = [r for t, r in ring.low if t > p.t]
    p.out.marks["halo"] = {"period_d": round(ring.period / DAY, 3), "low_km": [round(r / 1000 - 1737.4) for _, r in ring.low], "high_km": [round(r / 1000 - 1737.4) for _, r in ring.high]}
    p.note("orbit", f"In the halo orbit around the Moon: one round takes {ring.period / DAY:.2f} days, its low point lies about {np.mean(low) / 1000 - 1737.4:,.0f} km above the ground near the north pole, "
           f"its high point about {np.mean([r for _, r in ring.high]) / 1000 - 1737.4:,.0f} km beyond the south pole.")
    p.out.notes.append("The halo orbit drifts apart by itself within weeks. Real craft correct it a little on every round; Cortexa calculates one path that needs no correction for the length of the flight.")


def _coming(p: Pilot, days: float) -> np.ndarray:
    """About how fast and from where a craft comes to the Moon that leaves the Earth now."""
    t = p.t + days * DAY
    m = p.sky.state("moon", "earth", t)
    far, r0 = float(np.linalg.norm(m[:3])), float(np.linalg.norm(p.state[:3]))
    got = orbits.reach(gm("earth"), r0, far, days * DAY)
    if got is None:
        raise CortexaError("That is too slow for the way to the Moon.")
    side = r0 * got[0] / far
    out = math.sqrt(max(got[0] ** 2 - 2 * gm("earth") * (1 / r0 - 1 / far) - side**2, 0.0))
    n = np.cross(m[:3], m[3:])
    return out * m[:3] / far + side * np.cross(n / np.linalg.norm(n), m[:3] / far) - m[3:]


def _place(aside: np.ndarray | None) -> Any:
    if aside is None:
        return lambda s: s
    from cortexa.flight import dock

    def there(s: np.ndarray) -> np.ndarray:
        axes, spin, _, _ = dock.frame(s[None], gm("moon"))
        return s + dock.outward(axes[0], float(spin[0]), aside, np.zeros(3))

    return there


def _fly(p: Pilot, leg: Leg, ring: halo.Halo, t1: float, t2: float, kick: np.ndarray, one: str, two: str, between: str, aside: np.ndarray | None, *, spread: float = 0.0, before: bool = True) -> None:
    """Two burns from the path `leg` into the halo orbit; the hour of arrival is moved by up to `spread` to where both together cost least."""
    part = p.who(float(np.linalg.norm(kick)) + 60.0, one)
    place = _place(aside)
    best: tuple[float, Any, float] | None = None
    why: CortexaError | None = None
    step, middle = spread / 2, t2
    for _ in range(4 if spread else 1):
        for x in (middle - step, middle, middle + step) if spread else (middle,):
            if best and abs(x - best[2]) < 1:
                continue
            try:
                got = bridge(p.sky, "moon", leg, ring.leg, t1, x, kick if best is None else best[3], p.mass, part.engine, place=place, slack=80.0)  # type: ignore[misc]
            except (CortexaError, ArithmeticError) as e:
                why = e if isinstance(e, CortexaError) else None
                continue
            c = got[1].speed + got[3].speed
            if best is None or c < best[0]:
                best = (c, got, x, got[1].fixed)  # type: ignore[assignment]
        if best is None:
            raise why or CortexaError("No way into the halo orbit was found.")
        middle, step = best[2], step / 2
    assert best
    off = best[1][4][:3]
    if np.linalg.norm(off) > 20:  # a long burn ends a little beside the path: aim just as far to the other side
        best = (best[0], bridge(p.sky, "moon", leg, ring.leg, t1, best[2], best[3], p.mass, part.engine, place=lambda s: place(s) - np.concatenate([off, np.zeros(3)]), slack=80.0), best[2])  # type: ignore[misc]
    before_, first, way, second, _ = best[1]
    if before:
        p.draw(before_, "coast", "In orbit around the Moon")
    else:
        p.cut(float(first.leg.times[0]), leg)
    p.burnt(part, one, first)
    p.draw(first.leg, "burn", one, felt=first.felt)
    p.draw(way, "coast", between)
    part = p.who(second.speed, two)
    p.burnt(part, two, second)
    p.draw(second.leg, "burn", two, felt=second.felt)
    p.t, p.way = float(second.leg.times[-1]), None
    p.state = second.leg.states[-1][:6]


# -- between the halo orbit and a low one ---------------------------------------------------------------------------------------------------

def _between(p: Pilot, ring: halo.Halo, low: float, times: np.ndarray, site: Any, flat: np.ndarray | None, up: bool) -> tuple[float, float, np.ndarray, np.ndarray, float]:
    """The cheapest way between the halo orbit and a low point `low` metres from the middle of the Moon. `site(t)`: the direction over which the
    low orbit has to pass; `flat`: or the normal of the low orbit. `up`: from the low orbit to the halo. What comes back: when the halo
    orbit is left or entered, when the low point is passed, the change of speed at the halo orbit, the state at the low point, and both
    changes of speed together."""
    assert ring.leg.solution
    g, sign = gm("moon"), -1.0 if up else 1.0
    round_ = math.sqrt(g / low)

    def fall(t: float, v: np.ndarray) -> tuple[np.ndarray, float, np.ndarray]:
        s = np.asarray(ring.leg.solution(t))[:6].copy()  # type: ignore[misc]
        s[3:] += v * sign
        leg = fly(p.sky, "moon", s, t, t + sign * 3.0 * DAY, change=False, fine=1e-8, detail=6, until_low="moon", floor=-1.6e6)[-1]
        z, when = leg.states[-1][:6], float(leg.times[-1])
        n = np.cross(z[:3], z[3:])
        n /= np.linalg.norm(n)
        r = float(np.linalg.norm(z[:3]))
        beside = float(n @ site(when)) if flat is None else 0.0
        if flat is not None:
            return np.array([(r - low) / 1e5, float(z[:3] @ flat) / 1e5, float(z[3:] @ flat) / 100.0]), when, z
        return np.array([(r - low) / 1e5, beside * low / 1e5]), when, z

    best: tuple[float, float, float, np.ndarray, np.ndarray] | None = None
    for t in times:
        s = np.asarray(ring.leg.solution(float(t)))[:6]
        r = float(np.linalg.norm(s[:3]))
        if r < 20e6:
            continue  # near its low point the orbit is too fast to be left cheaply for a lower one
        # first guess: at a right angle to the way to the Moon just so much speed is left that the low point comes out
        up_ = s[:3] / r
        across = s[3:] - (s[3:] @ up_) * up_
        fair = math.sqrt(2 * g * low / r / (r + low))
        v = -across + across / np.linalg.norm(across) * fair
        if flat is not None:
            q = np.cross(flat, up_)
            v = -across + q / np.linalg.norm(q) * fair
        try:
            off, when, z = fall(float(t), v * sign)
            v = v * sign
            for _ in range(12):
                if np.abs(off).max() < 0.02:
                    break
                step = 0.05
                j = np.stack([(fall(float(t), v + e * step)[0] - off) / step for e in np.eye(3)], 1)
                d = np.linalg.lstsq(j, -off, rcond=1e-8)[0]
                v = v + d * min(1.0, 25.0 / max(float(np.linalg.norm(d)), 1e-9))
                off, when, z = fall(float(t), v)
            else:
                continue
        except (CortexaError, ArithmeticError):
            continue
        c = float(np.linalg.norm(v)) + float(np.linalg.norm(z[3:])) - round_
        c += 15.0 * abs(when - float(t)) / DAY + 1.0 * abs(when - times[0]) / DAY  # a day on the way is worth 15 metres per second, a day of waiting one
        if best is None or c < best[0]:
            best = (c, float(t), when, v, z)
    if best is None:
        raise CortexaError("No way between the halo orbit and a low orbit was found.")
    _, t, when, v, z = best
    return t, when, v, z, float(np.linalg.norm(v)) + float(np.linalg.norm(z[3:])) - round_


def lower(p: Pilot, *, height: float = 100e3, site: Pad | None = None) -> None:
    """Out of the halo orbit, down to the Moon and into a low orbit that passes over the landing place."""
    from cortexa.flight.voyage import site_way

    ring = _inside(p)
    p.tick(0.55, "Finding the way down from the halo orbit")
    way = site_way(p.sky, site) if site else (lambda _t: space.pole(p.sky, "moon", p.t))
    low = MOON + height
    times = p.t + np.arange(1.0, ring.period / HOUR, 6.0) * HOUR
    ideal = passing_low(p, height)
    t, when, v, z, _ = _between(p, ring, ideal, times, lambda x: way(x + 4 * HOUR), None, False)
    speed = float(np.linalg.norm(v))
    what = "Leaving the halo orbit"
    part = p.who(speed + float(np.linalg.norm(z[3:])) - math.sqrt(gm("moon") / low), what)
    begin = t - part.engine.seconds(p.mass, speed) / 2
    assert ring.leg.solution

    def go(v: np.ndarray) -> tuple[np.ndarray, space.Burn, Leg]:
        size = float(np.linalg.norm(v))
        b = space.burn(p.sky, "moon", np.asarray(ring.leg.solution(begin))[:6], begin, p.mass, part.engine, size, fixed=v / size)  # type: ignore[misc]
        w = fly(p.sky, "moon", b.leg.states[-1][:6], float(b.leg.times[-1]), when + DAY, change=False, fine=1e-10, detail=12, until_low="moon")[-1]
        return w.states[-1][:3] - z[:3], b, w

    off, b, w = go(v)
    for _ in range(8):
        if np.linalg.norm(off) < 500:
            break
        j = np.stack([(go(v + e * 0.05)[0] - off) / 0.05 for e in np.eye(3)], 1)
        v = v - np.linalg.lstsq(j, off, rcond=1e-8)[0]
        off, b, w = go(v)
    wait(p, begin)
    p.burnt(part, what, b)
    p.draw(b.leg, "burn", what, felt=b.felt)
    p.inside = False
    t1 = float(w.times[-1])
    beyond = fly(p.sky, "moon", b.leg.states[-1][:6], float(b.leg.times[-1]), t1 + 0.3 * DAY, change=False, fine=1e-10, detail=12)[-1]  # past the low point, for the burn around it
    p.draw(w, "coast", "Down towards the Moon")
    p.t, p.state, p.way = t1, w.states[-1][:6], beyond
    p.stop(height=height)


def passing_low(p: Pilot, height: float) -> float:
    """How far from the middle of the Moon to pass, because the orbit sinks a little during the braking burn."""
    return MOON + height + p.higher("moon", height, None, 0.0, None)


def plane_up(p: Pilot, place: Any) -> tuple[np.ndarray, float]:
    """The orbit into which to climb from the ground so that the way up to the halo orbit is cheapest: its normal, and when it is left."""
    ring = _ring(p)
    _, when, _, z, _ = _between(p, ring, MOON + 90e3, p.t + np.arange(6.0, ring.period / HOUR + 30, 6.0) * HOUR, place, None, True)
    return normal(z), when


def rise(p: Pilot, to: str = "") -> None:
    """From a low orbit up into the halo orbit, or to a craft that waits there."""
    ring = _ring(p)
    p.tick(0.84, "Finding the way up to the halo orbit")
    o = p.orbit()
    if o["high_m"] > 400e3:
        raise CortexaError("The way up begins from a low orbit around the Moon.")
    t, when, _, z, _ = _between(p, ring, MOON + o["low_m"], p.t + np.arange(8.0, ring.period / HOUR + 30, 4.0) * HOUR, None, normal(p.state), True)
    stay = max(when - p.t - 1.2 * o["period_s"], 0.0)
    if stay > 0.6 * o["period_s"]:
        p.rest(stay, "Waiting for the right hour")
    leg = fly(p.sky, "moon", p.state, p.t, p.t + 3.5 * o["period_s"], change=False, fine=1e-10, detail=12)[-1]
    assert leg.solution
    # the moment of this turn at which the craft stands where the way up begins
    own = np.linspace(p.t + 0.2 * o["period_s"], p.t + 3.0 * o["period_s"], 1200)
    s = np.asarray(leg.solution(own))[:3].T
    s /= np.linalg.norm(s, axis=1)[:, None]
    near = s @ (z[:3] / np.linalg.norm(z[:3])) - 1e-3 * np.abs(own - when) / o["period_s"]
    t1 = float(own[int(np.argmax(near))])
    v = np.asarray(leg.solution(t1))[3:6]
    kick = z[3:] - v
    _fly(p, leg, ring, t1, t, kick, "Leaving the low orbit", "Entering the halo orbit", "Up to the halo orbit", APART if to else None, spread=3 * HOUR)
    p.inside = True
    p.note("orbit", "Back in the halo orbit around the Moon.")


# -- home ----------------------------------------------------------------------------------------------------------------------------------

def leave(p: Pilot, *, days: float, aim: space.Aim, longest: float = 1.5) -> space.Leave:
    """Out of the halo orbit into a low pass of the Moon, where the burn for the way home follows. What comes back is
    the way home from there."""
    ring = _inside(p)
    p.tick(0.85, "Finding the way out of the halo orbit")
    axis, closest = space.pole(p.sky, "moon", p.t), MOON + PASS
    low_at = next(t for t, _ in ring.low if t > p.t)
    middle = p.t + 0.6 * ring.period
    times = p.t + np.arange(16 * HOUR, 1.05 * ring.period + 16 * HOUR, ring.period / 90)
    best: tuple[float, float, bool] | None = None
    for north in (True, False):  # the Moon carries the whole picture round with it: one search serves for a whole round
        table: list[float] = []
        halo.link(p.sky, middle, space.homebound(p.sky, middle, days, aim, north), closest, axis, out=True, longest=longest, table=table)
        for t in times:
            c = table[round(((float(t) - low_at) / ring.period + 0.5) * 90) % 90] + 3.0 * (float(t) - p.t) / DAY
            if best is None or c < best[0]:
                best = (c, float(t), north)
    assert best
    _, t, north = best
    far, aim, arrive = space.homebound(p.sky, t, days, aim, north), replace(aim, north=north), t + days * DAY
    done: tuple[Any, ...] | None = None
    for _ in range(4):
        # The pass is laid so that it leaves in the direction that the last way home really needed; then the burn there needs no turn.
        x = min(halo.link(p.sky, t, far, closest, axis, out=True, low_at=low_at, longest=longest), key=lambda x: x.cost)
        begin, burn_, w, pass_, part = _fall(p, ring, t, halo.pass_at(far, closest, x.roll, axis, True), x)
        assert pass_.solution
        s = np.asarray(pass_.solution(t))[:6]
        L = space.past(p.sky, "moon", pass_, t, burn_.after, part.engine, orbits.from_far(gm("moon"), s[:3], far) - s[3:], arrive, aim)
        if done is None or burn_.speed + L.speed < done[1].speed + done[4].speed:
            done = (begin, burn_, w, part, L)
        if L.speed < x.pass_burn + 12:
            break
        z = L.burn.leg.states[-1]
        far, arrive = -orbits.passing(gm("moon"), z[:3], -z[3:6], axis).far, L.closest_at
    assert done
    begin, burn_, w, part, L = done
    what = "Leaving the halo orbit"
    wait(p, begin)
    p.burnt(part, what, burn_)
    p.draw(burn_.leg, "burn", what, felt=burn_.felt)
    p.inside = False
    t1 = t - BEFORE
    cut = w.times < t1
    assert w.solution
    p.draw(Leg("moon", np.append(w.times[cut], t1), np.vstack([w.states[cut], np.asarray(w.solution(t1))[:6]]), w.solution), "coast", "Down towards the Moon")
    p.t, p.state = t1, np.asarray(w.solution(t1))[:6]
    return L


def _fall(p: Pilot, ring: halo.Halo, t: float, aim: tuple[np.ndarray, np.ndarray], x: halo.Link) -> tuple[float, space.Burn, Leg, Leg, Any]:
    """The burn out of the halo orbit that leads at the moment `t` to the place of the low pass: when it begins, the burn, the way down, the path
    past the Moon, and which part burns."""
    r, d = aim
    here = where(ring, x.when)

    def back(v: np.ndarray) -> np.ndarray:
        return fly(p.sky, "moon", np.concatenate([r, v]), t, x.when, change=False, fine=1e-10, detail=8, floor=-1.6e6)[-1].states[-1][:6]

    v = d * x.speed  # seen backwards, from the pass out to the orbit, small errors stay small
    for _ in range(10):
        s = back(v)
        if np.linalg.norm(s[:3] - here[:3]) < 100:
            break
        j = np.stack([(back(v + e * 0.01)[:3] - s[:3]) / 0.01 for e in np.eye(3)], 1)
        step = np.linalg.solve(j, here[:3] - s[:3])
        v = v + step * min(1.0, 40.0 / float(np.linalg.norm(step)))
    else:
        raise CortexaError("No way home out of the halo orbit was found.")
    kick = s[3:] - here[3:]
    part = p.who(x.pass_burn + float(np.linalg.norm(kick)), "Leaving the halo orbit")
    begin = x.when - part.engine.seconds(p.mass, float(np.linalg.norm(kick))) / 2
    first = where(ring, begin)

    def go(v: np.ndarray) -> tuple[np.ndarray, space.Burn, Leg]:
        size = float(np.linalg.norm(v))
        b = space.burn(p.sky, "moon", first, begin, p.mass, part.engine, size, fixed=v / size)
        w = fly(p.sky, "moon", b.leg.states[-1][:6], float(b.leg.times[-1]), t + 0.2 * DAY, change=False, fine=1e-10, detail=12, floor=-1.6e6)[-1]
        assert w.solution
        return np.asarray(w.solution(t))[:3] - r, b, w

    off, burn_, w = go(kick)
    for _ in range(8):
        if np.linalg.norm(off) < 500:
            break
        j = np.stack([(go(kick + e * 0.05)[0] - off) / 0.05 for e in np.eye(3)], 1)
        kick = kick - np.linalg.lstsq(j, off, rcond=1e-8)[0]
        off, burn_, w = go(kick)
    if np.linalg.norm(off) > 20e3:
        raise CortexaError("The way home out of the halo orbit could not be calculated closely enough.")
    assert w.solution
    pass_ = fly(p.sky, "moon", np.asarray(w.solution(t - BEFORE))[:6], t - BEFORE, t + 0.2 * DAY, change=False, fine=1e-10, detail=12, floor=-1.6e6)[-1]
    return begin, burn_, w, pass_, part


def where(ring: halo.Halo, t: float) -> np.ndarray:
    assert ring.leg.solution
    return np.asarray(ring.leg.solution(min(t, float(ring.leg.times[-1]))))[:6]


def meet(p: Pilot, part: Any, beside: np.ndarray) -> Meeting:
    """From a place some way behind to one close beside the other craft, both in the halo orbit: two small burns, half a day apart."""
    ring = _inside(p)
    own = fly(p.sky, "moon", p.state, p.t, p.t + 1.5 * DAY, change=False, fine=1e-10, detail=12)[-1]
    assert own.solution
    t1 = p.t + 1.5 * HOUR
    t2 = t1 + 12 * HOUR
    kick = (where(ring, t2)[:3] - np.asarray(own.solution(t2))[:3]) / (t2 - t1)
    first, fire, way, second, d = bridge(p.sky, "moon", own, ring.leg, t1, t2, kick, p.mass, part.engine, place=_place(beside), slack=20.0)
    t = np.append(np.arange(p.t, t2, 1800.0), t2 + HOUR)
    assert ring.leg.solution
    target = Leg("moon", t, np.asarray(ring.leg.solution(t))[:6].T, ring.leg.solution)
    return Meeting(0.0, first, fire, way, second, target, float(np.linalg.norm(d[:3])), float(np.linalg.norm(d[3:])), 0.0)


def resume(p: Pilot) -> None:
    """A flight that begins in the halo orbit: the orbit is laid anew, so that the craft stands in the same part of the round."""
    best = None
    for k in np.linspace(0, 1, 40, endpoint=False):
        time, course = halo.even()
        s = halo.into_sky(p.sky, p.t, course(k * time))
        off = float(np.linalg.norm(s[:3] - p.state[:3]))
        if best is None or off < best[0]:
            best = (off, k)
    assert best
    ring = halo.ride(p.sky, p.t, ROUNDS, low_at=p.t - (best[1] - 0.5) * halo.SYNODIC / halo.ROUNDS)
    p.follow(ring)
    p.state, p.inside = where(ring, p.t), True


def wait(p: Pilot, until: float) -> None:
    """On round the halo orbit."""
    ring = _inside(p)
    if until > float(ring.leg.times[-1]):
        raise CortexaError("The stay in the halo orbit is longer than Cortexa has calculated the orbit for (about six weeks).")
    if until - p.t < 1:
        return
    assert ring.leg.solution
    t = np.append(np.arange(p.t, until, 1800.0), until)
    p.draw(Leg("moon", t, np.asarray(ring.leg.solution(t))[:6].T, ring.leg.solution), "coast", "In the halo orbit around the Moon")
    p.t, p.state = until, np.asarray(ring.leg.solution(until))[:6]


def _ring(p: Pilot) -> halo.Halo:
    if p.halo is None:
        raise CortexaError("No craft of this flight is in the halo orbit at the Moon.")
    return p.halo


def _inside(p: Pilot) -> halo.Halo:
    if not p.inside:
        raise CortexaError("The craft is not in the halo orbit at the Moon.")
    return _ring(p)
