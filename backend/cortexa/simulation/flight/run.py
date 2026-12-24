"""Turns a request ("launch this from there") into a finished, recorded flight."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import replace
from typing import Any

import numpy as np

from cortexa.astro.service import Astronomy
from cortexa.core import geo
from cortexa.core.errors import CortexaError, NoData
from cortexa.simulation.flight import ascent, orbits
from cortexa.simulation.flight.ascent import Pad, Rocket

Progress = Callable[[float, str], None]
DAY = 86400.0
# lowest height at which a rocket may level out, and a sensible low orbit (metres)
LOW = {"earth": (110e3, 200e3), "mars": (90e3, 250e3), "venus": (150e3, 250e3), "titan": (700e3, 1000e3)}


def low_orbit(body: str, radius: float) -> tuple[float, float]:
    if body in LOW:
        return LOW[body]
    # airless: clear the hills, scaled for very small worlds
    return min(15e3, radius * 0.02), min(60e3, radius * 0.08)


def fly(inputs: dict[str, Any], progress: Progress) -> dict[str, Any]:
    """Launch to orbit. Everything needed is in `inputs`, so the same inputs give the same flight."""
    b = inputs["body"]
    a, c, gm, spin = b["equatorial_radius"], b["polar_radius"], b["gm"], b["spin_rate"]
    site, rocket = inputs["site"], Rocket.from_facts(inputs["vehicle"], inputs.get("payload_kg"))
    here = geo.place(b["id"], a, c, site["latitude"], site["longitude"], site["elevation"])
    r0 = float(np.linalg.norm(here))
    centric = math.degrees(math.asin(here[2] / r0))
    ground = abs(spin) * math.hypot(here[0], here[1])
    low, usual = low_orbit(b["id"], a)
    altitude = float(inputs.get("altitude_m") or usual)
    if altitude < low:
        raise CortexaError(f"The lowest orbit that lasts here is about {low / 1000:.0f} km up.")
    pad = Pad(b["id"], gm, r0, centric, ground, site["elevation"])
    parts = inputs["vehicle"]["stages"]
    mishap = inputs.get("mishap")
    flown, note = _hurt(rocket, parts, mishap) if mishap and mishap["kind"] == "engine_out" else (rocket, None)
    # heights are counted from the reference surface under the pad
    f = ascent.launch(flown, pad, altitude=altitude, inclination=inputs.get("inclination_deg"), level_out=low,
                      progress=progress)
    out: dict[str, Any] = {
        "reached": f.reached, "impossible": f.impossible, "altitude_m": altitude,
        "ideal_speed": rocket.ideal_speed(), "liftoff_mass": rocket.mass, "ground_speed": ground,
        "thrust_to_weight": (rocket.stages[0].thrust_vac - ascent.atmosphere.air(b["id"], site["elevation"]).pressure
                             * rocket.stages[0].exit_area) / (rocket.mass * gm / r0**2),
    }
    if f.impossible:
        return out
    if mishap and mishap["kind"] != "engine_out":
        note = _end(f, flown, parts, mishap, pad, gm, altitude)
        out["reached"] = False
    if note:
        out["mishap"] = note
    f.samples["stage"] = [flown.stages[int(i)].part for i in f.samples["stage"]]
    out |= {"gave_up": f.gave_up, "margin": f.margin, "propellant_left": f.left_over, "max_q": f.max_q, "max_g": f.max_g, "losses": f.losses,
            "duration": f.duration, "steering": f.steering}
    ref = r0 - site["elevation"]
    if f.orbit:
        o = f.orbit if f.reached else (f.first_orbit or f.orbit)
        out["orbit"] = {"periapsis_m": o.periapsis - ref, "apoapsis_m": o.apoapsis - ref if math.isfinite(o.apoapsis) else None,
                        "inclination_deg": o.inclination, "period_s": o.period if math.isfinite(o.period) else None}
    out["series"] = {k: [round(x, 3) for x in f.samples[k]] for k in ("t", "height", "air_speed", "q", "g", "pitch", "mass", "stage")}
    s = f.samples
    out["series"]["speed"] = [round(math.sqrt(u * u + v * v + w * w), 2)
                              for u, v, w in zip(s["up"], s["along"], s["across"], strict=True)]
    out |= _paths(f, inputs, here, centric, ref)
    return out


# -- when something goes wrong (D-73) ----------------------------------------------------------------------------------

def _hurt(rocket: Rocket, parts: list[dict[str, Any]], mishap: dict[str, Any]) -> tuple[Rocket, dict[str, Any]]:
    """The same rocket, one of whose stages loses an engine part of the way through its burn."""
    i = int(mishap["stage"])
    s, n = rocket.stages[i], max(1, int(parts[i].get("engines", 1)))
    burnt = s.propellant * float(mishap["share"])
    before = replace(s, propellant=burnt, dry=0.0, pause=0.0)
    if n == 1:  # nothing left to push: the rest of the propellant is dead weight, and goes with the stage
        stages = [replace(s, propellant=burnt, dry=s.dry + s.propellant - burnt)]
    else:
        left = (n - 1) / n
        stages = [before, replace(s, propellant=s.propellant - burnt, thrust_vac=s.thrust_vac * left, thrust_sea=s.thrust_sea * left)]
    t = sum(x.burn + x.pause for x in rocket.stages[:i]) + s.burn * float(mishap["share"])
    whole = replace(rocket, stages=(*rocket.stages[:i], *stages, *rocket.stages[i + 1:]))
    return whole, {"kind": "engine_out", "t": t, "stage": i, "left": n - 1}


def _end(f: ascent.Flight, rocket: Rocket, parts: list[dict[str, Any]], mishap: dict[str, Any], pad: Pad, gm: float, altitude: float) -> dict[str, Any]:
    """The flight as planned, but only up to the moment at which the rocket is lost."""
    s, i = f.samples, int(mishap["stage"])
    if mishap["kind"] == "breakup":  # where the air pushes hardest, or without air where the engines do
        load = s["q"] if max(s["q"]) > 100 else s["g"]
        t = s["t"][int(np.argmax(load))]
    else:
        t = sum(x.burn + x.pause for x in rocket.stages[:i]) + rocket.stages[i].burn * float(mishap["share"])
    t = min(max(t, 1.0), s["t"][-1])
    n = max(2, sum(x <= t for x in s["t"]))
    for k in ("t", "height", "track", "up", "along", "across", "air_speed", "mass", "q", "g", "pitch", "stage"):
        s[k] = s[k][:n]
    r = s["height"][-1] + pad.radius - pad.height
    vh = math.hypot(s["along"][-1], s["across"][-1])
    s["final"] = [r, s["up"][-1], vh, s["track"][-1]]
    f.first_orbit = f.orbit = ascent.elements_in_plane(gm, r, s["up"][-1], vh, f.orbit.inclination if f.orbit else 0.0)
    target = pad.radius - pad.height + altitude
    f.reached, f.gave_up, f.duration = False, False, s["t"][-1]
    f.margin = -max(1.0, orbits.circular_speed(gm, target) - vh)
    return {"kind": mishap["kind"], "t": s["t"][-1], "stage": int(s["stage"][-1]), "left": 0}


def _nose_off(f: ascent.Flight, body: str) -> float | None:
    """When the air has become so thin that the nose cone is no longer needed: less heating than strong sunlight."""
    s = f.samples
    for t, h, v in zip(s["t"], s["height"], s["air_speed"], strict=True):
        if t > 20 and 0.5 * ascent.atmosphere.air(body, h).density * v**3 < 1135:
            return t
    return None


def _paths(f: ascent.Flight, inputs: dict[str, Any], here: np.ndarray, centric: float, ref: float) -> dict[str, Any]:
    """The flight as points in space: once fixed to the turning ground, once fixed to the stars."""
    turn = np.array(inputs["rotation"])  # body-fixed to J2000 at liftoff
    spin = inputs["body"]["spin_rate"]
    u0 = here / np.linalg.norm(here)
    pole = np.array([0.0, 0.0, 1.0 if spin >= 0 else -1.0])
    east = np.cross(pole, u0)
    east = east / np.linalg.norm(east) if np.linalg.norm(east) > 1e-9 else np.array([1.0, 0, 0])
    north = np.cross(u0, east) * (1 if spin >= 0 else 1)
    az = math.radians(f.steering["azimuth"])
    d0 = east * math.sin(az) + north * math.cos(az)
    t, track = np.array(f.samples["t"]), np.array(f.samples["track"])
    r = np.array(f.samples["height"]) + ref
    space = (np.cos(track)[:, None] * u0 + np.sin(track)[:, None] * d0) * r[:, None]
    angle = -spin * t
    fixed = np.stack([space[:, 0] * np.cos(angle) - space[:, 1] * np.sin(angle),
                      space[:, 0] * np.sin(angle) + space[:, 1] * np.cos(angle), space[:, 2]], -1)
    out: dict[str, Any] = {"path_fixed": np.round(fixed, 1).tolist(), "path_inertial": np.round(space @ turn.T, 1).tolist()}
    out["nose_off_s"] = _nose_off(f, inputs["body"]["id"]) if inputs["vehicle"].get("nose_from_m") else None
    out["dropped"] = _dropped(f, inputs, u0, d0, ref, out["nose_off_s"])
    final_r, vr, vh, theta = f.samples["final"]
    out_dir = math.cos(theta) * u0 + math.sin(theta) * d0
    fwd = -math.sin(theta) * u0 + math.cos(theta) * d0
    pos, vel = turn @ (out_dir * final_r), turn @ (out_dir * vr + fwd * vh)
    gm = inputs["body"]["gm"]
    if f.reached and f.first_orbit:
        half = _to_the_top(gm, f.first_orbit.a, f.first_orbit.e, final_r, vr)
        coast = np.linspace(0, half, 60)
        climb = orbits.kepler(gm, pos, vel, coast)
        n = np.cross(pos, vel)
        end = climb[-1]
        ahead = np.cross(n, end)
        ahead /= np.linalg.norm(ahead)
        v2 = ahead * orbits.circular_speed(gm, float(np.linalg.norm(end)))
        period = 2 * math.pi * math.sqrt(float(np.linalg.norm(end)) ** 3 / gm)
        ring = orbits.kepler(gm, end, v2, np.linspace(0, period, 121)[:-1])
        out |= {"coast": np.round(climb, 1).tolist(), "coast_seconds": half, "orbit_path": np.round(ring, 1).tolist(),
                "orbit_seconds": period}
    elif f.first_orbit and f.first_orbit.apoapsis < 50 * ref:
        # show where it falls back
        times = np.linspace(0, f.first_orbit.period, 400)
        fall = orbits.kepler(gm, pos, vel, times)
        under = np.linalg.norm(fall, axis=1) < ref
        stop = int(np.argmax(under)) if under.any() else len(fall)
        out |= {"coast": np.round(fall[:stop + 1], 1).tolist(), "coast_seconds": float(times[min(stop, 399)]), "falls_back": bool(under.any())}
    return out


def _dropped(f: ascent.Flight, inputs: dict[str, Any], u0: np.ndarray, d0: np.ndarray, ref: float, nose_off: float | None) -> list[dict[str, Any]]:
    """Where each spent stage goes once it is let go: a tumbling body with drag, until it comes down."""
    parts, s = inputs["vehicle"]["stages"], f.samples
    body, spin = inputs["body"], inputs["body"]["spin_rate"]
    air = ascent._Air(body["id"])
    ground = inputs["site"]["elevation"]
    out = []
    wide = inputs["vehicle"]["diameter_m"]
    for i in range(1, len(s["t"])):
        nose = nose_off is not None and s["t"][i - 1] < nose_off <= s["t"][i]
        if s["stage"][i] == s["stage"][i - 1] and not nose:
            continue
        k: int | str = "nose" if nose else int(s["stage"][i - 1])
        if nose:
            area, mass = wide * wide * 1.6, 14.0 * 6 * wide * wide  # a light shell
        else:
            p = parts[int(k)]
            many = p.get("each", 1)
            area = 1.1 * wide**2 * 2.0 / max(1, many) ** 0.5  # falls sideways as often as not
            mass = max(p["dry_kg"] / many, 1.0)
        r, th, vr = s["height"][i] + ref, s["track"][i], s["up"][i]
        vh = math.hypot(s["along"][i], s["across"][i])
        t0, t, times, points = s["t"][i], 0.0, [], []
        with_air = abs(spin) * math.cos(math.radians(inputs["site"]["latitude"]))
        landed = False
        while t < 1500:
            angle = -spin * (t0 + t)
            q = (math.cos(th) * u0 + math.sin(th) * d0) * r
            points.append([q[0] * math.cos(angle) - q[1] * math.sin(angle), q[0] * math.sin(angle) + q[1] * math.cos(angle), q[2]])
            times.append(t)
            if landed:
                break
            far = min(4.0, 1.0 + t / 60)  # seconds until the next point
            steps = max(2, math.ceil(far / 0.5))
            for _ in range(steps):
                dt = far / steps
                rho = float(air.at(np.array([r - ref]))[0][0])
                wh = vh - with_air * r * (s["along"][i] / vh if vh > 1 else 1.0)
                v = math.hypot(vr, wh)
                b = min(0.5 * rho * v * area / mass, 0.9 / dt)
                vr += (-body["gm"] / r**2 + vh * vh / r - b * vr) * dt
                vh += (-vr * vh / r - b * wh) * dt
                r += vr * dt
                th += vh / r * dt
                t += dt
                if r - ref <= ground:
                    r, landed = ref + ground, True
                    break
        out.append({"part": k, "t0": t0, "t": np.round(times, 2).tolist(), "path_fixed": np.round(points, 1).tolist(), "lands": landed})
    return out


def _to_the_top(gm: float, a: float, e: float, r: float, vr: float) -> float:
    """Seconds from here to the highest point of the orbit."""
    pace = math.sqrt(a**3 / gm)
    if e < 1e-6:
        return math.pi * pace
    ea = math.acos(max(-1.0, min(1.0, (1 - r / a) / e)))
    if vr < 0:
        ea = 2 * math.pi - ea
    return ((math.pi - (ea - e * math.sin(ea))) % (2 * math.pi)) * pace


# -- journeys between worlds ----------------------------------------------------------

def journey(inputs: dict[str, Any], astro: Astronomy, progress: Progress) -> dict[str, Any]:
    """Cheapest departure within a window, from a low orbit around one world to a low orbit around another."""
    a, b = astro.body(inputs["origin"]), astro.body(inputs["target"])
    if a.id == b.id:
        raise CortexaError("Choose two different worlds.")
    if b.parent == a.id or a.parent == b.id:
        return _to_moon(inputs, astro, progress)
    if a.parent != b.parent or a.parent is None:
        raise CortexaError("Cortexa can plan trips between planets, and between a planet and its own moons.")
    return _between(inputs, astro, progress)


def _depth(astro: Astronomy, id: str) -> tuple[dict[str, Any], float]:
    c = astro.constants(id)
    return c, c["equatorial_radius"] + low_orbit(id, c["equatorial_radius"])[1]


def _between(inputs: dict[str, Any], astro: Astronomy, progress: Progress) -> dict[str, Any]:
    a, b = astro.body(inputs["origin"]), astro.body(inputs["target"])
    centre = a.parent or "sun"
    gm = astro.constants(centre)["gm"]
    ca, ra = _depth(astro, a.id)
    cb, rb = _depth(astro, b.id)
    start = float(inputs["earliest_et"])
    synodic = 1 / abs(1 / a.period - 1 / b.period)
    span = float(inputs.get("span_s") or min(synodic * 1.05, 6 * 365.25 * DAY))
    half = math.pi * math.sqrt(((a.orbit + b.orbit) / 2) ** 3 / gm)
    nd, nt = 180, 110
    # the slow way to the outer planets would arrive after the positions run out: look only as far as they reach
    known = min(astro.known_until(a.id), astro.known_until(b.id)) - DAY
    span = min(span, known - start - half * 0.45)
    if span <= 0:
        raise NoData("The positions of these worlds are not known that far ahead.")
    leave = start + np.linspace(0, span, nd)
    fly_for = half * np.linspace(0.45, 1.75, nt)
    progress(0.05, "Reading the positions of both worlds")
    try:
        pa = np.array([astro.state(a.id, float(t), centre) for t in leave])
        grid = np.linspace(leave[0] + fly_for[0], min(leave[-1] + fly_for[-1], known), 500)
        from scipy.interpolate import CubicHermiteSpline

        states = np.array([astro.state(b.id, float(t), centre) for t in grid])
        spline = CubicHermiteSpline(grid, states[:, :3], states[:, 3:])
    except NoData as e:
        raise NoData("The positions of these worlds are not known that far ahead.") from e
    arrive = leave[:, None] + fly_for[None, :]
    too_late = arrive > known
    pb, vb = spline(np.minimum(arrive, known)), spline(np.minimum(arrive, known), 1)
    progress(0.3, "Trying departure dates")
    r1 = np.repeat(pa[:, None, :3], nt, 1).reshape(-1, 3)
    va = np.repeat(pa[:, None, 3:], nt, 1).reshape(-1, 3)
    v1, v2 = orbits.lambert(gm, r1, pb.reshape(-1, 3), np.tile(fly_for, nd))
    out_speed = np.linalg.norm(v1 - va, axis=1)
    in_speed = np.linalg.norm(v2 - vb.reshape(-1, 3), axis=1)
    first = orbits.burn_from_parking(ca["gm"], ra, out_speed)
    second = orbits.burn_from_parking(cb["gm"], rb, in_speed)
    total = np.where(np.isfinite(first + second), first + second, np.inf).reshape(nd, nt)
    total[too_late] = np.inf
    if not np.isfinite(total).any():
        raise CortexaError("No path was found in that span of time.")
    i, j = np.unravel_index(int(np.argmin(total)), total.shape)
    progress(0.8, "Refining the best one")
    best = None
    t0, tf, sd, st = leave[i], fly_for[j], span / nd, half * 1.3 / nt
    for _ in range(5):
        dd = np.clip(t0 + np.linspace(-1, 1, 9) * sd, start, None)
        ff = np.maximum(tf + np.linspace(-1, 1, 9) * st, half * 0.2)
        for d in dd:
            ff = np.minimum(ff, known - d)
            sa = astro.state(a.id, float(d), centre)
            sb = np.array([astro.state(b.id, float(d + x), centre) for x in ff])
            w1, w2 = orbits.lambert(gm, np.repeat(sa[None, :3], 9, 0), sb[:, :3], ff)
            o, n = np.linalg.norm(w1 - sa[3:], axis=1), np.linalg.norm(w2 - sb[:, 3:], axis=1)
            tt = orbits.burn_from_parking(ca["gm"], ra, o) + orbits.burn_from_parking(cb["gm"], rb, n)
            tt = np.where(np.isfinite(tt), tt, np.inf)
            k = int(np.argmin(tt))
            if best is None or tt[k] < best[0]:
                best = (float(tt[k]), float(d), float(ff[k]), sa, w1[k], float(o[k]), float(n[k]))
        assert best
        t0, tf, sd, st = best[1], best[2], sd / 3, st / 3
    assert best
    _, d, f, sa, w1, o, n = best
    times = np.linspace(0, f, 200)
    path = orbits.kepler(gm, sa[:3], w1, times)
    cap = float(np.nanmin(total)) * 2.2
    coarse = total[::3, ::2]
    return {
        "origin": a.id, "target": b.id, "centre": centre, "depart_et": d, "arrive_et": d + f, "flight_s": f,
        "first_burn": float(orbits.burn_from_parking(ca["gm"], ra, o)),
        "second_burn": float(orbits.burn_from_parking(cb["gm"], rb, n)), "leave_speed": o, "arrive_speed": n,
        "path": np.round(path, 0).tolist(), "path_times": (d + times).tolist(), "parking_m": [ra, rb],
        "chart": {"depart_et": leave[::3].tolist(), "flight_s": fly_for[::2].tolist(),
                  "cost": np.round(np.minimum(np.nan_to_num(coarse, posinf=cap), cap), 0).tolist()},
    }


def _to_moon(inputs: dict[str, Any], astro: Astronomy, progress: Progress) -> dict[str, Any]:
    """Between a planet and one of its moons: a long ellipse whose low end is the planet's parking orbit."""
    a, b = astro.body(inputs["origin"]), astro.body(inputs["target"])
    planet, moon = (a, b) if b.parent == a.id else (b, a)
    cp, rp = _depth(astro, planet.id)
    cm, rm = _depth(astro, moon.id)
    gm, start = cp["gm"], float(inputs["earliest_et"])
    outward = planet.id == a.id
    straight = math.pi * math.sqrt(((rp + moon.orbit) / 2) ** 3 / gm)
    v_park = orbits.circular_speed(gm, rp)
    best = None
    span = min(moon.period, 40 * DAY)
    for k, leave in enumerate(start + np.linspace(0, span, 60)):
        progress(k / 60, "Trying departure times")
        for share in np.linspace(0.62, 1.0, 14):
            f = straight * share
            if outward:
                m = astro.state(moon.id, float(leave + f), planet.id)
            else:  # the way back is the way there with time running backwards, from where the moon is on leaving
                m = np.array(astro.state(moon.id, float(leave), planet.id))
                m[3:] *= -1
            dist = float(np.linalg.norm(m[:3]))
            sol = _reach(gm, rp, dist, f)
            if sol is None:
                continue
            vp, angle = sol
            h = np.cross(m[:3], m[3:])
            n = h / np.linalg.norm(h)
            tip = m[:3] / dist
            side = np.cross(n, tip)
            start_dir = math.cos(angle) * tip - math.sin(angle) * side
            ahead = np.cross(n, start_dir)
            r1, v1 = start_dir * rp, ahead * vp
            vt = rp * vp / dist
            vr = math.sqrt(max(0.0, vp**2 - 2 * gm / rp + 2 * gm / dist - vt**2))
            v2 = tip * vr + side * vt
            inf = float(np.linalg.norm(v2 - m[3:]))
            one, two = vp - v_park, float(orbits.burn_from_parking(cm["gm"], rm, inf))
            if best is None or one + two < best[0]:
                best = (one + two, float(leave), f, r1, v1, one, two, inf)
    if best is None:
        raise CortexaError("No path was found.")
    _, leave, f, r1, v1, one, two, inf = best
    times = np.linspace(0, f, 200)
    path = orbits.kepler(gm, r1, v1, times)
    if not outward:
        path, one, two = path[::-1], two, one
    return {
        "origin": a.id, "target": b.id, "centre": planet.id, "depart_et": leave, "arrive_et": leave + f, "flight_s": f,
        "first_burn": one, "second_burn": two, "leave_speed": 0.0, "arrive_speed": inf,
        "path": np.round(path, 0).tolist(), "path_times": (leave + times).tolist(),
        "parking_m": [rp, rm] if outward else [rm, rp], "chart": None,
    }


