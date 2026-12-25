"""What stages that were really built weigh and do: the measure for what may stand in an open place.

The empty mass comes from the fit of the rocket works to real stages (D-72). Here the same stages say how far real ones lie from it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.gaps.stages import SPACE, Rocket, Stage, every
from cortexa.industry.register import register
from cortexa.rocketry.engines import FUELS
from cortexa.rocketry.rockets import _body

GOOD = ("published", "measured")
USUAL = (0.1, 0.9)  # nine in ten and one in ten of the real ones: what is called usual
EVER = (0.9, 1.1)  # a tenth beyond the lightest and the heaviest that was ever built


def motor(stage: Stage) -> tuple[float, str]:
    """The mass of all engines of a stage, and where the figure is from."""
    e = register().entries.get(stage.engine, {}) if stage.engine else {}
    mass = ((e.get("figures") or {}).get("mass_kg") or {}).get("value")
    if mass:
        return stage.engines * float(mass), f"{e['name']}: {mass:,.0f} kg each"
    thrust = stage.value("thrust_vac_n") or 0.0
    wide = 100.0 if stage.role not in ("booster", "core") else 25.0
    return stage.engines * 1414 * (thrust / stage.engines / 1e6) ** 0.837 * (wide / 40) ** 0.288, "mean of 25 real engines of this thrust"


def body(propellants: str, propellant: Any, width: float, above: Any) -> Any:
    """The empty mass without engines that the fit expects. Works on single figures and on whole columns of them."""
    fuel = FUELS[SPACE[propellants]]
    volume = propellant / fuel.density / 0.96
    return _body(propellant, fuel, 3.0, volume, width / 2, above)


def case(propellant: Any) -> Any:
    """The empty mass that a solid motor is expected to have: a straight line through the real ones in the logarithm."""
    a, b, _ = _solids()
    return np.exp(a + b * np.log(propellant))


@dataclass(frozen=True, slots=True)
class Built:
    """A stage of the register whose empty mass is published, beside what the fit expects of it."""

    rocket: str
    name: str
    stage: Stage
    propellant: float
    dry: float
    expected: float

    @property
    def share(self) -> float:
        return self.dry / self.expected


def carried(rocket: Rocket, i: int, values: dict[int, tuple[float, float]] | None = None) -> float:
    """What stands on a stage: everything above it, and the published payload."""
    if rocket.stages[i].role == "booster":
        return 0.0
    out = (rocket.whole("payload_leo_kg") or 0.0) + (rocket.whole("fairing_mass_kg") or 0.0)
    for k in range(i + 1, len(rocket.stages)):
        s = rocket.stages[k]
        p, d = (values or {}).get(k) or (s.value("propellant_kg") or 0.0, s.value("dry_mass_kg") or 0.0)
        out += (p + d) * s.count
    return out


SMALL = 3000.0  # kg of propellant: below that a stage weighs what its electronics and tanks for steering weigh, and no fit holds


@lru_cache(maxsize=1)
def built() -> tuple[Built, ...]:
    out: list[Built] = []
    for r in every():
        for i, s in enumerate(r.stages):
            p, d = s.value("propellant_kg"), s.value("dry_mass_kg")
            if p is None or d is None or s.basis("dry_mass_kg") not in GOOD or (p < SMALL and not s.solid) or any((b.propellant, b.dry) == (p, d) for b in out):
                continue  # the same stage under two rockets counts once
            if s.solid:
                a, b, _ = _solids()
                expected = math.exp(a + b * math.log(p))
            else:
                expected = float(body(s.propellants, p, s.value("diameter_m") or r.whole("diameter_m") or 3.0, carried(r, i))) + motor(s)[0]
            out.append(Built(r.id, s.name, s, p, d, expected))
    return tuple(out)


@lru_cache(maxsize=1)
def _solids() -> tuple[float, float, tuple[float, ...]]:
    rows = {(s.value("propellant_kg"), s.value("dry_mass_kg")) for r in every() for s in r.stages if s.solid and s.value("dry_mass_kg") and s.value("propellant_kg") and s.basis("dry_mass_kg") in GOOD}
    x, y = np.log([p for p, _ in rows]), np.log([d for _, d in rows])  # type: ignore[arg-type]
    b, a = np.polyfit(x, y, 1)
    return float(a), float(b), tuple(float(v) for v in np.exp(y - a - b * x))


@lru_cache(maxsize=2)
def spread(solid: bool) -> tuple[float, float, float, float]:
    """How far real stages lie from what is expected of them: lightest, usual from, usual to, heaviest, as shares of it."""
    x = np.array([b.share for b in built() if b.stage.solid == solid])
    low, high = np.quantile(x, USUAL)
    return float(x.min()) * EVER[0], float(low), float(high), float(x.max()) * EVER[1]


@lru_cache(maxsize=32)
def impulse(propellants: str, space: bool) -> tuple[float, float]:
    """The specific impulse in vacuum of real engines with these propellants: made for the ground, or for space."""
    names = {s.engine for r in every() for s in r.stages if s.propellants == propellants and s.engine}
    x = []
    for r in every():
        for s in r.stages:
            v = s.value("isp_vac_s")
            if v and s.propellants == propellants and s.basis("isp_vac_s") in GOOD and (s.role not in ("booster", "core")) == space:
                x.append(v)
    for n in names:
        f = register().get(n)["figures"]
        v = (f.get("isp_vac_s") or {}).get("value")
        if v and (("thrust_sl_n" not in f) == space):
            x.append(v)
    if len(x) < 2:  # propane, small storable engines: nothing in the register; the range of kerosene or of storable engines stands in
        return {"other": (290.0, 345.0) if space else (285.0, 312.0), "nto/mmh": (300.0, 325.0), "solid": (265.0, 303.0), "monopropellant": (215.0, 240.0)}.get(propellants, (300.0, 350.0))
    return min(x), max(x)
