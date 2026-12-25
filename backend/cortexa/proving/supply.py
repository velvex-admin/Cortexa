"""Electricity and warmth of a machine: sunlight on its panels, dust, a source that decays, a battery, and a warm inside that must not freeze."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from cortexa.environment.martian import SOL
from cortexa.proving import physics as ph
from cortexa.proving.form import Field, Option
from cortexa.proving.shell import Skin, pass_through
from cortexa.proving.surroundings import Course

BACK = 0.95  # share of the charge that comes back out of a battery
PLUTONIUM = 0.00787  # share of its heat that plutonium-238 loses each year (half-life 87.7 years)
SPECIFIC = 900.0  # J/(kg K), what one kilogram of metal, electronics and cells stores
MOON_DAY = 29.530588 * 86400

MOUNTS = (Option("flat", "Lying flat", "Fixed, facing up."),
          Option("follow", "Turning after the Sun", "Always square to it."),
          Option("upright", "Upright, turning around", "Stands upright and turns with the Sun along the horizon: the choice for the poles of the Moon."))


def mount(group: str, only: tuple[str, tuple[str, ...]] | None = None) -> Field:
    return Field("mount", group, "How the panels stand", options=MOUNTS, start="flat", only=only)


def on_panel(how: str, c: Course) -> np.ndarray:
    """W/m² of sunlight on a panel that its cells can use."""
    height = np.radians(np.clip(c.sun, 0, 90))
    sky = c.spread if c.cells is None else c.spread * c.cells
    level = c.beam * np.sin(height) + sky
    if how == "follow":
        return c.beam + sky * (1 + np.sin(height)) / 2 + c.albedo * level * (1 - np.sin(height)) / 2
    if how == "upright":
        return c.beam * np.cos(height) + 0.5 * sky + 0.5 * c.albedo * level
    return level


def dimmed(rate: float, days: float) -> float:
    """Share of the light that still passes after dust has settled for some days, losing `rate` (a share) each day (Lorenz 2021)."""
    return float(np.exp(-rate * days))


def decayed(power: float, years: float, loss: float) -> float:
    """W of a radioisotope source after some years, `loss` a year (a share)."""
    return power * (1 - loss) ** years


def length(c: Course) -> float:
    """Seconds after which the conditions of a course repeat."""
    return SOL if c.gas == "co2" else MOON_DAY


_KEPT: OrderedDict[tuple[Any, ...], tuple[Course, Any]] = OrderedDict()  # the search asks for the same conditions thousands of times


def _once(key: tuple[Any, ...], c: Course, make: Callable[[], Any]) -> Any:
    """Calculates once for each set of conditions. The conditions are kept with the answer, so that their number stays theirs."""
    if key not in _KEPT:
        answer = make()
        _KEPT[key] = (c, answer)
        while len(_KEPT) > 128:
            _KEPT.popitem(last=False)
    return _KEPT[key][1]


def through_days(c: Course, t: np.ndarray) -> Course:
    """The conditions at any time after the beginning. Conditions held steady stay; a day on Mars or the Moon repeats itself."""
    return _once(("days", id(c), len(t), float(t[0]), float(t[-1])), c, lambda: _through_days(c, t))


def _through_days(c: Course, t: np.ndarray) -> Course:
    if len(c.t) <= 2:
        held = c.at(np.zeros_like(t))
        return replace(held, t=t)
    return replace(c.at(np.minimum(t % length(c), c.t[-1])), t=t)


def outside(c: Course, absorbs: float = 0.3, emits: float = 0.85) -> np.ndarray:
    """K that the outside of an unheated machine takes on."""
    return _once(("outside", id(c), absorbs, emits), c, lambda: _outside(c, absorbs, emits))


def _outside(c: Course, absorbs: float, emits: float) -> np.ndarray:
    thin = Skin(4.0, {"vacuum": 1e-6, "mars": 1e-6, "air": 1e-6}, 1.0, absorbs, emits)
    p = pass_through(thin, c)
    return 0.5 * (p.lit + p.shade)


@dataclass(frozen=True, slots=True)
class Box:
    """The warm inside of a machine. Temperatures in kelvin."""

    mass: float  # kg kept warm
    leak: float  # W/K to the outside
    low: float
    high: float
    heater: float  # W
    own: float = 0.0  # W of heat that needs no electricity
    plate: float = 0.0  # m² of radiator that faces the sky and can be closed
    absorbs: float = 0.2
    emits: float = 0.85


@dataclass(frozen=True, slots=True)
class Run:
    charge: np.ndarray  # Wh
    inside: np.ndarray  # K
    heater: np.ndarray  # W
    empty: float  # hours until the battery is empty; inf if it never is
    short: float  # Wh that were lacking


def run(t: np.ndarray, gain: np.ndarray, use: np.ndarray, capacity: float, box: Box | None, c: Course, warm: np.ndarray | None = None, begin: float | None = None) -> Run:
    """Step by step: what comes in, what is used, what the heater takes. `warm`: W of the use that stays in the box as heat; None: all of it."""
    n, dt = len(t), float(t[1] - t[0])
    charge, inside, heater = [0.0] * n, [float("nan")] * n, [0.0] * n
    have, empty, short = float(capacity), np.inf, 0.0
    gains, uses = gain.tolist(), use.tolist()
    warms = uses if warm is None else warm.tolist()
    if box:
        out = outside(c).tolist()
        level = c.beam * np.sin(np.radians(np.clip(c.sun, 0, 90))) + c.spread
        falls = (box.emits * c.sky + box.absorbs * level).tolist()
        store = max(box.mass, 0.1) * SPECIFIC / dt
        holds = store + box.leak  # W for each degree at the end of the step: this form stays steady for small masses and long steps
        now = begin if begin is not None else min(max(293.0, box.low), box.high)
    for i in range(n):
        h = 0.0
        if box:
            now = (now * store + warms[i] + box.own + box.leak * out[i]) / holds
            if now < box.low:
                h = min(box.heater, (box.low - now) * holds)
                now += h / holds
            elif now > box.high and box.plate:
                can = max(box.plate * (box.emits * ph.SIGMA * now**4 - falls[i]), 0.0)
                now -= min(can, (now - box.high) * holds) / holds
            inside[i] = now
        heater[i] = h
        net = gains[i] - uses[i] - h
        have += net * dt / 3600 * (BACK if net > 0 else 1.0)
        if have < 0:
            short -= have
            if empty == np.inf:
                empty = float(t[i] / 3600)
            have = 0.0
        have = min(have, capacity)
        charge[i] = have
    return Run(np.array(charge), np.array(inside), np.array(heater), empty, short)


def warmth(group: str) -> tuple[Field, ...]:
    """The fields that describe a warm inside."""
    return (
        Field("warm_kg", group, "Mass that is kept warm", "kg", 0.1, 100000, start=40.0, basis="estimate", source="Battery and electronics", about="It stores heat and bridges cold hours."),
        Field("leak_wk", group, "Heat lost for each degree of difference", "W/K", 0.001, 5000, start=1.5, basis="estimate", source="A box of about 2 m² behind thin insulation"),
        Field("low_c", group, "Coldest allowed inside", "°C", -150, 60, start=-20.0, basis="estimate", source="Order of size for lithium-ion cells in use"),
        Field("high_c", group, "Warmest allowed inside", "°C", -50, 200, start=50.0, basis="estimate", source="Order of size for electronics and cells"),
        Field("heater", group, "Electric heater", "W", 0, 100000, start=200.0, basis="estimate", source="Enough for the coldest nights of Mars with this insulation"),
        Field("own_heat", group, "Heat without electricity", "W", 0, 100000, start=0.0, basis="estimate", source="None", optional=True, about="From radioisotope heater units or the waste heat of a radioisotope source."),
        Field("plate", group, "Radiator that can be closed", "m²", 0, 1000, start=0.3, basis="estimate", source="None", optional=True, about="Faces the sky. Open when the inside is too warm."),
    )


def box(v: dict[str, Any], dusty: bool = False) -> Box:
    return Box(v["warm_kg"], v["leak_wk"], v["low_c"] + 273.15, v["high_c"] + 273.15, v["heater"], v.get("own_heat", 0.0), v.get("plate", 0.0), 0.35 if dusty else 0.2)
