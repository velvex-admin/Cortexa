"""The way that a lander or a ship has to fly, leg by leg: how much speed each leg asks for, and what the parts have left afterwards.

The speeds are those of the flight core itself (D-83), flown once for many engines and written down here. What decides them is the push
against the weight; the specific impulse matters little. Real flights beside them: Nova-C braked at the Moon with 800 m/s (here 801 and
42 for rounding off), Apollo 11 landed with 2,065 m/s after its orbit was lowered (here 2,017 for its engine), and left the Moon with 1,836.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from cortexa.flight.ascent import SHAPE
from cortexa.flight.gravity import field as field_of
from cortexa.flight.vehicle import G0

GRAVITY = {w: field_of(w).gm / SHAPE[w][0] ** 2 for w in ("earth", "moon", "mars")}
Table = tuple[tuple[float, float], ...]  # push against weight at the start of the leg, speed in m/s
LAND: dict[float, Table] = {  # from 15 km to the ground, by specific impulse
    230.0: ((0.95, 2388.8), (1.0, 2323.9), (1.1, 2227.3), (1.2, 2158.7), (1.3, 2107.6), (1.5, 2058.1), (1.8, 2039.7), (2.2, 2025.6), (2.8, 2015.2), (3.6, 2010.8), (5.0, 2010.0)),
    310.0: ((0.95, 2674.3), (1.0, 2553.3), (1.1, 2390.7), (1.2, 2284.7), (1.3, 2209.5), (1.5, 2109.5), (1.8, 2046.5), (2.2, 2029.9), (2.8, 2017.3), (3.6, 2011.3), (5.0, 2010.4)),
    450.0: ((0.95, 2950.0), (1.0, 2840.0), (1.1, 2654.3), (1.2, 2467.0), (1.3, 2347.8), (1.5, 2201.6), (1.8, 2082.9), (2.2, 2034.9), (2.8, 2020.0), (3.6, 2012.1), (5.0, 2010.4)),
}
RISE: Table = ((1.3, 2015.8), (1.6, 1911.5), (2.0, 1853.5), (2.7, 1818.2), (4.0, 1809.0))  # from the ground of the Moon into 100 km
LEAVE: Table = ((0.1, 3460.0), (0.2, 3230.0), (0.4, 3155.0), (0.8, 3135.0))  # from 200 km over the Earth towards the Moon, by weight on the Earth
MARS: Table = ((1.3, 1.777), (1.6, 1.110), (2.0, 1.018), (2.6, 1.0), (5.0, 1.0))  # how much more a weak engine needs than a strong one
FALL = (103.6, 1.463)  # a strong engine under the parachute: so much, and so much for each m/s that the fall to the ground would reach; right to 2 % from 600 m to 2.2 km
STOP, LOWER, HOME, VISIT, DOWN = 843.0, 19.0, 986.0, 117.0, 110.0  # braking into 100 km, lowering to 15 km, leaving for the Earth, up to a station, out of its orbit
SHED = 0.328  # share of the entry mass that heat shield, back shell and parachute take with them before the engines of a Mars lander begin (Perseverance)
WEAK = {"land": 1.45, "rise": 1.2, "mars": 1.25}  # below that push against the weight near the ground, or at lift-off, it cannot be done

LEGS = {
    "leave": "Leaving low Earth orbit for the Moon", "stop": "Braking into orbit around the Moon", "land": "Landing on the Moon", "rise": "From the Moon back into orbit", "home": "Leaving the Moon for the Earth",
    "visit": "Up to the station and docking", "down": "Leaving orbit to return", "mars": "The last part to the ground of Mars, from under the parachute",
}


@dataclass(slots=True)
class Stack:
    """Variants of a craft: a row for each part from the lowest up, a column for each variant."""

    dry: np.ndarray
    propellant: np.ndarray
    thrust: np.ndarray
    isp: np.ndarray
    load: float = 0.0

    @property
    def mass(self) -> np.ndarray:
        return self.dry.sum(0) + self.propellant.sum(0) + self.load


@dataclass(slots=True)
class Flown:
    """What came of the way."""

    short: np.ndarray  # m/s that are lacking in the end
    asked: np.ndarray  # m/s that each part has to give
    spare: np.ndarray  # m/s that each part could still give after its last leg
    push: list[tuple[str, int, np.ndarray]] = field(default_factory=list)  # leg, part, push against the weight where it is hardest
    legs: list[tuple[str, np.ndarray]] = field(default_factory=list)  # leg and speed asked for


def by_push(table: Table, push: np.ndarray) -> np.ndarray:
    x, y = np.log([a for a, _ in table]), [b for _, b in table]
    return np.interp(np.log(np.maximum(push, 1e-6)), x, y)


def speed(leg: dict[str, Any], push: np.ndarray, isp: np.ndarray) -> np.ndarray:
    """m/s that a leg asks for. `push`: thrust against the weight in the gravity of the world where it is flown."""
    do = leg["do"]
    if do == "land":
        rows = np.array([by_push(t, push) for t in LAND.values()])
        at = np.interp(isp, list(LAND), np.arange(len(LAND)))
        low = np.clip(np.floor(at).astype(int), 0, len(LAND) - 2)
        part, column = at - low, np.arange(len(push))
        return LOWER + rows[low, column] * (1 - part) + rows[low + 1, column] * part
    if do == "mars":
        fall = math.sqrt(float(leg.get("fast_ms", 85.0)) ** 2 + 2 * GRAVITY["mars"] * float(leg.get("high_m", 2200.0)))
        return (FALL[0] + FALL[1] * fall) * by_push(MARS, push)
    if do in ("rise", "leave"):
        return by_push({"rise": RISE, "leave": LEAVE}[do], push)
    return np.full(len(push), {"stop": STOP, "home": HOME, "visit": VISIT, "down": DOWN}[do])


def march(x: Stack, legs: list[dict[str, Any]], *, all_: bool = False) -> Flown:
    """Leg after leg. A leg names the parts that push, one after the other; an empty one is left behind when the next takes over.
    `all_`: also the legs of which nobody has said whether the craft or its rocket flies them."""
    parts, n = x.dry.shape
    fuel, there = x.propellant.copy(), np.ones((parts, n), bool)
    load = np.full(n, x.load)
    out = Flown(np.zeros(n), np.zeros((parts, n)), np.full((parts, n), np.nan))
    with np.errstate(all="ignore"):
        for leg in legs:
            if leg.get("maybe") and not all_:
                continue
            do, by = leg["do"], leg["by"]
            for i in leg.get("before") or []:
                there[i] = False
            shed = SHED if do == "mars" else 0.0  # heat shield, back shell and parachute are gone when the engines begin
            along = float(leg.get("with_kg") or 0.0)
            g = G0 if do in ("leave", "visit", "down") else GRAVITY["mars" if do == "mars" else "moon"]

            gone = shed * (((x.dry + fuel) * there).sum(0) + load)

            def mass(along: float = along, load: np.ndarray = load, gone: np.ndarray = gone) -> np.ndarray:
                return ((x.dry + fuel) * there).sum(0) + load + along - gone
            m = mass()
            need = speed(leg, x.thrust[by[0]] / (m * g), x.isp[by[0]])
            out.legs.append((do, need.copy()))
            if do in ("rise", "mars"):
                out.push.append((do, by[0], x.thrust[by[0]] / (m * g)))
            for k, i in enumerate(by):
                m, v = mass(), x.isp[i] * G0
                can = v * np.log(m / np.maximum(m - fuel[i], 1e-9))
                take = np.minimum(can, need)
                fuel[i] -= m * (1 - np.exp(-take / v))
                need = need - take
                out.asked[i] += take
                rest = need > 0.5
                if k + 1 < len(by):
                    there[i] &= ~rest
            out.short += need
            last = by[-1]
            if do == "land":
                out.push.append((do, last, x.thrust[last] / (mass() * g)))
            m = mass()
            for i in by:
                out.spare[i] = np.where(there[i], x.isp[i] * G0 * np.log(m / np.maximum(m - fuel[i], 1e-9)), 0.0)
            for i in leg.get("drop") or []:
                there[i] = False
            if leg.get("unload"):
                load = np.zeros(n)
    return out