def _reach(gm: float, r1: float, r2: float, time: float) -> tuple[float, float] | None:
    """Speed at the low point r1 needed to be at distance r2 after `time`, and the angle travelled."""

    def flight(v: float) -> tuple[float, float]:
        energy = v * v / 2 - gm / r1
        h = r1 * v
        e = h * h / gm / r1 - 1
        cosine = (h * h / gm / r2 - 1) / e
        if cosine < -1:
            return math.inf, math.pi
        angle = math.acos(min(1, cosine))
        if e < 1 - 1e-9:
            a = -gm / (2 * energy)
            ea = 2 * math.atan(math.sqrt((1 - e) / (1 + e)) * math.tan(angle / 2))
            return (ea - e * math.sin(ea)) * math.sqrt(a**3 / gm), angle
        if e > 1 + 1e-9:
            a = gm / (2 * energy)
            f = 2 * math.atanh(min(1 - 1e-15, math.sqrt((e - 1) / (e + 1)) * math.tan(angle / 2)))
            return (e * math.sinh(f) - f) * math.sqrt(a**3 / gm), angle
        d = math.tan(angle / 2)
        return (d + d**3 / 3) * h**3 / gm**2 / 2, angle

    low = math.sqrt(2 * gm * (1 / r1 - 1 / (r1 + r2))) * (1 + 1e-9)
    high = math.sqrt(2 * gm / r1) * 1.6
    if flight(low)[0] < time:
        return None
    for _ in range(70):
        mid = (low + high) / 2
        low, high = (mid, high) if flight(mid)[0] > time else (low, mid)
    return high, flight(high)[1]
