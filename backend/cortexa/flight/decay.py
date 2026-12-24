"""How long the thin upper air leaves a craft in orbit around the Earth.

Density: the simple model of the Australian space weather agency (IPS Radio and Space Services, "Satellite Orbital Decay Calculations",
1999), fitted to the standard models between 180 and 500 km; it follows the activity of the Sun. The change of the orbit in each turn is
King-Hele's, summed around the ellipse. The surface that meets the air is a quarter of the whole surface: the mean of a tumbling body.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

GM = 3.986004418e14
RADIUS = 6371.0e3  # the orbit lies on average this far above the centre when its height is counted from the ground
FLUX, AP = 108.0, 8.1  # activity of the Sun, measured from 16 September to 14 December 2026 (NASA OMNI): flux at 10.7 cm, and the geomagnetic index
SOURCE = "IPS Radio and Space Services, Satellite Orbital Decay Calculations; activity of the Sun from NASA OMNI"
DRAG = 2.0  # the value of the same document
END, TOP = 180e3, 500e3  # below: hours only; above: the model does not hold
LONG = 36525.0  # days
E = np.linspace(0, 2 * math.pi, 73)[:-1]
COS = np.cos(E)


def density(height: np.ndarray, flux: float = FLUX, ap: float = AP) -> np.ndarray:
    h = height / 1000
    return 6e-10 * np.exp(-(h - 175) / ((900 + 2.5 * (flux - 70) + 1.5 * ap) / np.maximum(27 - 0.012 * (h - 200), 5.0)))


def lifetime(low: float, high: float, load: float, activity: list[tuple[float, float]] | None = None) -> float:
    """Days until the craft is at 180 km. `load`: kg per m² of the surface that meets the air. `activity`: flux and index month by month;
    without it the Sun stays as it was in December 2026."""
    if low <= END:
        return 0.0
    a, e = RADIUS + (low + high) / 2, max((high - low) / (2 * RADIUS + low + high), 0.0)
    day = 0.0
    while day < LONG:
        flux, ap = activity[min(int(day / 30.44), len(activity) - 1)] if activity else (FLUX, AP)
        rho = density(a * (1 - e * COS) - RADIUS, flux, ap)
        k = DRAG / load * 2 * math.pi
        up, down = 1 + e * COS, 1 - e * COS
        da = -k * a * a * float((rho * up**1.5 / down**0.5).mean())
        de = -k * a * (1 - e * e) * float((rho * np.sqrt(up / down) * COS).mean())
        turns = 86400 / (2 * math.pi * math.sqrt(a**3 / GM))
        # no more than two kilometres of the lowest point or a hundredth of the difference between highest and lowest in one step
        dive = abs(da * (1 - e) - a * de)
        step = min(20.0, 2000 / (turns * dive), max(2000.0, 0.02 * a * e) / (turns * abs(da)))
        a, e, day = a + da * turns * step, max(e + de * turns * step, 0.0), day + step
        if a * (1 - e) - RADIUS <= END:
            break
    return day


def load(parts: list[dict[str, Any]]) -> tuple[float, bool]:
    """Mass per surface that meets the air, and whether the widths are known. Unknown: 100 kg/m², the usual value for satellites."""
    mass = sum(float(p.get("dry_kg") or 0) + float(p.get("propellant_kg") or 0) for p in parts)
    wide = [float(p.get("diameter_m") or 0) for p in parts]
    if not mass or not wide or min(wide) <= 0:
        return 100.0, False
    d = max(wide)
    return mass / (math.pi * d * (0.7 * sum(wide)) + math.pi * d * d / 2) * 4, True


def stays(orbit: dict[str, Any], parts: list[dict[str, Any]]) -> dict[str, Any]:
    """Of a craft around the Earth: the days it stays up; `least`: it is at least so long, because higher up the model does not hold."""
    low, high = float(orbit["low_m"]), float(orbit["high_m"])
    k, known = load(parts)
    if low > TOP:
        return {"days": round(lifetime(TOP, max(high, TOP), k)), "least": True, "known": known}
    d = lifetime(low, high, k)
    return {"days": round(d, 1 if d < 10 else None), "least": d >= LONG, "known": known}


def words(s: dict[str, Any]) -> str:
    d = s["days"]
    span = "a few hours" if d < 1 else f"{d:.0f} days" if d < 120 else f"{d / 30.44:.0f} months" if d < 730 else f"{d / 365.25:.0f} years" if d < LONG - 1 else "a hundred years"
    return f"more than {span}" if s["least"] else f"about {span}"
