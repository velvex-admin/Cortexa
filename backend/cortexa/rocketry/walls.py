"""How strong the wall of a tank is: when it buckles and when it bursts (D-119).

The wall is a skin with a square grid of low ribs on its inside, milled from one plate, in the proportions of the tank that NASA crushed in
February 2009 (test article TA02). Its weight is that of real stages, by which this program weighs every stage. Buckling follows equation 52 of
NASA/SP-8007-2020 for cylinders with ribs in both directions.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import numpy as np

from cortexa.core.cases import Case

GUIDE = "NASA/SP-8007-2020/Rev 2, Buckling of Thin-Walled Circular Cylinders"
TA02 = "NASA/TP-2017-219587, buckling test of the 8-foot orthogrid cylinder TA02"
RIB, GAP = 3.0, 40.0  # height and distance of the ribs, in thicknesses of the skin; the ribs are as thick as the skin
SMEARED = 1 + 2 * RIB / GAP  # weight of skin and ribs against the skin alone
RULE = 0.65  # share of the ideal strength that the guide allows for thrust and weight
RULE_BENT = 0.75  # and for bending
SKIN = 16.9  # kg per m² of tank: what the walls of 24 real stages weigh (rockets.py)
COLUMN = 0.66  # two tanks stand one above the other: the heavier liquid alone, against both as one
THINNEST = 0.0008  # m: thinner plates are not milled
METALS: dict[str, dict[str, float]] = {  # Young's modulus, transverse contraction, strength, density
    "aluminium": {"young": 73.1e9, "poisson": 0.33, "yield": 395e6, "density": 2840},
    "aluminium-lithium": {"young": 75.8e9, "poisson": 0.33, "yield": 500e6, "density": 2700},
    "steel": {"young": 193e9, "poisson": 0.29, "yield": 799e6, "density": 8000},
}
# steel: cold-rolled, as the makers of Starship use it. Its test tank TT1, 9 m wide and 4 mm thick, burst at 7.1 bar: that is 799 MPa in the wall
# aluminium-lithium: modulus and contraction as NASA used them for TA02 (11.0 Msi, 0.33); its yield strength and density are typical values


@lru_cache(maxsize=512)
def ideal(young: float, poisson: float, r: float, length: float, skin: float, rib: float = RIB, gap: float = GAP, thick: float = 1.0) -> float:
    """The load on each metre of the rim at which a perfect cylinder of that kind buckles, N/m. Equation 52 of the guide, over all patterns of waves."""
    e, nu, t = young, poisson, skin
    g = e / (2 * (1 + nu))
    h, w, b = rib * t, thick * t, gap * t
    area, z = w * h, -(t + h) / 2
    own, twist = w * h**3 / 12, h * w**3 / 3
    k, d = e * t / (1 - nu**2), e * t**3 / (12 * (1 - nu**2))
    ex = k + e * area / b
    dx = d + e * (own + area * z * z) / b
    dxy = nu * e * t**3 / (6 * (1 - nu**2)) + e * t**3 / (6 * (1 + nu)) + 2 * g * twist / b
    cx = z * e * area / b
    m = np.arange(1, max(4, int(4 * length / math.sqrt(r * t))) + 1)[:, None]
    n = np.arange(4, max(12, int(2.5 * math.sqrt(r / t))) + 1)[None, :]
    a, c = m * math.pi / length, n / r
    a11, a22 = ex * a**2 + g * t * c**2, ex * c**2 + g * t * a**2
    a33 = dx * a**4 + dxy * a**2 * c**2 + dx * c**4 + ex / r**2 + 2 * cx / r * c**2
    a12, a23, a13 = (nu * k + g * t) * a * c, ex * c / r + cx * c**3, nu * k / r * a + cx * a**3
    det = a11 * a22 - a12**2
    return float(((a33 + a23 * (a13 * a12 - a11 * a23) / det + a13 * (a12 * a23 - a13 * a22) / det) / a**2).min())


def wall(metal: str, margin: float, r: float, length: float, bar: float, density: float) -> dict[str, Any] | None:
    """The wall of one tank. `bar`: what the gas above the propellant presses with, against the outside. None: nothing is known of that material."""
    s = METALS.get(metal)
    if s is None:
        return None
    from_weight = SKIN * margin / 1.4 / 2840 / SMEARED * _lighter(metal)
    head = bar * 1e5 + density * COLUMN * 1.35 * 9.81 * max(length, 0.0)  # full, as it leaves the ground
    needs = head * r * margin / s["yield"]
    skin = max(from_weight, needs, THINNEST)
    return {"skin_mm": round(skin * 1000, 2), "smeared_mm": round(skin * SMEARED * 1000, 2), "by": "pressure" if needs > from_weight else "weight", "bears_n_m": round(ideal(s["young"], s["poisson"], r, max(length, 0.5 * r), round(skin, 5))),
            "bar": round(bar, 2), "r_m": r, "length_m": round(length, 2), "density": density, "metal": metal, "yield_pa": s["yield"], "more_kg": round(max(skin - from_weight, 0.0) * SMEARED * s["density"] * 2 * math.pi * r * length)}


def _lighter(metal: str) -> float:
    """For the same weight another metal gives another thickness: the relative weights are those of the choice of metal in the works."""
    return {"aluminium": 1.0, "aluminium-lithium": 0.86 * 2840 / 2700, "steel": 1.22 * 2840 / 8000}[metal]


@lru_cache(maxsize=1)
def cases() -> list[Case]:
    """The tank that NASA crushed, and the two that SpaceX burst."""
    psi, inch, lbf = 6894.757, 0.0254, 4.448222
    r = 48 * inch
    rim = ideal(11.0e6 * psi, 0.33, r, 78 * inch, 0.1 * inch)
    whole, bent = rim * 2 * math.pi * r, rim * math.pi * r * r
    p, m = 286.2e3 * lbf, 1.5 * (286.2e3 / 726.8e3) * 17.4e6 * lbf * inch  # as it was loaded when it gave way
    steel = METALS["steel"]["yield"]
    return [
        Case("ta02-ideal", "Test tank TA02 of NASA, 2.4 m wide", "Load at which a perfect one buckles, by NASA's finite elements", 669.2e3 * lbf / 1000, whole / 1000, "kN", 150, TA02),
        Case("ta02-real", "Test tank TA02 of NASA, 2.4 m wide", "Load at which it really buckled, pressed and bent at once", 286.2e3 * lbf / 1000, p / 1000 / (p / whole + m / bent), "kN", 130, TA02, "The sum is that of a perfect tank. NASA's guide counts on 65 percent of it, because older tanks bore no more."),
        Case("tt2-burst", "Second test tank of Starship, 9 m wide, 4 mm of steel", "Pressure at which it burst", 8.5, steel * 0.004 / 4.5 / 1e5, "bar", 1.5, "List of Starship vehicles, encyclopedia", "The strength of the steel is that of the first test tank, which burst warm at 7.1 bar. The second was filled with cold nitrogen, which makes the steel stronger; that is not calculated."),
    ]


__all__ = ["GUIDE", "METALS", "RULE", "RULE_BENT", "TA02", "cases", "ideal", "wall"]
