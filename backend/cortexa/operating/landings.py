"""What a landing does to a base: soil that the engines throw out, and what of it arrives (D-125)."""

from __future__ import annotations

from math import pi, radians, tan

THROWN = "Metzger, Erosion rate of lunar soil under a landing rocket, part 2 (2024), arXiv 2403.18584: 11 to 26 t at each Apollo landing"
LARGER = "Metzger, Dust transport and its effects due to landing spacecraft (2020): about 108 t instead of 2.6 t for a lander of 40 t, so its mass to the power 1.8"
SURVEYOR = "Lane and others: 0.5 to 5 pits on each cm² of Surveyor III, 160 m from Apollo 12"
APOLLO, SOIL = 7000.0, 15300.0  # kg that touched down; kg of soil, the middle of the three soil models of the paper
FLAT = 3.0  # degrees: the soil leaves nearly level, at 1 to 3 degrees
FULL = 0.09  # kg/m² of dust that covers a surface once: grains of 50 µm. An assumption
STICKS = 0.01  # share of what arrives that stays. An assumption: NASA counts it among the open questions (DN-017, DN-019)
PADS = {"none": 1.0, "berm": 0.1, "paved": 0.02}  # share that still flies toward the base. Assumptions


def thrown(landed: float) -> float:
    """kg of lunar soil that one landing throws out."""
    x = landed / APOLLO
    return SOIL * (x**2.5 if x < 1 else x**1.8)


def arrives(landed: float, metres: float, pad: str) -> float:
    """kg on each m² that faces the landing place."""
    return thrown(landed) * PADS[pad] / (2 * pi * metres**2 * tan(radians(FLAT)))


def covers(landed: float, metres: float, pad: str) -> float:
    """Share of a surface that one landing covers with dust."""
    return min(arrives(landed, metres, pad) * STICKS / FULL, 1.0)


def pits(landed: float, metres: float, pad: str) -> float:
    """Pits on each cm² of a surface that faces the landing place, from what Surveyor III had."""
    return 1.6 * thrown(landed) / SOIL * PADS[pad] * (160.0 / metres) ** 2
