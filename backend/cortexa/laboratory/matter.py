"""Substances and what turns into what. An equation counts only when every atom is still there afterwards (D-126)."""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from cortexa.core.errors import CortexaError

GAS = 8.314462618
NIST = "NIST Chemistry WebBook and JANAF tables, values at 298 K"


@dataclass(frozen=True, slots=True)
class Substance:
    id: str
    name: str
    grams: float  # for each mole
    forms: float  # kJ/mol, enthalpy of formation
    warms: tuple[float, float, float, float] = (0, 0, 0, 0)  # kJ/(kg K) of the gas at 300, 1000, 2000 and 3000 K; nought: not used as a gas


# Textbook values, entered by hand and checked by the comparisons of this package
SUBSTANCES = {s.id: s for s in (
    Substance("H2", "Hydrogen", 2.016, 0.0, (14.31, 14.98, 17.04, 18.4)), Substance("O2", "Oxygen", 31.998, 0.0, (0.918, 1.09, 1.18, 1.25)), Substance("N2", "Nitrogen", 28.014, 0.0, (1.04, 1.167, 1.284, 1.323)),
    Substance("H2O", "Water", 18.015, -285.83), Substance("CO2", "Carbon dioxide", 44.009, -393.51, (0.85, 1.234, 1.371, 1.41)), Substance("CO", "Carbon monoxide", 28.010, -110.53, (1.04, 1.185, 1.294, 1.33)),
    Substance("CH4", "Methane", 16.043, -74.87, (2.23, 4.49, 5.9, 6.4)), Substance("C", "Carbon", 12.011, 0.0), Substance("NH3", "Ammonia", 17.031, -45.94, (2.1, 3.3, 4.2, 4.5)), Substance("He", "Helium", 4.0026, 0.0, (5.193,) * 4),
    Substance("Xe", "Xenon", 131.293, 0.0, (0.1583,) * 4), Substance("Ar", "Argon", 39.948, 0.0, (0.5203,) * 4), Substance("H2O2", "Hydrogen peroxide", 34.015, -187.8), Substance("CH3OH", "Methanol", 32.042, -239.2),
    Substance("C6H12O6", "Sugar", 180.156, -1273.3), Substance("N2H4", "Hydrazine", 32.045, 50.6), Substance("SiO2", "Quartz", 60.084, -910.7), Substance("Si", "Silicon", 28.085, 0.0), Substance("FeO", "Iron oxide", 71.844, -272.0),
    Substance("FeTiO3", "Ilmenite", 151.71, -1246.4), Substance("TiO2", "Titanium oxide", 79.866, -944.7), Substance("Fe", "Iron", 55.845, 0.0), Substance("Al2O3", "Aluminium oxide", 101.961, -1675.7), Substance("Al", "Aluminium", 26.982, 0.0),
    Substance("MgO", "Magnesium oxide", 40.304, -601.6), Substance("Mg", "Magnesium", 24.305, 0.0), Substance("CaO", "Lime", 56.077, -635.1), Substance("Na", "Sodium", 22.99, 0.0), Substance("Li", "Lithium", 6.94, 0.0), Substance("LiOH", "Lithium hydroxide", 23.948, -484.9),
    Substance("Li2CO3", "Lithium carbonate", 73.89, -1215.9))}
AT = (300.0, 1000.0, 2000.0, 3000.0)


def heat(id: str, low: float, high: float) -> float:
    """J that warm a kilogram of gas from one temperature to another."""
    s = SUBSTANCES[id]
    if not s.warms[0]:
        raise CortexaError(f"{s.name} is not used as a gas here.")
    t = np.linspace(low, high, 25)
    return float(np.trapezoid(np.interp(t, AT, s.warms), t)) * 1000


def stiff(id: str, kelvin: float) -> float:
    """Ratio of the specific heats at this temperature."""
    s = SUBSTANCES[id]
    cp = float(np.interp(kelvin, AT, s.warms)) * 1000
    return cp / (cp - GAS / s.grams * 1000)


@dataclass(frozen=True, slots=True)
class Turning:
    """An equation, for one kilogram of its first product."""

    text: str
    takes: dict[str, float]  # kg
    gives: dict[str, float]  # kg
    joule: float  # that it needs; below nought: that it sets free


def _side(text: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for part in text.split("+"):
        m = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)?\s*\*?\s*([A-Z][A-Za-z0-9]*)\s*", part)
        if not m or m[2] not in SUBSTANCES:
            raise CortexaError(f"“{part.strip()}” is not known here. Known are: {', '.join(SUBSTANCES)}.")
        out[m[2]] = out.get(m[2], 0.0) + float((m[1] or "1").replace(",", "."))
    return out


def atoms(id: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for name, n in re.findall(r"([A-Z][a-z]?)(\d*)", id):
        out[name] = out.get(name, 0) + int(n or 1)
    return out


def turning(text: str) -> Turning:
    """Reads an equation such as CO2 + 4 H2 -> CH4 + 2 H2O."""
    sides = re.split(r"->|→|=", text)
    if len(sides) != 2 or not all(s.strip() for s in sides):
        raise CortexaError("An equation has two sides, with -> between them: CO2 + 4 H2 -> CH4 + 2 H2O.")
    left, right = (_side(s) for s in sides)
    count = [{}, {}]
    for k, side in enumerate((left, right)):
        for id, n in side.items():
            for a, m in atoms(id).items():
                count[k][a] = count[k].get(a, 0.0) + n * m
    off = [a for a in {*count[0], *count[1]} if abs(count[0].get(a, 0) - count[1].get(a, 0)) > 1e-9]
    if off:
        raise CortexaError("This cannot be: atoms appear or vanish. " + "; ".join(f"{a}: {count[0].get(a, 0):g} before, {count[1].get(a, 0):g} after" for a in sorted(off)) + ".")
    first = next(iter(right))
    kg = right[first] * SUBSTANCES[first].grams / 1000
    joule = (sum(n * SUBSTANCES[i].forms for i, n in right.items()) - sum(n * SUBSTANCES[i].forms for i, n in left.items())) * 1000
    return Turning(text.strip(), {i: n * SUBSTANCES[i].grams / 1000 / kg for i, n in left.items()}, {i: n * SUBSTANCES[i].grams / 1000 / kg for i, n in right.items()}, joule / kg)
