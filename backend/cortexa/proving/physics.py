"""Laws and published relations that the calculations of the proving ground share. Units are SI throughout."""

from __future__ import annotations

from typing import Any

import numpy as np

SIGMA = 5.670374419e-8
EARTH_GRAVITY = 9.80665
LB, LBF, BTU_H, KCAL = 0.45359237, 4.4482216, 0.29307107, 4186.8

# -- the wearer ------------------------------------------------------------------------------------------------------
OXYGEN_DENSITY, CO2_DENSITY = 1.429, 1.977  # kg/m³ at 0 °C and one atmosphere, the state in which breath is counted
EXCHANGE = 0.85  # carbon dioxide breathed out for oxygen taken up, by volume, at ordinary work


def oxygen_rate(work: Any, exchange: float = EXCHANGE) -> Any:
    """Kilograms of oxygen a second that a body uses at a metabolic rate in watts (Péronnet's formula, ICES-2026-127, eq. 1)."""
    per_litre = (4.039 + 1.157 * exchange) * KCAL  # J for each litre of oxygen
    return np.asarray(work) / per_litre / 1000 * OXYGEN_DENSITY


def co2_rate(work: Any, exchange: float = EXCHANGE) -> Any:
    return oxygen_rate(work, exchange) / OXYGEN_DENSITY * exchange * CO2_DENSITY


def work_of_uptake(uptake: Any, mass: float, exchange: float = EXCHANGE) -> Any:
    """Metabolic rate in watts of a person of this mass at an oxygen uptake in millilitres per minute and kilogram."""
    return np.asarray(uptake) * mass / 1000 / 60 * (4.039 + 1.157 * exchange) * KCAL


# -- gases -----------------------------------------------------------------------------------------------------------
# Sutherland's formula: viscosity and conductivity at 273 K with their constants (White, Viscous Fluid Flow, tables 1-2 and 1-3)
GASES: dict[str, dict[str, float]] = {
    "co2": {"gas": 188.92, "mu": 1.370e-5, "mu_s": 222.0, "k": 0.0146, "k_s": 1800.0, "cp": 790.0},
    "air": {"gas": 287.05, "mu": 1.716e-5, "mu_s": 111.0, "k": 0.0241, "k_s": 194.0, "cp": 1005.0},
}


def _sutherland(t: Any, at273: float, s: float) -> Any:
    t = np.asarray(t, float)
    return at273 * (t / 273.15) ** 1.5 * (273.15 + s) / (t + s)


def conductivity(gas: str, t: Any) -> Any:
    g = GASES[gas]
    return _sutherland(t, g["k"], g["k_s"])


def viscosity(gas: str, t: Any) -> Any:
    g = GASES[gas]
    return _sutherland(t, g["mu"], g["mu_s"])


def cooling_by_air(gas: str, pressure: Any, air: Any, surface: Any, wind: Any, width: float, gravity: float) -> Any:
    """W/m²K that moving air carries off an upright cylinder: wind across it (Churchill and Bernstein 1977) and warm air rising
    along it (Churchill and Chu 1975), whichever is stronger, joined by the usual cube law."""
    g = GASES[gas]
    t = 0.5 * (np.asarray(air, float) + np.asarray(surface, float))
    p = np.maximum(np.asarray(pressure, float), 1e-9)
    rho, mu, k = p / (g["gas"] * t), viscosity(gas, t), conductivity(gas, t)
    pr = mu * g["cp"] / k
    re = np.maximum(rho * np.asarray(wind, float) * width / mu, 0.0)
    across = 0.3 + 0.62 * np.sqrt(re) * pr ** (1 / 3) / (1 + (0.4 / pr) ** (2 / 3)) ** 0.25 * (1 + (re / 282000) ** 0.625) ** 0.8
    tall = 1.8
    ra = gravity / t * np.abs(np.asarray(surface, float) - air) * tall**3 * rho**2 * pr / mu**2
    rising = 0.68 + 0.670 * ra**0.25 / (1 + (0.492 / pr) ** (9 / 16)) ** (4 / 9)
    # below about one pascal the gas is too thin to count as a fluid; the relation fades out there
    return np.cbrt((across * k / width) ** 3 + (rising * k / tall) ** 3) * p / (p + 1.0)


def vapour_pressure(t: Any) -> Any:
    """Pascals of water vapour over liquid water at a temperature in kelvin (Buck 1981)."""
    c = np.asarray(t, float) - 273.15
    return 611.21 * np.exp((18.678 - c / 234.5) * c / (257.14 + c))


def evaporation(t: float) -> float:
    """Joules that one kilogram of water takes with it when it evaporates."""
    return 2.501e6 - 2361.0 * (t - 273.15)


# -- insulation --------------------------------------------------------------------------------------------------------
MARS_PRESSURE = 800.0  # Pa, about the 6.4 torr at which insulations for Mars are measured


def through(insulation: dict[str, float], pressure: Any) -> Any:
    """Conductivity of an insulation at an outside pressure, between its three published points: in a vacuum, at the pressure of
    Mars and at one atmosphere. In between it follows the logarithm of the pressure, as measured curves do."""
    p = np.log10(np.maximum(np.asarray(pressure, float), 1e-6))
    return np.interp(p, np.log10([1.0, MARS_PRESSURE, 101325.0]), [insulation["vacuum"], insulation["mars"], insulation["air"]])


# -- strength -----------------------------------------------------------------------------------------------------------
def fabric_tension(pressure: float, diameter: float) -> float:
    """Newtons on each metre of width of a soft tube under pressure, around it (T = p·d/2)."""
    return pressure * diameter / 2


# -- load ---------------------------------------------------------------------------------------------------------------
def greatest_suit_mass(crew: float, uptake_max: float, gravity: float, *, carried: float = 23.0, stiffness: float = 14.0,
                       lifted: float = 227.0, borne: float = 213.0) -> float:
    """The heaviest suit a person can carry and walk in, by NASA's formula of 2026 (ICES-2026-127, section III C)."""
    share = max(0.0, 1 - stiffness / uptake_max)
    return ((crew * EARTH_GRAVITY + lifted) * share + borne) / gravity - crew - carried


# -- making oxygen from carbon dioxide -------------------------------------------------------------------------------------
SPLITTING = {"carbon monoxide": 17.69e6, "carbon": 12.30e6}  # J for each kilogram of oxygen: the least that nature asks (from heats of formation)
