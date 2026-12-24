"""Launch to orbit: a point-mass rocket with drag, gravity, staging and the ground's own speed (D-32).

What is modelled: gravity falling off with height, thrust changing with air pressure, drag from a
generic curve, instant staging after a short pause, steering in the plane of the wanted orbit.
What is not: wind, engine throttling, structure, guidance errors, oblate gravity.

Through the air the rocket tips over once and then follows its own path (a gravity turn). Above
it, the last stage steers by powered explicit guidance, the method the Space Shuttle used. How far
to tip over, and how low to level out, is found by trying many paths at once and closing in on
the best. The rocket levels out at that lowest point, coasts half a turn up to the wanted height,
and makes one more burn there to round the orbit off. An earlier stage that can finish alone does so,
and one that would overshoot is let go early.

Where there is no air worth the name, a second method competes with the first: burn at a low slant until
the arc ahead is as high as the wanted orbit, coast up to its top, and burn again there. On the smallest
worlds, where orbit is reached within seconds, it is the only one that works.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from cortexa.environment import atmosphere
from cortexa.simulation.flight.orbits import G0, Elements, circular_speed, rocket_equation


SEPARATION = 3.0  # seconds without thrust between stages


@dataclass(frozen=True, slots=True)
class Stage:
    dry: float
    propellant: float
    thrust_vac: float
    isp_vac: float
    thrust_sea: float = 0.0  # zero: same as in vacuum (an engine made for space)
    pause: float = SEPARATION  # seconds without thrust after it
    part: int = 0  # which stage of the real rocket this is: one stage can burn in several ways, one after the other

    @property
    def flow(self) -> float:
        return self.thrust_vac / (self.isp_vac * G0)

    @property
    def burn(self) -> float:
        return self.propellant / self.flow

    @property
    def exit_area(self) -> float:
        return max(0.0, (self.thrust_vac - self.thrust_sea) / 101325) if self.thrust_sea else 0.0


@dataclass(frozen=True, slots=True)
class Rocket:
    stages: tuple[Stage, ...]
    payload: float
    diameter: float
    drag: float = 1.0  # multiplies the generic drag curve

    @property
    def mass(self) -> float:
        return self.payload + sum(s.dry + s.propellant for s in self.stages)

    def ideal_speed(self) -> float:
        """What the rocket equation promises in empty space."""
        total, m = 0.0, self.mass
        for s in self.stages:
            total += rocket_equation(s.isp_vac, m, m - s.propellant)
            m -= s.propellant + s.dry
        return total

    def left_after(self, used: float) -> float:
        """Speed the rocket can still gain once `used` kilograms of propellant are gone."""
        total, m = 0.0, self.mass
        for s in self.stages:
            burnt = min(max(used, 0.0), s.propellant)
            used -= burnt
            m -= burnt
            rest = s.propellant - burnt
            total += rocket_equation(s.isp_vac, m, m - rest) if rest > 0 else 0.0
            m -= rest + s.dry
        return total

    def spend(self, used: float, speed: float) -> float:
        """Propellant gone in all after gaining `speed` more."""
        m, gone = self.mass, 0.0
        for s in self.stages:
            burnt = min(max(used - gone, 0.0), s.propellant)
            m -= burnt
            rest = s.propellant - burnt
            can = rocket_equation(s.isp_vac, m, m - rest) if rest > 0 else 0.0
            if speed <= can:
                return gone + burnt + m * (1 - math.exp(-speed / (s.isp_vac * G0)))
            speed -= can
            gone += s.propellant
            m -= rest + s.dry
        return gone

    @staticmethod
    def from_facts(f: dict[str, Any], payload: float | None = None) -> Rocket:
        return Rocket(
            tuple(Stage(s["dry_kg"], s["propellant_kg"], s["thrust_vac_n"], s["isp_vac_s"], s.get("thrust_sea_n") or 0.0,
                        s.get("pause_s", SEPARATION), i) for i, s in enumerate(f["stages"])),
            f["payload_kg"] if payload is None else payload, f["diameter_m"], f.get("drag_factor", 1.0))


@dataclass(frozen=True, slots=True)
class Pad:
    body: str
    gm: float
    radius: float  # of the ground under the pad
    latitude: float
    ground_speed: float
    height: float = 0.0  # above the reference surface, for the air


@dataclass(slots=True)
class Flight:
    reached: bool
    impossible: str = ""
    samples: dict[str, list[float]] = field(default_factory=dict)
    orbit: Elements | None = None
    left_over: float = 0.0  # propellant (kg)
    margin: float = 0.0  # speed still available (m/s); negative: how much was missing
    max_q: float = 0.0
    max_g: float = 0.0
    losses: dict[str, float] = field(default_factory=dict)
    duration: float = 0.0
    steering: dict[str, float] = field(default_factory=dict)
    first_orbit: Elements | None = None  # before the last burn that rounds it off
    gave_up: bool = False  # no path was found although there was propellant left: says nothing about the rocket


def _drag(mach: np.ndarray) -> np.ndarray:
    """Generic slender-rocket drag coefficient."""
    return np.interp(mach, (0, 0.6, 0.85, 1.05, 1.3, 2.0, 3.0, 5.0, 10.0), (0.28, 0.28, 0.38, 0.56, 0.52, 0.40, 0.30, 0.24, 0.22))


class _Air:
    """The atmosphere as a table, quick to look up for hundreds of paths at once."""

    def __init__(self, body: str) -> None:
        self.top = atmosphere.top(body)
        if self.top:
            self.h = np.linspace(-9000, self.top, 1200)
            a = [atmosphere.air(body, float(max(z, -5000 if body == "earth" else z))) for z in self.h]
            self.log_rho = np.log([max(x.density, 1e-30) for x in a])
            self.log_p = np.log([max(x.pressure, 1e-30) for x in a])
            self.sound = np.array([max(x.sound, 1.0) for x in a])

    def at(self, h: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if not self.top:
            z = np.zeros_like(h)
            return z, z, z + 1
        on = h < self.top
        return (np.where(on, np.exp(np.interp(h, self.h, self.log_rho)), 0),
                np.where(on, np.exp(np.interp(h, self.h, self.log_p)), 0), np.interp(h, self.h, self.sound))


THIN = 50.0  # pascals at the ground: below this the air does not steer a rocket


def _fly(rocket: Rocket, pad: Pad, air: _Air, target_r: float, azimuth: float, p: np.ndarray, dt: float,
         keep: bool, hop: bool = False) -> dict[str, Any]:
    """Fly many steering choices together. p: (n, 3) = degrees of tip-over near the ground, degrees
    of extra climb held after leaving the air until guidance takes over, and the radius to level out at.

    For a hop, p is the slant (degrees above level) at the beginning and at the end of the burn; the third is unused."""
    n = len(p)
    r, s = np.full(n, pad.radius), np.zeros(n)
    vr, vt = np.zeros(n), np.full(n, pad.ground_speed * math.sin(azimuth))
    vc = np.full(n, pad.ground_speed * math.cos(azimuth))
    air_t, air_c = pad.ground_speed * math.sin(azimuth), pad.ground_speed * math.cos(azimuth)
    area = math.pi * rocket.diameter**2 / 4 * rocket.drag
    low_r = np.full(n, target_r) if hop else p[:, 2]
    goal = -pad.gm / (low_r + target_r)
    v_low = np.sqrt(2 * (pad.gm / low_r + goal))
    done, crashed = np.zeros(n, bool), np.zeros(n, bool)
    t_end, used = np.zeros(n), np.zeros(n)
    loss_g, loss_d, loss_s = np.zeros(n), np.zeros(n), np.zeros(n)
    max_q, max_g = np.zeros(n), np.zeros(n)
    free = np.full(n, np.inf)  # when each path leaves the thick air
    log: list[tuple[Any, ...]] = []
    has_air = air.top > 0 and atmosphere.air(pad.body, pad.height).pressure > THIN
    kick = np.radians(p[:, 0])
    rise = 12.0 if has_air else 6.0  # seconds of straight climb at an ordinary pace
    whole = circular_speed(pad.gm, target_r)
    if hop:  # clear the tower, no more: on a small world every second counts
        push = rocket.stages[0].thrust_vac / rocket.mass - pad.gm / pad.radius**2
        rise = min(math.sqrt(2 * 40 / push), 12.0, 0.2 * whole / push)
    t, m_top = 0.0, rocket.mass

    def deriv(r, vr, vt, vc, m, pitch, side, thrust_vac, exit_area):
        h = r - pad.radius + pad.height
        rho, pr, snd = air.at(h)
        ut, uc = vt - air_t * r / pad.radius, vc - air_c * r / pad.radius
        speed = np.sqrt(vr**2 + ut**2 + uc**2) + 1e-9
        q = 0.5 * rho * speed**2
        d = q * area * _drag(speed / snd) / m
        a = np.maximum(thrust_vac - pr * exit_area, 0) / m
        cp = np.cos(pitch)
        g = pad.gm / r**2
        ar = a * np.sin(pitch) - d * vr / speed - g + (vt**2 + vc**2) / r
        at = a * cp * np.cos(side) - d * ut / speed - vr * vt / r
        ac = a * cp * np.sin(side) - d * uc / speed - vr * vc / r
        return ar, at, ac, a, d, q, g, speed

    ga, gb, gt = np.zeros(n), np.zeros(n), np.full(n, 1.0)  # guidance: two constants and the time to go
    guided = np.zeros(n, bool)
    last_index = len(rocket.stages) - 1
    dv_left = rocket.ideal_speed()
    # a stage steers itself into orbit if it is the last one, or strong enough to do it alone
    alone, m_now = [], rocket.mass
    for st in rocket.stages:
        alone.append(rocket_equation(st.isp_vac, m_now, m_now - st.propellant) > 1.3 * float(v_low.max()))
        m_now -= st.propellant + st.dry
    alone[last_index] = True

    def arc(r, vr, vt, vc):
        """One over the height of the top of the arc: it falls steadily as speed is gained, even through escape."""
        v2 = vt**2 + vc**2
        en = (vr**2 + v2) / 2 - pad.gm / r
        return -2 * en / (pad.gm * (1 + np.sqrt(np.maximum(0, 1 + 2 * en * r**2 * v2 / pad.gm**2))))

    def guide(r, vr, vh, m, thrust, flow, elapsed):
        """One pass of powered explicit guidance towards level flight at the low point of the orbit."""
        nonlocal ga, gb, gt
        ve, tau = thrust / flow, m / flow
        acc = thrust / m
        limit = 0.97 * tau
        tt = np.clip(gt - elapsed, 1, limit)
        for _ in range(3 if elapsed else 12):
            b0 = -ve * np.log(1 - tt / tau)
            b1 = b0 * tau - ve * tt
            c0 = b0 * tt - b1
            c1 = c0 * tau - ve * tt**2 / 2
            det = b0 * c1 - b1 * c0
            mb, mc = -vr, low_r - r - vr * tt
            na, nb = (mb * c1 - b1 * mc) / det, (b0 * mc - mb * c0) / det
            w_t = v_low / low_r
            c_now = (pad.gm / r**2 - vh**2 / r) / acc
            c_end = (pad.gm / low_r**2 - w_t**2 * low_r) / (acc / (1 - tt / tau))
            fr, fr_end = np.clip(na + c_now, -0.9, 0.95), np.clip(na + nb * tt + c_end, -0.9, 0.95)
            frd = (fr_end - fr) / tt
            f0, f1, f2 = 1 - fr**2 / 2, -fr * frd, -frd**2 / 2
            dh = low_r * v_low - r * vh
            dv = (dh / ((r + low_r) / 2) + ve * tt * (f1 + f2 * tau) + f2 * ve * tt**2 / 2) / np.maximum(f0 + f1 * tau + f2 * tau**2, 0.2)
            tt = np.clip(tau * (1 - np.exp(-np.maximum(dv, 1) / ve)), 1, limit)
        steady = (tt > 12) | (elapsed == 0)
        ga, gb = np.where(steady, na, ga + gb * elapsed), np.where(steady, nb, gb)
        gt = np.where(steady, tt, np.maximum(gt - elapsed, 0.5))
        return ga + (pad.gm / r**2 - vh**2 / r) / acc

    phases: list[tuple[float, float, float, float]] = []
    for i, st in enumerate(rocket.stages):
        phases.append((st.burn, st.flow, st.thrust_vac, st.exit_area))
        if i < last_index and st.pause:
            phases.append((st.pause, 0.0, 0.0, 0.0))
    stage = 0
    for length, flow, thrust, exit_area in phases:
        steps = max(1, round(length / dt))
        d_t = length / steps
        fresh = True
        for k in range(steps):
            m = m_top - flow * d_t * k
            going = ~(done | crashed)
            if not going.any():
                break
            h = r - pad.radius + pad.height
            rho, _, _ = air.at(h)
            ut = vt - air_t * r / pad.radius
            vh_air = np.sqrt(ut**2 + (vc - air_c * r / pad.radius) ** 2)
            vh = np.sqrt(vt**2 + vc**2)
            q = 0.5 * rho * (vr**2 + vh_air**2)
            path = np.arctan2(vr, np.maximum(vh_air, 1e-6))
            leaving = np.isinf(free) & ((q < 100) | (not has_air)) & (t > rise + (30 if has_air else 14))
            free = np.where(leaving, t, free)
            # straight up, then tip over, then follow the path through the air, then a held climb
            pitch = np.where(t < rise + 14, math.pi / 2 - kick * np.clip((t - rise) / 10, 0, 1), np.clip(path, -0.3, math.pi / 2))
            pitch = np.where(np.isinf(free), pitch, np.clip(np.arctan2(vr, vh) + np.radians(p[:, 1]), -0.3, 1.45))
            if hop:
                gained = np.clip(np.sqrt(vr**2 + vt**2 + vc**2) / whole, 0, 1)
                slant = np.radians(p[:, 0] + (p[:, 1] - p[:, 0]) * gained)
                pitch = math.pi / 2 + (slant - math.pi / 2) * min(1.0, max(0.0, (t - rise) / max(rise, 1e-3)))
            elif flow and alone[stage]:
                ready = ~np.isinf(free) | (has_air & (t > rise + 60) & (h > 0.5 * air.top))
                if ready.any():
                    if fresh:
                        gt = np.full(n, 0.6 * length)
                    sine = guide(r, vr, vh, m, thrust, flow, 0.0 if fresh else d_t)
                    fresh = False
                    guided |= ready
                    pitch = np.where(guided, np.arcsin(np.clip(sine, -0.5, 0.97)), pitch)
            to_go = dv_left + (thrust / flow * math.log(m / m_top) if flow else 0)
            side = -np.arcsin(np.clip(vc / max(to_go * 0.55, 200), -0.45, 0.45)) if abs(air_c) > 1 else np.zeros(n)
            side = np.where(t < rise + 14, 0, side)
            if hop:  # the ground's own sideways speed can be a good part of the whole on a small world
                still = np.maximum(whole - np.sqrt(vr**2 + vt**2), 0.12 * whole)
                side = np.zeros(n) if t < rise else -np.arcsin(np.clip(vc / (still * 0.55), -0.7, 0.7))
            if keep:
                x = deriv(r, vr, vt, vc, m, pitch, side, thrust, exit_area)
                log.append((t, float(h[0]), float(s[0]), float(vr[0]), float(vt[0]), float(vc[0]), float(x[7][0]), m,
                            float(x[5][0]), float(x[3][0] - x[4][0]) / G0, math.degrees(float(pitch[0])), stage))
            m1, m2 = m - flow * d_t / 2, m - flow * d_t
            a1 = deriv(r, vr, vt, vc, m, pitch, side, thrust, exit_area)
            hh = d_t / 2
            a2 = deriv(r + vr * hh, vr + a1[0] * hh, vt + a1[1] * hh, vc + a1[2] * hh, m1, pitch, side, thrust, exit_area)
            a3 = deriv(r + (vr + a1[0] * hh) * hh, vr + a2[0] * hh, vt + a2[1] * hh, vc + a2[2] * hh, m1, pitch, side, thrust, exit_area)
            a4 = deriv(r + (vr + a2[0] * hh) * d_t, vr + a3[0] * d_t, vt + a3[1] * d_t, vc + a3[2] * d_t, m2, pitch, side, thrust, exit_area)

            def mix(i: int) -> np.ndarray:
                return (a1[i] + 2 * a2[i] + 2 * a3[i] + a4[i]) / 6

            nr, nt, nc = vr + mix(0) * d_t, vt + mix(1) * d_t, vc + mix(2) * d_t
            new_r = r + vr * d_t + (a1[0] + a2[0] + a3[0]) / 6 * d_t**2
            energy = (nr**2 + nt**2 + nc**2) / 2 - pad.gm / new_r
            before = (vr**2 + vt**2 + vc**2) / 2 - pad.gm / r
            # stop exactly when the orbit has the wanted size
            hit = going & (energy >= goal)
            part = np.where(hit, np.clip((goal - before) / np.maximum(energy - before, 1e-9), 0, 1), 1)
            if hop:
                u0, u1 = arc(r, vr, vt, vc), arc(new_r, nr, nt, nc)
                hit = going & (u1 <= 1 / target_r) & (t > rise)
                part = np.where(hit, np.clip((u0 - 1 / target_r) / np.maximum(u0 - u1, 1e-30), 0, 1), 1)
            w = np.where(going, part, 0)
            s = s + w * d_t * vt / r
            if flow:
                v_all = np.sqrt(vr**2 + vt**2 + vc**2) + 1e-9
                loss_g += w * d_t * a1[6] * vr / v_all
                loss_d += w * d_t * a1[4]
                along = (np.sin(pitch) * vr + np.cos(pitch) * (np.cos(side) * vt + np.sin(side) * vc)) / v_all
                loss_s += w * d_t * a1[3] * (1 - along)
            max_q = np.where(going, np.maximum(max_q, a1[5]), max_q)
            max_g = np.where(going, np.maximum(max_g, np.abs(a1[3] - a1[4]) / G0), max_g)
            r, vr, vt, vc = r + w * (new_r - r), vr + w * (nr - vr), vt + w * (nt - vt), vc + w * (nc - vc)
            used += w * d_t * flow
            t_end = np.where(going, t + part * d_t, t_end)
            done |= hit
            crashed |= going & (new_r < pad.radius - 1) & (t > 1)
            t += d_t
        if flow:
            dv_left -= rocket_equation(rocket.stages[stage].isp_vac, m_top, m_top - flow * length)
            m_top -= flow * length
            m_top -= rocket.stages[stage].dry
            stage += 1
    return {"r": r, "s": s, "vr": vr, "vt": vt, "vc": vc, "done": done, "crashed": crashed, "t": t_end, "used": used,
            "loss": (loss_g, loss_d, loss_s), "max_q": max_q, "max_g": max_g, "log": log}


def _score(o: dict[str, Any], pad: Pad, target_r: float, floor: float, burn_all: float) -> np.ndarray:
    """Lower is better: first reach orbit, then a round one, then with the most fuel left."""
    vh2 = o["vt"] ** 2 + o["vc"] ** 2
    energy = (o["vr"] ** 2 + vh2) / 2 - pad.gm / o["r"]
    h2 = o["r"] ** 2 * vh2
    e = np.sqrt(np.maximum(0, 1 + 2 * energy * h2 / pad.gm**2))
    peri = h2 / pad.gm / (1 + e)
    short = np.maximum(0, floor - peri) / target_r
    sc = np.where(o["done"], 0.0, 40 + (energy - -pad.gm / (2 * target_r)) / (-pad.gm / (2 * target_r)) * 100)
    apo = h2 / pad.gm / np.maximum(1 - e, 0.05)
    second = np.abs(circular_speed(pad.gm, target_r) - np.sqrt(np.maximum(0, pad.gm * (2 / target_r - 2 / (target_r + peri)))))
    miss = np.minimum(np.abs(apo - target_r) / target_r, 0.3)
    sc = sc + short * 400 + miss * 60 + (o["used"] / burn_all + second / 3400) * 6
    return sc + np.where(o["crashed"], 500, 0) + np.maximum(0, o["max_q"] - 60e3) / 1e4


def launch(rocket: Rocket, pad: Pad, *, altitude: float, inclination: float | None = None, level_out: float,
           progress: Callable[[float, str], None] = lambda *_: None, seed: int = 7) -> Flight:
    """Find the best path to a round orbit `altitude` metres up and fly it."""
    lat = abs(pad.latitude)
    inclination = lat if inclination is None else inclination
    if inclination < lat - 0.05 or inclination > 180 - lat + 0.05:
        return Flight(False, f"From {lat:.0f}° latitude the flattest direct orbit is tilted {lat:.0f}°.")
    ratio = math.cos(math.radians(inclination)) / max(math.cos(math.radians(pad.latitude)), 1e-9)
    azimuth = math.asin(max(-1.0, min(1.0, ratio)))  # from north, towards east
    target_r = pad.radius - pad.height + altitude
    air = _Air(pad.body)
    g = pad.gm / pad.radius**2
    first = rocket.stages[0]
    p0 = atmosphere.air(pad.body, pad.height).pressure
    lift = (first.thrust_vac - p0 * first.exit_area) / (rocket.mass * g)
    if lift < 1.03:
        why = (f"The engines push {lift * 100:.0f}% of the rocket's weight here, so it cannot leave the ground.")
        return Flight(False, why, max_g=lift)
    thin = not air.top or p0 < THIN
    found = [_search(rocket, pad, air, target_r, azimuth, inclination, altitude, level_out, seed, progress)]
    if thin:
        found.append(_search_hop(rocket, pad, air, target_r, azimuth, inclination, seed, progress))
    if not any(f.reached for f in found) and len(rocket.stages) > 1:
        # the lower stage throws the rocket past the wanted orbit: let it go early
        one = rocket.stages[0]
        for share in (0.85, 0.7, 0.55, 0.4, 0.25, 0.12):
            early = replace(rocket, stages=(replace(one, dry=one.dry + one.propellant * (1 - share), propellant=one.propellant * share), *rocket.stages[1:]))
            f = _search(early, pad, air, target_r, azimuth, inclination, altitude, level_out, seed, progress)
            f.steering["first_stage_burnt"] = share
            found.append(f)
            if f.reached:
                break
    best = max(found, key=lambda f: (f.reached, f.margin))
    if not best.reached:
        # out of propellant is an answer; a path not found while plenty was left is not
        best.gave_up = best.left_over > 0.03 * sum(st.propellant for st in rocket.stages)
    return best


def _search(rocket: Rocket, pad: Pad, air: _Air, target_r: float, azimuth: float, inclination: float, altitude: float,
            level_out: float, seed: int, progress: Callable[[float, str], None]) -> Flight:
    """Climb, level out at the low point, and coast half a turn up."""
    rng = np.random.default_rng(seed)
    has_air = air.top > 0 and atmosphere.air(pad.body, pad.height).pressure > THIN
    base = pad.radius - pad.height
    low = np.array([0.1 if has_air else 5.0, -12.0, base + min(level_out, altitude)])
    high = np.array([30.0 if has_air else 88.0, 40.0, target_r])
    burn_all = sum(s.propellant for s in rocket.stages)
    floor = base + min(level_out, altitude) - 2000
    pool = low + (high - low) * rng.random((360, 3)) ** np.array([2.0 if has_air else 1.0, 1.0, 1.0])
    best, best_score = pool[0], math.inf
    dt = max(1.0, sum(s.burn for s in rocket.stages) / 400)
    rounds = 7
    for i in range(rounds):
        o = _fly(rocket, pad, air, target_r, azimuth, pool, dt, False)
        sc = _score(o, pad, target_r, floor, burn_all)
        order = np.argsort(sc)
        if sc[order[0]] < best_score:
            best, best_score = pool[order[0]].copy(), float(sc[order[0]])
        elite = np.vstack([pool[order[:18]], best])
        spread = elite.std(0) * 1.2 + (high - low) * 0.001
        pool = np.clip(np.vstack([best[None], elite.mean(0) + spread * rng.standard_normal((119, 3))]), low, high)
        progress((i + 1) / (rounds + 1), "Trying paths")
    o = _fly(rocket, pad, air, target_r, azimuth, best[None], dt, True)
    return _result(o, rocket, pad, target_r, floor, azimuth, inclination, best, burn_all)


def _search_hop(rocket: Rocket, pad: Pad, air: _Air, target_r: float, azimuth: float, inclination: float, seed: int,
                progress: Callable[[float, str], None]) -> Flight:
    """Burn at a slant, coast to the top of the arc, burn again there."""
    rng = np.random.default_rng(seed)
    low, high = np.array([0.5, -25.0, 0.0]), np.array([80.0, 60.0, 1.0])
    whole = circular_speed(pad.gm, target_r)
    first = rocket.stages[0]
    dt = float(np.clip(1.4 * whole / (first.thrust_vac / rocket.mass) / 160, 1e-4, 2.0))
    burn_all = sum(s.propellant for s in rocket.stages)
    lefts = rocket.ideal_speed()
    table = np.linspace(0, burn_all, 400)
    speeds = lefts - np.array([rocket.left_after(float(u)) for u in table])  # speed given for propellant used

    def score(o: dict[str, Any]) -> np.ndarray:
        vh2 = o["vt"] ** 2 + o["vc"] ** 2
        top = np.sqrt(vh2) * o["r"] / target_r  # speed left at the top of the arc
        cost = (np.interp(o["used"], table, speeds) + np.abs(whole - top)) / whole
        return cost + np.where(o["done"], 0, 100) + np.where(o["crashed"], 500, 0) + np.where(o["vr"] < 0, 50, 0)

    pool = low + (high - low) * rng.random((300, 3))
    best, best_score = pool[0], math.inf
    for i in range(6):
        sc = score(_fly(rocket, pad, air, target_r, azimuth, pool, dt, False, hop=True))
        order = np.argsort(sc)
        if sc[order[0]] < best_score:
            best, best_score = pool[order[0]].copy(), float(sc[order[0]])
        elite = np.vstack([pool[order[:16]], best])
        pool = np.clip(np.vstack([best[None], elite.mean(0) + (elite.std(0) * 1.2 + (high - low) * 0.001) * rng.standard_normal((99, 3))]), low, high)
        progress((i + 1) / 7, "Trying short hops")
    o = _fly(rocket, pad, air, target_r, azimuth, best[None], dt, True, hop=True)
    return _result(o, rocket, pad, target_r, -math.inf, azimuth, inclination, best, burn_all, hop=True)


def _result(o: dict[str, Any], rocket: Rocket, pad: Pad, target_r: float, floor: float, azimuth: float,
            inclination: float, steering: np.ndarray, burn_all: float, hop: bool = False) -> Flight:
    r, vr = float(o["r"][0]), float(o["vr"][0])
    vh = math.hypot(float(o["vt"][0]), float(o["vc"][0]))
    # the finished orbit, in a frame where x is up and y is along the track
    first_orbit = elements_in_plane(pad.gm, r, vr, vh, inclination)
    used = float(o["used"][0])
    left = burn_all - used
    round_off = 0.0
    orbit = first_orbit
    reached = False
    if o["done"][0] and not o["crashed"][0] and (vr >= 0 if hop else first_orbit.periapsis >= floor):
        round_off = abs(circular_speed(pad.gm, target_r) - math.sqrt(max(0.0, pad.gm * (2 / target_r - 1 / first_orbit.a))))
        margin = rocket.left_after(used) - round_off
        reached = margin >= 0
        if reached:
            left = burn_all - rocket.spend(used, round_off)
            orbit = Elements(target_r, 0.0, inclination, 0.0, target_r, target_r, 2 * math.pi * math.sqrt(target_r**3 / pad.gm))
    else:
        need = math.sqrt(max(0.0, 2 * (pad.gm / r - pad.gm / (2 * target_r))))
        margin = -max(1.0, need - math.hypot(vr, vh)) if not o["done"][0] else -max(1.0, abs(vr))
    names = ("t", "height", "track", "up", "along", "across", "air_speed", "mass", "q", "g", "pitch", "stage")
    samples: dict[str, list[float]] = {k: [row[i] for row in o["log"]] for i, k in enumerate(names)}
    end = float(o["t"][0])
    keep = [i for i, t in enumerate(samples["t"]) if t <= end]
    thin = keep[:: max(1, len(keep) // 500)]
    if keep and thin[-1] != keep[-1]:
        thin.append(keep[-1])
    samples = {k: [v[i] for i in thin] for k, v in samples.items()}
    f = Flight(reached, "", samples, orbit, max(0.0, left), margin, float(o["max_q"][0]), float(o["max_g"][0]),
               dict(zip(("gravity", "drag", "steering"), (float(x[0]) for x in o["loss"]), strict=True)), end,
               {"azimuth": math.degrees(azimuth), "tip_over": float(steering[0]), "held_climb": float(steering[1]),
                "level_out_height": (r if hop else float(steering[2])) - (pad.radius - pad.height), "round_off": round_off, "hop": float(hop)})
    f.samples["final"] = [r, vr, vh, float(o["s"][0])]
    f.first_orbit = first_orbit
    return f


def elements_in_plane(gm: float, r: float, vr: float, vh: float, inclination: float) -> Elements:
    energy = (vr**2 + vh**2) / 2 - gm / r
    h2 = (r * vh) ** 2
    e = math.sqrt(max(0.0, 1 + 2 * energy * h2 / gm**2))
    a = -gm / (2 * energy) if energy < 0 else math.inf
    peri = h2 / gm / (1 + e)
    return Elements(a, e, inclination, 0.0, peri, a * (1 + e) if energy < 0 else math.inf,
                    2 * math.pi * math.sqrt(a**3 / gm) if energy < 0 else math.inf)
