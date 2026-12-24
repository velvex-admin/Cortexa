"""Writes the recipes in hangar/*.json. Names, sizes and declared facts stay in those files; only the shapes come from here.

    python tools/build_hangar.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

HANGAR = Path(__file__).resolve().parent.parent / "hangar"
KEYS = {
    "box": "length width height edge", "cylinder": "radius height", "cone": "radius top_radius height", "sphere": "radius", "dome": "radius",
    "torus": "radius thickness", "prism": "radius sides height", "wedge": "length width height top_length", "nose": "radius top_radius height",
    "bell": "radius throat height", "dish": "radius depth", "truss": "length width height bay bar", "pipe": "radius length height",
    "rail": "length height", "ring_rail": "radius height", "stairs": "length width height", "wheel": "radius width",
}
F = dict[str, Any]


def s(kind: str, size: tuple[Any, ...], at: tuple[Any, ...] = (0, 0, 0), look: str = "white", turn: tuple[float, ...] = (0, 0, 0),
      rep: Any = None, op: str = "add") -> F:
    keys = KEYS[kind].split()
    out: F = {"type": kind, "op": op, "size": dict(zip(keys, size, strict=False)), "at": list(at), "look": look}
    if any(turn):
        out["turn"] = list(turn)
    if rep:
        out["repeat"] = rep
    return out


def ring(n: Any, angle: Any = 360) -> F:
    return {"kind": "ring", "count": n, "angle": angle}


def row(n: Any, *step: Any) -> F:
    return {"kind": "row", "count": n, "step": list(step)}


def grid(n: Any, step: tuple[Any, ...], m: Any, step2: tuple[Any, ...]) -> F:
    return {"kind": "grid", "count": n, "step": list(step), "count2": m, "step2": list(step2)}


def euler(*turns: tuple[str, float]) -> tuple[float, float, float]:
    """One turn (x, then y, then z, each about the turned axes) that equals several in a row."""
    import numpy as np

    def m(axis: str, d: float) -> Any:
        c, k = math.cos(math.radians(d)), math.sin(math.radians(d))
        return np.array({"x": [[1, 0, 0], [0, c, -k], [0, k, c]], "y": [[c, 0, k], [0, 1, 0], [-k, 0, c]], "z": [[c, -k, 0], [k, c, 0], [0, 0, 1]]}[axis])

    r = np.eye(3)
    for t in turns:
        r = r @ m(*t)
    y = math.asin(max(-1.0, min(1.0, r[0, 2])))
    return tuple(round(math.degrees(v), 4) for v in (math.atan2(-r[1, 2], r[2, 2]), y, math.atan2(-r[0, 1], r[0, 0])))  # type: ignore[return-value]


# -- launch ------------------------------------------------------------------------------------------------------

def launch_pad() -> list[F]:
    z = "size"
    return [
        s("prism", (f"{z}/2", 8, 1.6), look="concrete"),
        s("box", (f"{z}*0.045", 5, 0.03), (f"{z}*0.225", 0, 1.6), "hazard", rep=ring(4)),
        s("box", (f"{z}*1.2", f"{z}*0.14", 6), (0, 0, -1), op="cut"),
        s("cylinder", (f"{z}*0.105", 3), (0, 0, 0.4), op="cut"),
        s("box", (f"{z}*0.94", f"{z}*0.139", 0.5), (0, 0, -0.4), "plates"),
        s("wedge", (f"{z}*0.16", f"{z}*0.135", 1.0, 0.05), (f"{z}*0.2", 0, 0.05), "rust", rep=ring(2)),
        s("box", (f"{z}*0.9", 0.5, 0.35, 0.05), (0, f"{z}*0.079", 1.6), "concrete", rep=row(2, 0, f"-{z}*0.158", 0)),
        # the launch table: a thick ring on legs, with clamps that hold the rocket
        s("torus", (f"{z}*0.115", 0.55), (0, 0, 1.55), "plates"),
        s("cylinder", (f"{z}*0.135", 0.5), (0, 0, 1.6), "dark"),
        s("cylinder", (f"{z}*0.098", 2), (0, 0, 1.2), op="cut"),
        s("box", (2.6, 1.3, 1.5, 0.12), (f"{z}*0.115", 0, 1.9), "steel", rep=ring(4)),
        s("box", (2.4, 0.5, 0.45, 0.08), (f"{z}*0.083", 0, 2.9), "brushed", rep=ring(4)),
        s("cylinder", (0.16, 1.5), (f"{z}*0.108", 0.45, 1.9), "silver", rep=ring(4)),
        s("pipe", (0.24, 3.4, 1.7), (f"{z}*0.15", f"{z}*0.035", 1.6), "steel", rep=ring(4)),
        s("pipe", (0.24, 3.4, 1.7), (f"{z}*0.15", f"-{z}*0.035", 1.6), "steel", rep=ring(4)),
        s("cylinder", (0.3, f"{z}*0.26"), (f"{z}*0.16", f"{z}*0.115", 1.95), "silver", (0, 90, 0)),
        s("cylinder", (0.2, f"{z}*0.26"), (f"{z}*0.16", f"{z}*0.13", 1.85), "blue", (0, 90, 0)),
        s("cylinder", (0.2, f"{z}*0.26"), (f"{z}*0.16", f"{z}*0.143", 1.85), "yellow", (0, 90, 0)),
        s("box", (0.25, f"{z}*0.04", 0.55), (f"{z}*0.2", f"{z}*0.13", 1.6), "grey", rep=row(4, f"{z}*0.06", 0, 0)),
        # lightning masts
        s("prism", (2.6, 8, 0.9), (f"{z}*0.297", f"{z}*0.297", 1.6), "concrete", rep=ring(4)),
        s("truss", (2.2, 2.2, f"{z}*0.55", 2.4, 0.18), (f"{z}*0.297", f"{z}*0.297", 2.5), "grey", rep=ring(4)),
        s("truss", (1.3, 1.3, f"{z}*0.25", 1.6, 0.12), (f"{z}*0.297", f"{z}*0.297", f"2.5+{z}*0.55"), "grey", rep=ring(4)),
        s("box", (2.6, 2.6, 0.12), (f"{z}*0.297", f"{z}*0.297", f"2.45+{z}*0.55"), "deck", rep=ring(4)),
        s("cone", (0.14, 0.02, f"{z}*0.12"), (f"{z}*0.297", f"{z}*0.297", f"2.5+{z}*0.8"), "brushed", rep=ring(4)),
        s("sphere", (0.28,), (f"{z}*0.297", f"{z}*0.297+0.9", f"2.6+{z}*0.55"), "light", rep=ring(4)),
        s("box", (0.9, 0.5, 0.5, 0.05), (f"{z}*0.283", f"{z}*0.283+0.7", f"1.7+{z}*0.55"), "dark", rep=ring(4)),
        # the edge
        s("ring_rail", (f"{z}*0.452", 1.15), (0, 0, 1.6), "yellow"),
        s("box", (0.36, 0.36, 0.5, 0.05), (f"{z}*0.44", 0, 1.6), "dark", rep=ring(24)),
        s("box", (0.22, 0.3, 0.16), (f"{z}*0.436", 0, 1.84), "light", rep=ring(24)),
        s("stairs", (3.4, 2.4, 1.6), (0, f"-{z}*0.482", 0), "concrete", (0, 0, 90)),
        s("stairs", (3.4, 2.4, 1.6), (0, f"{z}*0.482", 0), "concrete", (0, 0, -90)),
        # equipment house
        s("box", (f"{z}*0.13", f"{z}*0.075", 3.3, 0.08), (f"-{z}*0.2", f"{z}*0.33", 1.6), "cladding"),
        s("box", (f"{z}*0.136", f"{z}*0.081", 0.2, 0.04), (f"-{z}*0.2", f"{z}*0.33", 4.9), "grey"),
        s("box", (1.1, 0.12, 2.2, 0.03), (f"-{z}*0.23", f"{z}*0.292", 1.65), "blue"),
        s("box", (1.5, 0.1, 0.8, 0.02), (f"-{z}*0.18", f"{z}*0.292", 3.2), "light"),
        s("box", (1.8, 1.5, 0.9, 0.08), (f"-{z}*0.225", f"{z}*0.33", 5.1), "steel", rep=row(2, f"{z}*0.05", 0, 0)),
        s("cylinder", (0.5, 0.12), (f"-{z}*0.225", f"{z}*0.33", 6.0), "dark", rep=row(2, f"{z}*0.05", 0, 0)),
        # water for the flames
        s("truss", (3.6, 3.6, 9, 3, 0.26), (f"{z}*0.2", f"{z}*0.33", 1.6), "grey"),
        s("cylinder", (2.7, 5), (f"{z}*0.2", f"{z}*0.33", 11.4), "white"),
        s("dome", (2.7,), (f"{z}*0.2", f"{z}*0.33", 16.4), "white"),
        s("cone", (0.4, 2.7, 0.9), (f"{z}*0.2", f"{z}*0.33", 10.5), "white"),
        s("cylinder", (0.4, 9.2), (f"{z}*0.2", f"{z}*0.33", 1.6), "steel"),
        s("ring_rail", (3.0, 1.0), (f"{z}*0.2", f"{z}*0.33", 11.3), "yellow"),
        s("cylinder", (3.15, 0.1), (f"{z}*0.2", f"{z}*0.33", 11.25), "deck"),
        s("cylinder", (0.4, f"{z}*0.17"), (f"{z}*0.2", f"{z}*0.32", 2.1), "steel", (90, 0, 0)),
    ]


def launch_tower() -> list[F]:
    h, n = "height", "floor(height/7)"
    out = [
        s("box", (13, 13, 0.8, 0.1), look="concrete"),
        s("truss", (7.4, 7.4, h, 3.5, 0.5), (0, 0, 0.8), "grey"),
        s("box", (2.5, 2.5, f"{h}+2.5", 0.06), (-1.9, 1.9, 0.8), "cladding"),
        s("box", (7.3, 7.3, 0.07), (0, 0, 7.7), "grating", rep=row(n, 0, 0, 7)),
        s("box", (7.4, 0.12, 0.24), (0, 3.65, 7.56), "steel", rep=grid(n, (0, 0, 7), 2, (0, -7.3, 0))),
        s("rail", (7.2, 1.15), (0, 3.6, 7.75), "yellow", rep=grid(n, (0, 0, 7), 2, (0, -7.2, 0))),
        s("rail", (7.2, 1.15), (-3.6, 0, 7.75), "yellow", (0, 0, 90), rep=row(n, 0, 0, 7)),
        s("stairs", (4.6, 1.0, 3.5), (0.6, -2.7, 0.8), "steel", rep=row(n, 0, 0, 7)),
        s("stairs", (4.6, 1.0, 3.5), (0.6, -1.5, 4.3), "steel", (0, 0, 180), rep=row(n, 0, 0, 7)),
        s("box", (1.3, 2.4, 0.07), (-2.4, -2.1, 11.2), "grating", rep=row(f"{n}-1", 0, 0, 7)),
        s("box", (1.3, 2.4, 0.07), (3.0, -2.1, 4.25), "grating", rep=row(n, 0, 0, 7)),
        # pipes and cables climbing the side
        s("cylinder", (0.22, f"{h}*0.8"), (1.4, 3.98, 0.8), "silver"),
        s("cylinder", (0.16, f"{h}*0.8"), (2.0, 3.94, 0.8), "blue"),
        s("cylinder", (0.12, f"{h}*0.96"), (2.45, 3.92, 0.8), "copper"),
        s("box", (0.7, 0.16, f"{h}*0.96"), (0.4, 3.94, 0.8), "dark"),
        s("box", (2.6, 0.1, 0.12), (1.4, 3.86, 4), "steel", rep=row("floor(height*0.78/3.5)", 0, 0, 3.5)),
        s("pipe", (0.3, 5, 1.6), (6.0, 3.98, 0.8), "silver"),
        # the crew bridge
        s("truss", (3.0, 2.7, 13.4, 2.2, 0.16), (3.6, 0, f"{h}*0.78+1.55"), "steel", (0, 90, 0)),
        s("box", (13.2, 2.1, 2.35, 0.05), (10.3, 0, f"{h}*0.78+0.3"), "cladding"),
        s("box", (11.8, 2.16, 0.5), (10.3, 0, f"{h}*0.78+1.5"), "glass"),
        s("box", (11.6, 1.9, 0.06), (10.3, 0, f"{h}*0.78+2.5"), "light"),
        s("box", (2.6, 3.4, 3.2, 0.18), (17.0, 0, f"{h}*0.78"), "white"),
        s("box", (0.5, 2.0, 2.5, 0.2), (18.4, 0, f"{h}*0.78+0.3"), "black"),
        s("cylinder", (0.45, 3.4), (3.9, 0, f"{h}*0.78"), "dark"),
    ]
    for k, r in ((0.52, 1.2), (0.29, 1.0)):  # arms that feed the rocket
        out += [
            s("truss", (1.5, r, 12.6, 1.5, 0.12), (3.6, 0, f"{h}*{k}+0.8"), "grey", (0, 90, 0)),
            s("box", (12.6, 0.9, 0.06), (9.9, 0, f"{h}*{k}+0.12"), "grating"),
            s("cylinder", (0.17, 12.8), (3.6, 0.35, f"{h}*{k}+1.75"), "silver", (0, 90, 0)),
            s("cylinder", (0.12, 12.8), (3.6, -0.3, f"{h}*{k}+1.72"), "blue", (0, 90, 0)),
            s("pipe", (0.12, 1.7, 0.7), (17.0, 0.35, f"{h}*{k}+1.2"), "rubber"),
            s("box", (1.0, 1.5, 1.4, 0.1), (16.3, 0, f"{h}*{k}+0.1"), "dark"),
        ]
    return [
        *out,
        # the top: a crane, a mast and a warning light
        s("box", (8.4, 8.4, 0.4, 0.05), (0, 0, f"{h}+0.8"), "steel"),
        s("rail", (8.2, 1.15), (0, 4.1, f"{h}+1.2"), "yellow", rep=row(2, 0, -8.2, 0)),
        s("rail", (8.2, 1.15), (4.1, 0, f"{h}+1.2"), "yellow", (0, 0, 90), rep=row(2, -8.2, 0, 0)),
        s("cylinder", (1.3, 1.6), (1.4, -1.4, f"{h}+1.2"), "dark"),
        s("truss", (1.8, 1.8, 6, 1.8, 0.2), (1.4, -1.4, f"{h}+2.8"), "yellow"),
        s("truss", (1.5, 1.5, 24, 1.6, 0.14), (-6.6, -1.4, f"{h}+9.4"), "yellow", (0, 90, 0)),
        s("box", (2.6, 2.0, 1.7, 0.1), (-5.4, -1.4, f"{h}+7.0"), "concrete"),
        s("box", (1.9, 1.7, 2.0, 0.15), (2.4, -3.0, f"{h}+6.2"), "white"),
        s("box", (1.5, 1.72, 0.9), (2.7, -3.0, f"{h}+7.0"), "glass"),
        s("cylinder", (0.035, 14), (14.6, -1.4, f"{h}-5.4"), "black"),
        s("box", (0.6, 0.5, 0.9, 0.1), (14.6, -1.4, f"{h}-6.2"), "yellow"),
        s("cylinder", (0.12, f"{h}*0.16"), (-2.6, 2.6, f"{h}+3.2"), "brushed"),
        s("sphere", (0.35,), (-2.6, 2.6, f"{h}*1.16+3.2"), "red"),
        s("box", (0.7, 0.5, 0.55, 0.06), (4.0, 4.0, 8.4), "dark", rep=row("floor(height/14)", 0, 0, 14)),
        s("box", (0.12, 0.4, 0.42), (4.4, 4.0, 8.46), "light", rep=row("floor(height/14)", 0, 0, 14)),
        s("box", (0.7, 0.5, 0.55, 0.06), (4.0, -4.0, 8.4), "dark", rep=row("floor(height/14)", 0, 0, 14)),
        s("box", (0.12, 0.4, 0.42), (4.4, -4.0, 8.46), "light", rep=row("floor(height/14)", 0, 0, 14)),
        s("box", (3.4, 2.6, 2.7, 0.08), (-4.4, -4.4, 0.8), "cladding"),
        s("box", (0.1, 1.0, 2.1), (-6.12, -4.4, 0.85), "blue"),
        s("box", (1.4, 1.2, 1.5, 0.08), (5.0, -4.9, 0.8), "green", rep=row(2, 0, 1.9, 0)),
    ]


def rocket() -> list[F]:
    z = "*size"

    def q(*v: float) -> tuple[str, ...]:
        return tuple(f"{x}{z}" for x in v)

    def ringed(n: int) -> F:
        return ring(n)

    return [
        # first stage: two tanks, a dry middle and visible welds
        s("cylinder", q(1.9, 29), (0, 0, "2.2*size"), "white"),
        s("torus", q(1.892, 0.022), (0, 0, "4.3*size"), "brushed", rep=row(11, 0, 0, "2.42*size")),
        s("cylinder", q(1.912, 1.1), (0, 0, "14.6*size"), "grey"),
        s("box", q(0.34, 0.42, 27.6, 0.09), ("1.93*size", 0, "2.9*size"), "white"),
        s("box", q(0.2, 0.24, 25, 0.06), ("-1.93*size", "0.3*size", "3.2*size"), "dark"),
        s("cylinder", q(0.075, 24), ("-1.95*size", "-0.25*size", "3.2*size"), "silver"),
        s("box", q(0.05, 0.6, 0.35, 0.02), (0, "1.9*size", "15*size"), "blue", (0, 0, 90)),
        # tail and engines
        s("cone", q(1.72, 1.9, 1.35), (0, 0, "0.95*size"), "black"),
        s("cylinder", q(1.93, 0.4), (0, 0, "2.15*size"), "brushed"),
        s("bell", q(0.46, 0.15, 0.95), ("1.14*size", 0, 0), "brushed", rep=ringed(8)),
        s("bell", q(0.46, 0.15, 0.95), (0, 0, 0), "brushed"),
        s("torus", q(0.36, 0.03), ("1.14*size", 0, "0.34*size"), "copper", rep=ringed(8)),
        s("cylinder", q(0.17, 0.35), ("1.14*size", 0, "0.9*size"), "steel", rep=ringed(8)),
        s("cylinder", q(0.17, 0.35), (0, 0, "0.9*size"), "steel"),
        s("sphere", q(0.13), ("0.72*size", "0.3*size", "0.72*size"), "steel", rep=ringed(8)),
        # folded landing legs
        s("wedge", q(1.15, 0.3, 6.6, 0.25), ("2.06*size", 0, "1.6*size"), "black", (0, 0, 90), rep=ringed(4)),
        s("cylinder", q(0.11, 5.6), ("2.22*size", 0, "2.0*size"), "brushed", rep=ringed(4)),
        s("box", q(0.35, 0.8, 0.5, 0.08), ("2.1*size", 0, "1.4*size"), "steel", rep=ringed(4)),
        # interstage, ribs and grid fins
        s("cylinder", q(1.9, 3.6), (0, 0, "31.2*size"), "black"),
        s("box", q(0.05, 0.09, 3.1, 0.015), ("1.92*size", 0, "31.45*size"), "dark", rep=ringed(36)),
        s("torus", q(1.9, 0.045), (0, 0, "31.17*size"), "brushed", rep=row(2, 0, 0, "3.58*size")),
        s("box", q(1.35, 1.5, 0.13), ("2.72*size", 0, "32.6*size"), "grating", rep=ringed(4)),
        s("box", q(1.4, 0.06, 0.2), ("2.72*size", "0.75*size", "32.56*size"), "steel", rep=ringed(4)),
        s("box", q(1.4, 0.06, 0.2), ("2.72*size", "-0.75*size", "32.56*size"), "steel", rep=ringed(4)),
        s("box", q(0.06, 1.55, 0.2), ("3.4*size", 0, "32.56*size"), "steel", rep=ringed(4)),
        s("box", q(0.3, 0.5, 0.45, 0.08), ("2.0*size", 0, "32.42*size"), "steel", rep=ringed(4)),
        # second stage
        s("cylinder", q(1.9, 9), (0, 0, "34.8*size"), "white"),
        s("torus", q(1.892, 0.02), (0, 0, "36.6*size"), "brushed", rep=row(4, 0, 0, "2.1*size")),
        s("cylinder", q(1.908, 0.5), (0, 0, "39.6*size"), "blue"),
        s("cylinder", q(1.908, 0.12), (0, 0, "40.3*size"), "red"),
        s("box", q(0.26, 0.34, 8.2, 0.07), ("1.93*size", 0, "35.1*size"), "white"),
        s("box", q(0.24, 0.42, 0.42, 0.05), ("1.98*size", 0, "43.0*size"), "dark", rep=ringed(4)),
        s("bell", q(0.1, 0.035, 0.18), ("2.16*size", 0, "43.12*size"), "brushed", (0, -90, 0), rep=ringed(4)),
        # fairing
        s("cone", q(1.9, 2.35, 1.1), (0, 0, "43.8*size"), "white"),
        s("cylinder", q(2.35, 5.4), (0, 0, "44.9*size"), "white"),
        s("nose", q(2.35, 0.1, 5.0), (0, 0, "50.3*size"), "white"),
        s("box", q(0.05, 0.16, 6.3, 0.02), ("2.345*size", 0, "44.1*size"), "grey", rep=ringed(2)),
        s("torus", q(2.345, 0.025), (0, 0, "44.9*size"), "brushed"),
        s("cylinder", q(0.32, 0.05), ("2.33*size", 0, "47*size"), "grey", (0, 90, 0), rep=ringed(3)),
    ]


def landing_pad() -> list[F]:
    z = "size"
    return [
        s("cylinder", (f"{z}/2", 0.6), look="concrete"),
        s("torus", (f"{z}*0.497", 0.1), (0, 0, 0.42), "steel"),
        s("cylinder", (f"{z}*0.40", 0.06), (0, 0, 0.6), "hazard"),
        s("cylinder", (f"{z}*0.37", 0.6), (0, 0, 0.4), op="cut"),
        s("cylinder", (f"{z}*0.37", 0.25), (0, 0, 0.38), "asphalt"),
        s("cylinder", (f"{z}*0.2", 0.03), (0, 0, 0.62), "white"),
        s("cylinder", (f"{z}*0.185", 0.034), (0, 0, 0.64), "asphalt"),
        s("box", (f"{z}*0.3", f"{z}*0.035", 0.04), (0, 0, 0.66), "white"),
        s("box", (f"{z}*0.035", f"{z}*0.3", 0.04), (0, 0, 0.664), "white"),
        s("cylinder", (0.3, 0.2), (f"{z}*0.465", 0, 0.6), "dark", rep=ring(20)),
        s("dome", (0.2,), (f"{z}*0.465", 0, 0.8), "light", rep=ring(20)),
        s("torus", (0.27, 0.03), (f"{z}*0.465", 0, 0.77), "brushed", rep=ring(20)),
        s("box", (f"{z}*0.09", 0.35, 0.12, 0.03), (f"{z}*0.43", 0.9, 0.6), "grating", rep=ring(10)),
        s("cylinder", (0.05, f"{z}*0.09"), (f"{z}*0.385", 1.2, 0.68), "rubber", (0, 90, 0), rep=ring(10)),
        # floodlights
        s("prism", (0.7, 6, 0.5), (f"{z}*0.485", 0, 0.5), "concrete", rep=ring(4)),
        s("cylinder", (0.11, 6), (f"{z}*0.485", 0, 0.9), "brushed", rep=ring(4)),
        s("box", (0.35, 2.0, 0.6, 0.06), (f"{z}*0.485", 0, 6.7), "dark", rep=ring(4)),
        s("box", (0.06, 0.55, 0.42), (f"{z}*0.485-0.18", -0.62, 6.8), "light", rep=ring(4)),
        s("box", (0.06, 0.55, 0.42), (f"{z}*0.485-0.18", 0.62, 6.8), "light", rep=ring(4)),
        # service point
        s("box", (2.6, 1.5, 1.4, 0.1), (0, f"{z}*0.45", 0.6), "white"),
        s("box", (1.0, 0.06, 0.9), (-0.5, f"{z}*0.45-0.77", 0.8), "grey", rep=row(2, 1.1, 0, 0)),
        s("cylinder", (0.45, 1.5), (2.2, f"{z}*0.45", 0.6), "silver", rep=row(2, 1.05, 0, 0)),
        s("dome", (0.45,), (2.2, f"{z}*0.45", 2.1), "silver", rep=row(2, 1.05, 0, 0)),
        s("pipe", (0.06, 1.6, 0.9), (1.4, f"{z}*0.45-0.5", 0.6), "copper"),
    ]


def tank_farm() -> list[F]:
    r, d = "radius", ("radius*2.8", 0, 0)
    return [
        s("box", (f"count*{r}*2.8+2", f"{r}*3.6", 0.5, 0.06), (f"(count-1)*{r}*1.4", 0, 0), "concrete"),
        s("box", (f"count*{r}*2.8+2", 0.3, 0.9, 0.04), (f"(count-1)*{r}*1.4", f"{r}*1.8", 0), "concrete", rep=row(2, 0, f"-{r}*3.6", 0)),
        s("cylinder", (r, f"{r}*2.4"), (0, 0, f"{r}*0.4"), "white", rep=row("count", *d)),
        s("dome", (r,), (0, 0, f"{r}*2.8"), "white", rep=row("count", *d)),
        s("cone", (f"{r}*0.55", r, f"{r}*0.28"), (0, 0, f"{r}*0.12"), "white", rep=row("count", *d)),
        s("torus", (f"{r}*0.995", 0.05), (0, 0, f"{r}*0.4"), "brushed", rep=grid("count", d, 5, (0, 0, f"{r}*0.6"))),
        s("cylinder", (f"{r}*1.006", f"{r}*0.16"), (0, 0, f"{r}*2.2"), "blue", rep=row("count", *d)),
        s("box", (0.45, 0.45, f"{r}*0.75", 0.05), (f"{r}*0.62", f"{r}*0.62", 0.4), "steel", rep=grid("count", d, 2, (0, f"-{r}*1.24", 0))),
        s("box", (0.45, 0.45, f"{r}*0.75", 0.05), (f"-{r}*0.62", f"{r}*0.62", 0.4), "steel", rep=grid("count", d, 2, (0, f"-{r}*1.24", 0))),
        # tops: a round walk, a valve and a vent
        s("cylinder", (f"{r}*0.42", 0.1), (0, 0, f"{r}*3.76"), "grating", rep=row("count", *d)),
        s("ring_rail", (f"{r}*0.41", 1.05), (0, 0, f"{r}*3.8"), "yellow", rep=row("count", *d)),
        s("cylinder", (0.16, 1.5), (0.4, 0, f"{r}*3.75"), "brushed", rep=row("count", *d)),
        s("sphere", (0.26,), (-0.4, 0, f"{r}*3.8"), "red", rep=row("count", *d)),
        # ladders
        s("truss", (0.6, 0.25, f"{r}*3.0", 0.7, 0.06), (0, f"{r}+0.2", 0.5), "yellow", rep=row("count", *d)),
        # pipework along the front
        s("cylinder", (0.26, f"count*{r}*2.8+1"), (f"-{r}*1.35", f"-{r}*1.4", 1.35), "silver", (0, 90, 0)),
        s("cylinder", (0.16, f"count*{r}*2.8+1"), (f"-{r}*1.35", f"-{r}*1.4-0.6", 1.2), "blue", (0, 90, 0)),
        s("cylinder", (0.1, f"count*{r}*2.8+1"), (f"-{r}*1.35", f"-{r}*1.4-0.95", 1.2), "orange", (0, 90, 0)),
        s("box", (0.2, 1.7, 0.75), (f"-{r}*0.9", f"-{r}*1.4-0.4", 0.4), "grey", rep=row("count*2", f"{r}*1.4", 0, 0)),
        s("pipe", (0.17, f"{r}*0.62", 1.5), (0, f"-{r}*1.12", 0.45), "silver", (0, 0, 90), rep=row("count", *d)),
        s("cylinder", (0.34, 0.3), (0.0, f"-{r}*1.4-0.15", 1.6), "steel", rep=row("count", *d)),
        s("torus", (0.3, 0.035), (0, f"-{r}*1.4-0.15", 2.15), "red", rep=row("count", *d)),
        s("cylinder", (0.035, 0.5), (0, f"-{r}*1.4-0.15", 1.75), "brushed", rep=row("count", *d)),
        # pump house and lamps
        s("box", (3.0, 2.2, 2.4, 0.08), (f"count*{r}*2.8-{r}*1.4+3", 0, 0), "cladding"),
        s("box", (1.0, 0.1, 2.0), (f"count*{r}*2.8-{r}*1.4+3", -1.12, 0.1), "blue"),
        s("cylinder", (0.07, 6), (f"-{r}*1.35", f"{r}*1.6", 0.4), "brushed", rep=row(2, f"count*{r}*2.7", 0, 0)),
        s("box", (0.9, 0.35, 0.22, 0.05), (f"-{r}*1.35", f"{r}*1.6-0.3", 6.3), "dark", rep=row(2, f"count*{r}*2.7", 0, 0)),
        s("box", (0.75, 0.26, 0.04), (f"-{r}*1.35", f"{r}*1.6-0.3", 6.27), "light", rep=row(2, f"count*{r}*2.7", 0, 0)),
    ]


# -- work ------------------------------------------------------------------------------------------------------

def hangar_building() -> list[F]:
    l, w, h = "length", "width", "height"  # noqa: E741
    bays = "max(3, round(length/8))"
    step = f"{l}*0.96/{bays}"
    return [
        s("box", (f"{l}+10", f"{w}+6", 0.4, 0.05), (2, 0, -0.2), "concrete"),
        s("box", (9.6, f"{w}*0.8", 0.05), (f"{l}/2+2", 0, 0.2), "asphalt"),
        s("box", (l, w, h), look="cladding"),
        s("box", (f"{l}+0.1", f"{w}+0.1", 1.4), look="concrete"),
        s("wedge", (f"{w}*1.03", f"{l}*1.01", f"{h}*0.16", f"{w}*0.12"), (0, 0, h), "cladding", (0, 0, 90)),
        s("box", (f"{l}*1.01", f"{w}*1.04", 0.45, 0.08), (0, 0, f"{h}-0.35"), "grey"),
        # frames showing on the walls
        s("box", (0.55, 0.5, h, 0.05), (f"-{l}*0.48", f"{w}/2+0.1", 0), "grey", rep=grid(f"{bays}+1", (step, 0, 0), 2, (0, f"-{w}-0.2", 0))),
        # sliding doors with ribs, small door, stripes and rails
        s("box", (0.5, f"{w}*0.78", f"{h}*0.86"), (f"{l}/2", 0, 0), "dark"),
        s("box", (0.32, f"{w}*0.186", f"{h}*0.84", 0.05), (f"{l}/2+0.22", f"-{w}*0.285", 0.2), "cladding", rep=row(4, 0, f"{w}*0.19", 0)),
        s("box", (0.4, 0.22, f"{h}*0.84"), (f"{l}/2+0.26", f"-{w}*0.38", 0.2), "steel", rep=row(5, 0, f"{w}*0.19", 0)),
        s("box", (0.42, f"{w}*0.18", 0.24), (f"{l}/2+0.24", f"-{w}*0.285", f"{h}*0.17"), "steel", rep=grid(4, (0, f"{w}*0.19", 0), 5, (0, 0, f"{h}*0.16"))),
        s("box", (0.44, f"{w}*0.182", 1.0), (f"{l}/2+0.24", f"-{w}*0.285", 0.22), "hazard", rep=row(4, 0, f"{w}*0.19", 0)),
        s("box", (0.7, f"{w}*0.98", 0.7, 0.05), (f"{l}/2+0.35", 0, f"{h}*0.86"), "steel"),
        s("box", (0.9, 1.3, f"{h}*0.88", 0.08), (f"{l}/2+0.3", f"-{w}*0.43", 0), "yellow", rep=row(2, 0, f"{w}*0.86", 0)),
        s("box", (0.12, 1.1, 2.1), (f"{l}/2+0.44", f"{w}*0.28", 0.25), "blue"),
        s("box", (0.5, 0.9, 0.5, 0.06), (f"{l}/2+0.8", f"-{w}*0.3", f"{h}*0.9"), "dark", rep=row(4, 0, f"{w}*0.2", 0)),
        s("box", (0.06, 0.75, 0.38), (f"{l}/2+1.06", f"-{w}*0.3", f"{h}*0.9+0.05"), "light", rep=row(4, 0, f"{w}*0.2", 0)),
        # high windows
        s("box", (f"{l}*0.62/{bays}", 0.16, 1.7), (f"-{l}*0.48+{step}/2", f"{w}/2+0.04", f"{h}*0.7"), "glass", rep=grid(bays, (step, 0, 0), 2, (0, f"-{w}-0.08", 0))),
        s("box", (f"{l}*0.6/{bays}", 0.08, 1.5), (f"-{l}*0.48+{step}/2", f"{w}/2+0.0", f"{h}*0.7+0.1"), "light", rep=grid(bays, (step, 0, 0), 2, (0, f"-{w}", 0))),
        s("box", (f"{l}*0.66/{bays}", 0.24, 0.14), (f"-{l}*0.48+{step}/2", f"{w}/2+0.06", f"{h}*0.7-0.14"), "grey", rep=grid(bays, (step, 0, 0), 2, (0, f"-{w}-0.12", 0))),
        # roof: vents, a walk and lights
        s("box", (f"{l}*0.9", 1.4, 0.08), (0, 0, f"{h}*1.16+0.1"), "grating"),
        s("rail", (f"{l}*0.9", 1.1), (0, 0.7, f"{h}*1.16+0.1"), "yellow", rep=row(2, 0, -1.4, 0)),
        s("cylinder", (0.7, 1.5), (f"-{l}*0.36", f"{w}*0.17", f"{h}*1.08"), "steel", rep=grid(4, (f"{l}*0.24", 0, 0), 2, (0, f"-{w}*0.34", 0))),
        s("cone", (1.05, 0.2, 0.55), (f"-{l}*0.36", f"{w}*0.17", f"{h}*1.08+1.6"), "steel", rep=grid(4, (f"{l}*0.24", 0, 0), 2, (0, f"-{w}*0.34", 0))),
        s("sphere", (0.25,), (f"-{l}*0.45", 0, f"{h}*1.16+1.3"), "red", rep=row(2, f"{l}*0.9", 0, 0)),
        # office wing
        s("box", (f"{l}*0.36", 7, 4.2, 0.08), (f"-{l}*0.18", f"{w}/2+3.4", 0), "white"),
        s("box", (f"{l}*0.32", 0.1, 1.4), (f"-{l}*0.18", f"{w}/2+6.92", 1.3), "glass"),
        s("box", (f"{l}*0.32", 0.06, 1.3), (f"-{l}*0.18", f"{w}/2+6.88", 1.35), "light"),
        s("box", (0.1, 0.16, 1.4), (f"-{l}*0.34", f"{w}/2+6.94", 1.3), "grey", rep=row(9, f"{l}*0.04", 0, 0)),
        s("box", (f"{l}*0.37", 7.3, 0.3, 0.06), (f"-{l}*0.18", f"{w}/2+3.4", 4.2), "grey"),
        s("box", (2.2, 1.8, 1.2, 0.08), (f"-{l}*0.28", f"{w}/2+3.2", 4.5), "steel", rep=row(3, f"{l}*0.09", 0, 0)),
        s("cylinder", (0.6, 0.1), (f"-{l}*0.28", f"{w}/2+3.2", 5.7), "dark", rep=row(3, f"{l}*0.09", 0, 0)),
        s("cylinder", (0.16, h), (f"-{l}*0.48+0.8", f"{w}/2+0.3", 0), "steel", rep=grid(3, (f"{l}*0.45", 0, 0), 2, (0, f"-{w}-0.6", 0))),
        s("cylinder", (0.14, 1.1), (f"{l}/2+5.5", f"-{w}*0.44", 0.2), "yellow", rep=row(8, 0, f"{w}*0.126", 0)),
    ]


def control_centre() -> list[F]:
    h = "height"
    return [
        s("box", (34, 24, 0.3, 0.05), (1, 1, -0.15), "concrete"),
        s("box", (12, 7, 0.05), (9, -13.5, 0.05), "asphalt"),
        s("box", (0.12, 4.6, 0.02), (4, -13.4, 0.1), "white", rep=row(5, 2.5, 0, 0)),
        # the hall
        s("box", (26, 16, 5, 0.12), look="white"),
        s("box", (26.3, 16.3, 0.45, 0.08), (0, 0, 4.85), "grey"),
        s("box", (26.15, 16.15, 0.7), look="concrete"),
        s("box", (22, 0.2, 2.3), (0, -8.02, 1.4), "glass"),
        s("box", (21.8, 0.05, 2.1), (0, -7.97, 1.5), "light"),
        s("box", (0.12, 0.3, 2.4), (-11, -8.08, 1.35), "grey", rep=row(12, 2, 0, 0)),
        s("box", (22.4, 0.3, 0.14), (0, -8.08, 1.3), "grey", rep=row(3, 0, 0, 1.18)),
        s("box", (22, 0.2, 1.0), (0, 8.02, 2.4), "glass"),
        s("box", (21.8, 0.05, 0.9), (0, 7.97, 2.45), "light"),
        s("box", (0.12, 0.3, 1.1), (-11, 8.08, 2.35), "grey", rep=row(12, 2, 0, 0)),
        s("box", (6, 3.4, 0.25, 0.08), (9, -9.6, 3.6), "brushed"),
        s("cylinder", (0.09, 3.5), (6.4, -11, 0.1), "brushed", rep=row(2, 5.2, 0, 0)),
        s("box", (2.4, 0.2, 2.5), (9, -8.1, 0.2), "dark"),
        s("box", (1.05, 0.24, 2.3), (8.42, -8.12, 0.25), "glass", rep=row(2, 1.16, 0, 0)),
        # roof of the hall
        s("box", (2.8, 2, 1.4, 0.08), (1, 3.5, 5.3), "steel", rep=row(3, 3.6, 0, 0)),
        s("cylinder", (0.75, 0.12), (1, 3.5, 6.7), "dark", rep=row(3, 3.6, 0, 0)),
        s("box", (9, 0.8, 0.6, 0.05), (4.5, 5.6, 5.3), "silver"),
        s("sphere", (3.0,), (6, -2, 5.2), "white"),
        s("cylinder", (2.2, 0.7), (6, -2, 5.0), "grey"),
        s("torus", (2.99, 0.04), (6, -2, 8.1), "grey"),
        s("rail", (25.8, 1.05), (0, 8, 5.3), "steel", rep=row(2, 0, -16, 0)),
        s("rail", (16, 1.05), (12.9, 0, 5.3), "steel", (0, 0, 90)),
        # the tower
        s("cylinder", (2.6, f"{h}-6"), (-6, 0, 0), "concrete"),
        s("box", (0.5, 0.9, f"{h}-7", 0.08), (-3.4, 0, 5), "concrete"),
        s("box", (0.14, 1.0, 1.4), (-8.62, 0, 8), "light", rep=row("max(1,floor((height-15)/4))", 0, 0, 4)),
        s("torus", (2.6, 0.09), (-6, 0, 9), "grey", rep=row("max(1,floor((height-14)/5))", 0, 0, 5)),
        s("cone", (2.6, 5.0, 2.2), (-6, 0, f"{h}-6.2"), "white"),
        s("cylinder", (5.9, 0.2), (-6, 0, f"{h}-4.1"), "deck"),
        s("ring_rail", (5.8, 1.1), (-6, 0, f"{h}-3.9"), "steel"),
        s("cone", (4.3, 5.0, 2.9), (-6, 0, f"{h}-3.9"), "glass"),
        s("cylinder", (2.4, 2.8), (-6, 0, f"{h}-3.9"), "light"),
        s("cylinder", (3.7, 0.9), (-6, 0, f"{h}-3.9"), "dark"),
        s("cylinder", (5.4, 0.45), (-6, 0, f"{h}-1.0"), "white"),
        s("cylinder", (5.0, 0.35), (-6, 0, f"{h}-0.6"), "grey"),
        s("ring_rail", (4.6, 1.0), (-6, 0, f"{h}-0.25"), "steel"),
        s("box", (1.8, 1.4, 1.1, 0.08), (-7.6, 1.5, f"{h}-0.25"), "steel"),
        s("truss", (0.8, 0.8, f"{h}*0.2", 0.9, 0.07), (-6, 0, f"{h}-0.25"), "red"),
        s("cylinder", (0.05, f"{h}*0.07"), (-6, 0, f"{h}*1.2-0.25"), "brushed"),
        s("sphere", (0.22,), (-6, 0, f"{h}*1.27-0.45"), "red"),
        s("dish", (0.9, 0.28), (-3.6, -1.6, f"{h}+0.5"), "white", (0, 65, 0)),
        s("dish", (0.7, 0.22), (-4.2, 2.2, f"{h}+0.4"), "white", (-60, 0, 0)),
        s("cylinder", (0.07, 1.0), (-3.9, -1.6, f"{h}-0.25"), "steel"),
        s("cylinder", (0.07, 0.8), (-4.2, 2.0, f"{h}-0.25"), "steel"),
    ]


def antenna_dish() -> list[F]:
    d, tilt = "diameter", 38.0
    c, k = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    ox, oz = 0.05, 0.56  # the pivot, in diameters

    def on(x: float, y: float, z: float) -> tuple[str, ...]:
        """A point in the dish's own frame, in diameters."""
        return (f"{ox + x * c + z * k:.5f}*{d}", f"{y:.5f}*{d}", f"{oz - x * k + z * c:.5f}*{d}")

    t = ("y", tilt)
    out = [
        s("dish", (f"{d}*0.5", f"{d}*0.135"), on(0, 0, 0.05), "white", euler(t)),
        s("torus", (f"{d}*0.497", f"{d}*0.006"), on(0, 0, 0.183), "brushed", euler(t)),
        s("torus", (f"{d}*0.33", f"{d}*0.005"), on(0, 0, 0.055), "steel", euler(t)),
        s("torus", (f"{d}*0.18", f"{d}*0.006"), on(0, 0, 0.0), "steel", euler(t)),
        s("cylinder", (f"{d}*0.1", f"{d}*0.09"), on(0, 0, -0.03), "grey", euler(t)),
        # feed horn and the small mirror above it
        s("cone", (f"{d}*0.03", f"{d}*0.018", f"{d}*0.08"), on(0, 0, 0.055), "silver", euler(t)),
        s("cylinder", (f"{d}*0.045", f"{d}*0.02"), on(0, 0, 0.335), "brushed", euler(t)),
        s("cone", (f"{d}*0.045", f"{d}*0.01", f"{d}*0.02"), on(0, 0, 0.315), "white", euler(t, ("x", 0))),
    ]
    for i in range(4):  # struts to the small mirror
        a = 45 + 90 * i
        lean = math.degrees(math.atan2(0.33, 0.215))
        x, y = 0.36 * math.cos(math.radians(a)), 0.36 * math.sin(math.radians(a))
        out.append(s("cylinder", (f"{d}*0.005", f"{d}*0.395"), on(x, y, 0.12), "white", euler(t, ("z", a), ("y", -lean))))
    for i in range(12):  # ribs behind the dish
        a = 30 * i
        r = 0.105
        x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        out.append(s("box", (f"{d}*0.33", f"{d}*0.008", f"{d}*0.018"), on(x + 0.165 * math.cos(math.radians(a)), y + 0.165 * math.sin(math.radians(a)), 0.032), "steel",
                     euler(t, ("z", a), ("y", -16))))
    return [
        *out,
        # the fork and its drive
        s("box", (f"{d}*0.16", f"{d}*0.045", f"{d}*0.24", f"{d}*0.008"), (f"{d}*0.02", f"{d}*0.125", f"{d}*0.40"), "white", rep=row(2, 0, f"-{d}*0.25", 0)),
        s("cylinder", (f"{d}*0.035", f"{d}*0.31"), (f"{d}*0.04", f"{d}*0.155", f"{d}*0.56"), "brushed", (90, 0, 0)),
        s("box", (f"{d}*0.2", f"{d}*0.3", f"{d}*0.05", f"{d}*0.008"), (f"{d}*0.01", 0, f"{d}*0.36"), "white"),
        s("box", (f"{d}*0.12", f"{d}*0.2", f"{d}*0.09", f"{d}*0.01"), (f"-{d}*0.14", 0, f"{d}*0.42"), "steel"),
        s("cylinder", (f"{d}*0.014", f"{d}*0.2"), (f"-{d}*0.12", 0, f"{d}*0.42"), "silver", (0, 62, 0)),
        s("cylinder", (f"{d}*0.105", f"{d}*0.03"), (0, 0, f"{d}*0.335"), "brushed"),
        s("cone", (f"{d}*0.13", f"{d}*0.085", f"{d}*0.33"), (0, 0, 0.6), "white"),
        s("cylinder", (f"{d}*0.17", 0.1), (0, 0, f"{d}*0.30"), "grating"),
        s("ring_rail", (f"{d}*0.165", 1.05), (0, 0, f"{d}*0.30+0.1"), "yellow"),
        s("box", (0.1, 0.95, 2.0), (0, f"-{d}*0.128", 0.7), "blue", (0, 0, 90)),
        # ground
        s("cylinder", (f"{d}*0.24", 0.6), look="concrete"),
        s("torus", (f"{d}*0.2", 0.07), (0, 0, 0.56), "steel"),
        s("cylinder", (0.09, 0.5), (f"{d}*0.2", 0, 0.5), "dark", rep=ring(16)),
        s("truss", (0.7, 0.35, f"{d}*0.30-0.5", 0.6, 0.06), (0, f"{d}*0.155", 0.6), "steel"),
        s("box", (f"{d}*0.18", f"{d}*0.2", f"max(2.4,{d}*0.12)", 0.08), (f"-{d}*0.36", 0, 0), "cladding"),
        s("box", (f"{d}*0.19", f"{d}*0.21", 0.18, 0.05), (f"-{d}*0.36", 0, f"max(2.4,{d}*0.12)"), "grey"),
        s("box", (0.95, 0.1, 2.0), (f"-{d}*0.38", f"-{d}*0.101", 0.05), "blue"),
        s("box", (1.1, 0.9, 0.8, 0.06), (f"-{d}*0.38", 0, f"max(2.4,{d}*0.12)+0.18"), "steel"),
        s("pipe", (0.08, f"{d}*0.16", 0.5), (f"-{d}*0.2", 0.8, 0.1), "rubber", rep=row(3, 0, 0.25, 0)),
    ]


def rover() -> list[F]:
    def q(*v: float) -> tuple[str, ...]:
        return tuple(f"{x}*size" for x in v)

    return [
        s("box", q(2.9, 1.35, 0.42, 0.07), q(0, 0, 0.78), "foil"),
        s("box", q(3.05, 1.5, 0.12, 0.03), q(0, 0, 1.16), "white"),
        s("box", q(2.0, 1.62, 0.035), q(0.12, 0, 1.3), "solar"),
        s("box", q(2.05, 0.03, 0.05), q(0.12, 0.81, 1.29), "brushed", rep=row(2, 0, "-1.62*size", 0)),
        s("box", q(0.03, 1.62, 0.05), q(-0.9, 0, 1.29), "brushed", rep=row(5, "0.51*size", 0, 0)),
        # wheels on rocking arms
        s("wheel", q(0.4, 0.34), q(-1.3, 1.02, 0), "brushed", rep=grid(3, ("1.3*size", 0, 0), 2, (0, "-2.04*size", 0))),
        s("cylinder", q(0.15, 0.42), q(-1.3, 1.23, 0.4), "dark", (90, 0, 0), rep=grid(3, ("1.3*size", 0, 0), 2, (0, "-2.04*size", 0))),
        s("cylinder", q(0.05, 0.6), q(-1.3, 0.8, 0.42), "steel", rep=grid(3, ("1.3*size", 0, 0), 2, (0, "-1.6*size", 0))),
        s("box", q(1.36, 0.07, 0.1, 0.02), q(-0.65, 0.8, 0.95), "brushed", (0, 0, 0), rep=row(2, 0, "-1.6*size", 0)),
        s("box", q(1.55, 0.07, 0.1, 0.02), q(0.55, 0.8, 0.82), "brushed", (0, 11, 0), rep=row(2, 0, "-1.6*size", 0)),
        s("cylinder", q(0.11, 1.72), q(-0.1, 0.86, 0.96), "steel", (90, 0, 0)),
        # mast with cameras
        s("cylinder", q(0.11, 0.12), q(1.2, 0.42, 1.28), "dark"),
        s("cylinder", q(0.05, 0.95), q(1.2, 0.42, 1.38), "white"),
        s("cylinder", q(0.08, 0.1), q(1.2, 0.42, 2.3), "dark"),
        s("box", q(0.24, 0.62, 0.22, 0.04), q(1.22, 0.42, 2.38), "white"),
        s("cylinder", q(0.075, 0.1), q(1.3, 0.24, 2.49), "black", (0, 90, 0), rep=row(2, 0, "0.36*size", 0)),
        s("cylinder", q(0.055, 0.02), q(1.4, 0.24, 2.49), "glass", (0, 90, 0), rep=row(2, 0, "0.36*size", 0)),
        s("cylinder", q(0.04, 0.09), q(1.31, 0.42, 2.49), "copper", (0, 90, 0)),
        # arm
        s("cylinder", q(0.1, 0.16), q(1.5, -0.35, 1.05), "dark"),
        s("box", q(0.95, 0.09, 0.1, 0.02), q(1.86, -0.35, 1.3), "white", (0, -28, 0)),
        s("cylinder", q(0.08, 0.2), q(2.28, -0.25, 1.55), "dark", (90, 0, 0)),
        s("box", q(0.09, 0.09, 0.85, 0.02), q(2.45, -0.35, 0.8), "white"),
        s("cylinder", q(0.13, 0.2), q(2.45, -0.35, 0.62), "steel"),
        # power, antennas, lamps
        s("cylinder", q(0.17, 0.62), q(-1.62, 0, 1.12), "black", (0, -62, 0)),
        s("box", q(0.36, 0.02, 0.5), q(-1.86, 0, 1.12), "dark", (0, -62, 0)),
        s("dish", q(0.36, 0.11), q(-0.95, 0.42, 1.72), "white", (0, 24, 0)),
        s("cylinder", q(0.03, 0.42), q(-0.95, 0.42, 1.3), "brushed"),
        s("cylinder", q(0.02, 0.9), q(-1.25, -0.5, 1.28), "white"),
        s("box", q(0.1, 0.24, 0.13, 0.03), q(1.52, 0.42, 0.95), "dark", rep=row(3, 0, "-0.42*size", 0)),
        s("box", q(0.02, 0.19, 0.09), q(1.575, 0.42, 0.97), "light", rep=row(3, 0, "-0.42*size", 0)),
        s("box", q(0.4, 0.34, 0.26, 0.04), q(-1.0, -0.42, 1.28), "silver"),
        s("pipe", q(0.022, 0.7, 0.14), q(0.4, -0.72, 1.24), "rubber"),
    ]


# -- power -----------------------------------------------------------------------------------------------------

def solar_field() -> list[F]:
    g = grid("per_row", (6, 0, 0), "rows", (0, 6.5, 0))
    a = math.radians(28)
    up, back = math.sin(a), math.cos(a)

    def on(y: float, n: float) -> tuple[float, float]:
        """Along the slope and above it: y and height."""
        return round(y * back - n * up, 4), round(1.9 + y * up + n * back, 4)

    out = []
    for i in range(3):
        for j in range(2):
            y, z = on(-0.9 + 1.8 * j, 0.03)
            out.append(s("box", (1.8, 1.74, 0.035), (-1.86 + 1.86 * i, y, z), "solar", (28, 0, 0), g))
    for y0 in (-1.81, 0.0, 1.81):
        y, z = on(y0, -0.02)
        out.append(s("box", (5.7, 0.05, 0.07), (0, y, z), "brushed", (28, 0, 0), g))
    for x in (-2.83, -0.93, 0.93, 2.83):
        y, z = on(0, -0.02)
        out.append(s("box", (0.05, 3.62, 0.07), (x, y, z), "brushed", (28, 0, 0), g))
    y, z = on(0, -0.16)
    return [
        *out,
        s("cylinder", (0.08, 5.9), (-2.95, y, z), "steel", (0, 90, 0), g),
        s("cylinder", (0.09, 1.9), (0, 0, 0), "steel", rep=g),
        s("cylinder", (0.32, 0.12), (0, 0, 0), "concrete", rep=g),
        s("box", (0.35, 0.3, 0.4, 0.04), (0, 0.05, 1.35), "dark", rep=g),
        s("cylinder", (0.035, "per_row*6-2"), (-3, -0.9, 0.12), "rubber", (0, 90, 0), row("rows", 0, 6.5, 0)),
        # the inverter
        s("box", (3.2, 2.4, 0.3, 0.05), (-5.5, 0, 0), "concrete"),
        s("box", (2.4, 1.6, 2, 0.06), (-5.5, 0, 0.3), "white"),
        s("box", (1.05, 0.05, 1.7), (-6.05, -0.81, 0.45), "grey", rep=row(2, 1.1, 0, 0)),
        s("box", (0.03, 1.2, 0.8), (-4.29, 0, 0.9), "black"),
        s("box", (0.4, 0.03, 0.3), (-6.05, -0.84, 1.6), "hazard"),
        s("cylinder", (0.35, 0.1), (-5.5, 0, 2.3), "dark", rep=row(2, 0.9, 0, 0)),
    ]


def reactor() -> list[F]:
    p = "power**0.5"
    r, t = f"(0.7+{p}*0.05)", f"(1.9+{p}*0.08)"
    w, h = f"(2+{p}*0.5)", f"(2+{p}*0.22)"
    mid = f"(1.6+{p}*0.32)"
    return [
        s("cylinder", (f"1.2+{p}*0.09", 0.5), look="concrete"),
        s("torus", (f"1.2+{p}*0.09", 0.05), (0, 0, 0.42), "steel"),
        s("cylinder", (r, f"1.4+{p}*0.08"), (0, 0, 0.5), "plates"),
        s("torus", (f"{r}*1.02", 0.07), (0, 0, f"{t}-0.08"), "brushed"),
        s("cylinder", (0.05, 0.22), (f"{r}*1.05", 0, f"{t}-0.12"), "dark", rep=ring(24)),
        s("dome", (r,), (0, 0, t), "steel"),
        s("torus", (f"{r}*1.01", 0.035), (0, 0, 0.9), "copper", rep=row(4, 0, 0, 0.22)),
        s("cylinder", (f"{r}*0.13", f"{r}*0.7"), (f"{r}*0.45", 0, f"{t}+{r}*0.72"), "silver", rep=ring(8)),
        s("cylinder", (f"{r}*0.3", f"{r}*0.45"), (0, 0, f"{t}+{r}*0.88"), "dark"),
        s("torus", (f"{r}*0.3", 0.04), (0, 0, f"{t}+{r}*1.25"), "orange"),
        # heat goes out through six thin wings
        s("box", (w, 0.06, h, 0.015), (mid, 0, 1.0), "white", rep=ring(6)),
        s("box", (w, 0.12, 0.08), (mid, 0, 1.0), "brushed", rep=ring(6)),
        s("box", (w, 0.12, 0.08), (mid, 0, f"0.92+{h}"), "brushed", rep=ring(6)),
        s("cylinder", (0.035, h), (f"{mid}-{w}*0.4", 0, 1.0), "copper", rep=ring(6)),
        s("cylinder", (0.035, h), (f"{mid}-{w}*0.13", 0, 1.0), "copper", rep=ring(6)),
        s("cylinder", (0.035, h), (f"{mid}+{w}*0.13", 0, 1.0), "copper", rep=ring(6)),
        s("cylinder", (0.035, h), (f"{mid}+{w}*0.4", 0, 1.0), "copper", rep=ring(6)),
        s("cylinder", (0.09, w), (f"{r}*0.9", 0, 0.92), "copper", (0, 90, 0), ring(6)),
        s("cylinder", (0.06, 1.0), (f"{mid}+{w}*0.45", 0, 0), "steel", rep=ring(6)),
        s("cylinder", (0.22, 0.06), (f"{mid}+{w}*0.45", 0, 0), "steel", rep=ring(6)),
        # controls, a safe distance away
        s("box", (1.2, 0.8, 1.5, 0.06), (0, f"-({mid}+{w}*0.6)", 0), "white"),
        s("box", (0.8, 0.03, 0.5), (0, f"-({mid}+{w}*0.6)-0.41", 0.8), "light"),
        s("box", (0.5, 0.03, 0.4), (0, f"-({mid}+{w}*0.6)-0.41", 0.2), "hazard"),
        s("cylinder", (0.05, f"{mid}+{w}*0.5"), (0, f"-{r}", 0.08), "rubber", (90, 0, 0)),
    ]


# -- live ------------------------------------------------------------------------------------------------------

def habitat() -> list[F]:
    n, d, mid = "length", "diameter", "(diameter/2+1.1)"
    return [
        s("cylinder", (f"{d}/2", n), (f"-{n}/2", 0, mid), "quilt", (0, 90, 0)),
        s("sphere", (f"{d}/2",), (f"-{n}/2", 0, 1.1), "quilt"),
        s("sphere", (f"{d}/2",), (f"{n}/2", 0, 1.1), "quilt"),
        s("cylinder", (f"{d}/2+0.05", 0.22), (f"-{n}*0.5-0.11", 0, mid), "brushed", (0, 90, 0), row(5, f"{n}*0.25", 0, 0)),
        s("cylinder", (0.05, 0.12), (f"-{n}*0.5-0.06", 0, f"{d}+1.13"), "steel", rep=row(5, f"{n}*0.25", 0, 0)),
        # windows with rims
        s("cylinder", (0.42, 0.2), (f"-{n}*0.375", f"-{d}*0.492", mid), "dark", (90, 0, 0), row(4, f"{n}*0.25", 0, 0)),
        s("torus", (0.42, 0.07), (f"-{n}*0.375", f"-{d}*0.492-0.13", mid), "brushed", (90, 0, 0), row(4, f"{n}*0.25", 0, 0)),
        s("cylinder", (0.35, 0.03), (f"-{n}*0.375", f"-{d}*0.492-0.2", mid), "light", (90, 0, 0), row(4, f"{n}*0.25", 0, 0)),
        s("cylinder", (0.39, 0.03), (f"-{n}*0.375", f"-{d}*0.492-0.24", mid), "glass", (90, 0, 0), row(4, f"{n}*0.25", 0, 0)),
        s("cylinder", (0.42, 0.2), (f"-{n}*0.375", f"{d}*0.492+0.2", mid), "dark", (90, 0, 0), row(4, f"{n}*0.25", 0, 0)),
        s("cylinder", (0.35, 0.03), (f"-{n}*0.375", f"{d}*0.492+0.22", mid), "light", (90, 0, 0), row(4, f"{n}*0.25", 0, 0)),
        # airlock
        s("cylinder", (f"{d}*0.24", 1.8), (f"{n}/2+{d}*0.4", 0, f"{d}*0.42+0.95"), "white", (0, 90, 0)),
        s("torus", (f"{d}*0.24", 0.08), (f"{n}/2+{d}*0.4+1.7", 0, f"{d}*0.42+0.95"), "brushed", (0, 90, 0)),
        s("cylinder", (f"{d}*0.21", 0.1), (f"{n}/2+{d}*0.4+1.78", 0, f"{d}*0.42+0.95"), "grey", (0, 90, 0)),
        s("torus", (f"{d}*0.07", 0.025), (f"{n}/2+{d}*0.4+1.92", 0, f"{d}*0.42+0.95"), "orange", (0, 90, 0)),
        s("cylinder", (0.13, 0.04), (f"{n}/2+{d}*0.4+1.87", 0, f"{d}*0.56+0.95"), "light", (0, 90, 0)),
        s("box", (1.9, f"{d}*0.5", 0.08), (f"{n}/2+{d}*0.4+2.5", 0, f"{d}*0.17+0.95"), "grating"),
        s("stairs", (1.5, f"{d}*0.36", f"{d}*0.17+0.95"), (f"{n}/2+{d}*0.4+4.2", 0, 0), "steel", (0, 0, 180)),
        s("rail", (1.8, 1.05), (f"{n}/2+{d}*0.4+2.5", f"{d}*0.25", f"{d}*0.17+1.0"), "yellow", rep=row(2, 0, f"-{d}*0.5", 0)),
        s("cylinder", (0.05, f"{d}*0.17+0.95"), (f"{n}/2+{d}*0.4+3.3", f"{d}*0.22", 0), "steel", rep=row(2, 0, f"-{d}*0.44", 0)),
        # legs
        s("cylinder", (0.09, 2.0), (f"-{n}*0.4", f"{d}*0.4", 0.05), "brushed", (10, 0, 0), row(3, f"{n}*0.4", 0, 0)),
        s("cylinder", (0.09, 2.0), (f"-{n}*0.4", f"-{d}*0.4", 0.05), "brushed", (-10, 0, 0), row(3, f"{n}*0.4", 0, 0)),
        s("cylinder", (0.36, 0.1), (f"-{n}*0.4", f"{d}*0.4", 0), "steel", rep=grid(3, (f"{n}*0.4", 0, 0), 2, (0, f"-{d}*0.8", 0))),
        s("box", (f"{n}*0.95", 0.16, 0.16, 0.02), (0, f"{d}*0.2", 1.05), "steel", rep=row(2, 0, f"-{d}*0.4", 0)),
        # roof
        s("box", (f"{n}*0.17", f"{d}*0.62", 0.04), (f"-{n}*0.29", 0, f"{d}+1.25"), "solar", rep=row(3, f"{n}*0.18", 0, 0)),
        s("box", (f"{n}*0.55", 0.05, 0.07), (f"-{n}*0.11", f"{d}*0.31", f"{d}+1.22"), "brushed", rep=row(2, 0, f"-{d}*0.62", 0)),
        s("cylinder", (0.03, 0.3), (f"-{n}*0.36", f"{d}*0.18", f"{d}*0.96+1.1"), "steel", rep=grid(4, (f"{n}*0.167", 0, 0), 2, (0, f"-{d}*0.36", 0))),
        s("cylinder", (0.04, 2.4), (f"{n}*0.36", 0, f"{d}+1.0"), "white"),
        s("sphere", (0.09,), (f"{n}*0.36", 0, f"{d}+3.35"), "red"),
        s("dish", (0.55, 0.16), (f"{n}*0.27", 0.3, f"{d}+1.75"), "white", (0, 40, 0)),
        s("cylinder", (0.05, 0.8), (f"{n}*0.27", 0.3, f"{d}+1.05"), "brushed"),
        # tanks, radiator and pipes on the shady side
        s("sphere", (0.42,), (f"-{n}*0.3", f"{d}*0.5+0.55", 0.5), "silver", rep=row(4, 1.0, 0, 0)),
        s("box", (4.2, 1.0, 0.12), (f"-{n}*0.3+1.5", f"{d}*0.5+0.55", 0.42), "steel"),
        s("cylinder", (0.05, 0.45), (f"-{n}*0.3-0.4", f"{d}*0.5+0.2", 0), "steel", rep=grid(2, (3.8, 0, 0), 2, (0, 0.7, 0))),
        s("box", (f"{n}*0.3", 0.05, 1.5, 0.01), (f"{n}*0.24", f"{d}*0.5+0.35", 1.3), "white"),
        s("cylinder", (0.035, 1.5), (f"{n}*0.1", f"{d}*0.5+0.4", 1.3), "copper", rep=row(8, f"{n}*0.04", 0, 0)),
        s("pipe", (0.06, 1.8, 0.8), (f"{n}*0.02", f"{d}*0.45", 0.5), "copper"),
    ]


def dome() -> list[F]:
    d = "diameter"
    return [
        s("cylinder", (f"{d}/2+0.9", 0.9), look="concrete"),
        s("cylinder", (f"{d}/2-0.8", 0.12), (0, 0, 0.9), "grass"),
        s("cylinder", (f"{d}*0.15", 0.14), (0, 0, 0.9), "concrete"),
        s("box", (f"{d}*0.4", 1.4, 0.14), (f"{d}*0.24", 0, 0.9), "concrete", rep=ring(4)),
        # a pool, a tower of plants and light
        s("cylinder", (f"{d}*0.09", 0.55), (0, 0, 0.95), "concrete"),
        s("cylinder", (f"{d}*0.08", 0.02), (0, 0, 1.5), "blue"),
        s("cylinder", (f"{d}*0.012", f"{d}*0.2"), (0, 0, 1.0), "white"),
        s("torus", (f"{d}*0.05", f"{d}*0.012"), (0, 0, f"1.5+{d}*0.04"), "leaves", rep=row(4, 0, 0, f"{d}*0.045")),
        s("sphere", (f"{d}*0.03",), (0, 0, f"{d}*0.2+0.9"), "light"),
        # beds, trees and benches
        s("box", (f"{d}*0.17", f"{d}*0.055", 0.5, 0.05), (f"{d}*0.27", f"{d}*0.11", 1.0), "concrete", rep=ring(4)),
        s("box", (f"{d}*0.16", f"{d}*0.045", 0.5, 0.18), (f"{d}*0.27", f"{d}*0.11", 1.25), "leaves", rep=ring(4)),
        s("cylinder", (0.13, 2.0), (f"{d}*0.38", f"{d}*0.1", 1.0), "rust", rep=ring(10)),
        s("sphere", (0.95,), (f"{d}*0.38", f"{d}*0.1", 2.2), "leaves", rep=ring(10)),
        s("sphere", (0.7,), (f"{d}*0.38+0.5", f"{d}*0.1+0.45", 2.0), "leaves", rep=ring(10)),
        s("sphere", (0.65,), (f"{d}*0.38-0.55", f"{d}*0.1-0.2", 2.6), "leaves", rep=ring(10)),
        s("box", (1.7, 0.45, 0.09, 0.02), (f"{d}*0.2", 1.2, 1.42), "rust", rep=ring(4)),
        s("box", (0.08, 0.4, 0.42), (f"{d}*0.2-0.7", 1.2, 1.0), "dark", rep=ring(4)),
        s("box", (0.08, 0.4, 0.42), (f"{d}*0.2+0.7", 1.2, 1.0), "dark", rep=ring(4)),
        # the shell
        s("torus", (f"{d}/2+0.05", 0.3), (0, 0, 0.75), "brushed"),
        s("box", (0.5, 0.35, 0.6, 0.06), (f"{d}/2+0.3", 0, 0.75), "steel", rep=ring(24)),
        s("torus", (f"{d}/2", 0.11), (0, -0.11, f"0.9-{d}/2"), "brushed", (90, 0, 0), ring(8, 157.5)),
        s("torus", (f"{d}*0.4851", 0.09), (0, 0, f"0.81+{d}*0.1214"), "brushed"),
        s("torus", (f"{d}*0.4397", 0.09), (0, 0, f"0.81+{d}*0.2380"), "brushed"),
        s("torus", (f"{d}*0.3535", 0.09), (0, 0, f"0.81+{d}*0.3536"), "brushed"),
        s("torus", (f"{d}*0.2191", 0.09), (0, 0, f"0.81+{d}*0.4495"), "brushed"),
        s("box", (f"{d}*2", f"{d}*2", d), (0, 0, f"-{d}"), op="cut"),
        s("dome", (f"{d}/2",), (0, 0, 0.9), "glass"),
        s("cylinder", (f"{d}*0.05", 0.5), (0, 0, f"{d}*0.5+0.75"), "brushed"),
        # airlock
        s("box", (4.0, 3.0, 3.1, 0.25), (f"{d}/2+1.5", 0, 0), "white"),
        s("box", (0.14, 1.7, 2.4, 0.05), (f"{d}/2+3.52", 0, 0.35), "grey"),
        s("torus", (0.3, 0.04), (f"{d}/2+3.64", 0, 1.2), "orange", (0, 90, 0)),
        s("box", (0.06, 1.1, 0.14), (f"{d}/2+3.54", 0, 2.82), "light"),
        s("box", (2.4, 2.2, 0.2, 0.03), (f"{d}/2+4.6", 0, 0), "grating"),
        s("cylinder", (0.5, 1.7), (f"{d}/2+0.8", 2.4, 0.3), "silver", rep=row(2, 1.2, 0, 0)),
        s("box", (2.2, 1.2, 1.3, 0.08), (f"{d}/2+1.4", -2.4, 0), "steel"),
    ]


# -- fly -------------------------------------------------------------------------------------------------------

def cargo_lander() -> list[F]:
    def q(*v: float) -> tuple[str, ...]:
        return tuple(f"{x}*size" for x in v)

    out = [
        s("prism", ("2.5*size", 8, "1.9*size"), q(0, 0, 2.4), "foil", (0, 0, 22.5)),
        s("box", q(0.05, 1.8, 0.09), q(2.32, 0, 3.3), "brushed", rep=ring(8)),
        s("box", q(0.09, 0.09, 1.95), ("2.46*size", 0, "2.38*size"), "brushed", (0, 0, 0), ring(8)),
        s("prism", ("2.55*size", 8, "0.16*size"), q(0, 0, 4.3), "deck", (0, 0, 22.5)),
        s("ring_rail", ("2.3*size", "0.75*size"), q(0, 0, 4.46), "white"),
        # tanks below, engine between
        s("sphere", q(0.88), q(1.4, 0, 1.55), "silver", rep=ring(4)),
        s("torus", q(0.88, 0.03), q(1.4, 0, 2.4), "brushed", rep=ring(4)),
        s("bell", q(0.8, 0.2, 1.35), q(0, 0, 0.62), "brushed"),
        s("torus", q(0.62, 0.035), q(0, 0, 1.05), "copper"),
        s("cylinder", q(0.22, 0.5), q(0, 0, 1.95), "steel"),
        s("pipe", q(0.05, 0.7, 0.5), q(0.45, 0, 1.75), "copper", rep=ring(4)),
        # legs
        s("cylinder", q(0.1, 3.5), q(3.95, 0, 0.12), "white", (0, -32, 0), ring(4)),
        s("cylinder", q(0.065, 1.6), q(3.93, 0, 0.12), "silver", (0, -32, 0), ring(4)),
        s("cylinder", q(0.05, 2.35), q(3.4, 0.05, 1.0), "brushed", (38, -28, 0), ring(4)),
        s("cylinder", q(0.05, 2.35), q(3.4, -0.05, 1.0), "brushed", (-38, -28, 0), ring(4)),
        s("cone", q(0.6, 0.42, 0.14), q(3.98, 0, 0), "steel", rep=ring(4)),
        s("torus", q(0.56, 0.035), q(3.98, 0, 0), "brushed", rep=ring(4)),
        s("cylinder", q(0.02, 1.5), q(4.3, 0, 0), "copper", rep=ring(4)),
        # small engines for steering
        s("box", q(0.3, 0.3, 0.3, 0.05), ("2.5*size*cos(45)", "2.5*size*sin(45)", "3.6*size"), "dark", (0, 0, 45), ring(4)),
        s("bell", q(0.09, 0.03, 0.16), ("2.6*size*cos(45)", "2.6*size*sin(45)", "3.42*size"), "brushed", (0, 0, 45), ring(4)),
        s("bell", q(0.09, 0.03, 0.16), ("2.78*size*cos(45)", "2.78*size*sin(45)", "3.75*size"), "brushed", euler(("z", 45), ("y", -90)), ring(4)),
        # ladder and lamps
        s("truss", q(0.12, 0.5, 4.2, 0.35, 0.045), q(2.9, 1.3, 0.1), "brushed", (0, -7, 0)),
        s("box", q(0.12, 0.3, 0.2, 0.03), q(2.42, 0.62, 3.75), "dark", rep=ring(4)),
        s("box", q(0.03, 0.24, 0.14), q(2.49, 0.62, 3.78), "light", rep=ring(4)),
        s("dish", q(0.42, 0.12), q(-1.9, 1.35, 5.95), "white", (0, -35, 0)),
        s("cylinder", q(0.035, 1.5), q(-1.9, 1.35, 4.46), "brushed"),
    ]
    for i, look in enumerate(("white", "orange", "blue", "white")):  # the freight
        x, y = 0.88 * (1 if i % 2 == 0 else -1), 0.72 * (1 if i < 2 else -1)
        out += [
            s("box", q(1.6, 1.3, 1.35, 0.06), q(x, y, 4.5), look),
            s("box", q(1.66, 0.09, 1.4, 0.02), q(x, y - 0.4, 4.48), "brushed", rep=row(3, 0, "0.4*size", 0)),
            s("box", q(0.12, 0.12, 0.12, 0.02), q(x - 0.76, y - 0.61, 5.8), "steel", rep=grid(2, ("1.52*size", 0, 0), 2, (0, "1.22*size", 0))),
        ]
    return out


def space_tug() -> list[F]:
    def q(*v: float) -> tuple[str, ...]:
        return tuple(f"{x}*size" for x in v)

    return [
        s("cylinder", q(2.2, 11), q(0, 0, 3), "white"),
        s("dome", q(2.2), q(0, 0, 14), "quilt"),
        s("cylinder", q(2.225, 2.6), q(0, 0, 4.6), "foil"),
        s("cylinder", q(2.225, 2.6), q(0, 0, 9.8), "foil"),
        s("torus", q(2.21, 0.05), q(0, 0, 3.0), "brushed", rep=row(7, 0, 0, "1.82*size")),
        s("box", q(0.3, 0.36, 10.4, 0.07), q(2.24, 0.7, 3.3), "dark", rep=ring(2)),
        s("cylinder", q(0.06, 10), q(2.28, -0.7, 3.4), "silver", rep=ring(2)),
        # engines on an open frame
        s("cone", q(1.3, 2.2, 0.9), q(0, 0, 2.1), "dark"),
        s("truss", q(2.2, 2.2, 0.9, 0.9, 0.12), q(0, 0, 1.75), "steel"),
        s("bell", q(0.85, 0.2, 1.7), q(0.95, 0, 0), "brushed", rep=ring(2)),
        s("torus", q(0.62, 0.035), q(0.95, 0, 0.62), "copper", rep=ring(2)),
        s("cylinder", q(0.24, 0.5), q(0.95, 0, 1.68), "steel", rep=ring(2)),
        s("sphere", q(0.45), q(0, 1.35, 1.35), "silver", rep=ring(2)),
        # wings
        s("cylinder", q(0.2, 0.7), q(2.15, 0, 9.7), "steel", (0, 90, 0), ring(2)),
        s("truss", q(0.3, 0.3, 9.2, 0.6, 0.045), q(2.6, 0, 9.7), "brushed", (0, 90, 0), ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(3.6, 0, 8.0), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(5.4, 0, 8.0), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(7.2, 0, 8.0), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(9.0, 0, 8.0), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(10.8, 0, 8.0), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(3.6, 0, 9.85), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(5.4, 0, 9.85), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(7.2, 0, 9.85), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(9.0, 0, 9.85), "solar", rep=ring(2)),
        s("box", q(1.72, 0.03, 1.55), q(10.8, 0, 9.85), "solar", rep=ring(2)),
        s("box", q(9.1, 0.07, 0.06), q(7.2, 0, 7.94), "brushed", rep=ring(2)),
        s("box", q(9.1, 0.07, 0.06), q(7.2, 0, 11.4), "brushed", rep=ring(2)),
        # radiators
        s("box", q(0.05, 2.4, 5.2, 0.01), q(0, 3.6, 6.2), "white", rep=ring(2)),
        s("box", q(0.12, 0.08, 5.2), q(0, 2.45, 6.2), "brushed", rep=ring(2)),
        # steering, docking, windows, antenna
        s("box", q(0.4, 0.6, 0.6, 0.08), ("2.25*size*cos(45)", "2.25*size*sin(45)", "13*size"), "dark", (0, 0, 45), ring(4)),
        s("bell", q(0.13, 0.04, 0.24), ("2.6*size*cos(45)", "2.6*size*sin(45)", "13.3*size"), "brushed", euler(("z", 45), ("y", -90)), ring(4)),
        s("bell", q(0.13, 0.04, 0.24), ("2.35*size*cos(45)", "2.35*size*sin(45)", "12.8*size"), "brushed", (0, 0, 45), ring(4)),
        s("cylinder", q(0.85, 0.9), q(0, 0, 16.0), "steel"),
        s("torus", q(0.8, 0.09), q(0, 0, 16.8), "dark"),
        s("wedge", q(0.4, 0.05, 0.32, 0.15), q(0.62, 0, 16.9), "brushed", (0, 0, 90), ring(3)),
        s("cylinder", q(0.3, 0.12), ("1.95*size", 0, "14.7*size"), "dark", (0, 68, 0), ring(6)),
        s("cylinder", q(0.24, 0.05), ("2.05*size", 0, "14.74*size"), "light", (0, 68, 0), ring(6)),
        s("dish", q(0.7, 0.2), q(-1.5, -2.6, 14.6), "white", (50, 0, 0)),
        s("cylinder", q(0.05, 1.2), q(-1.5, -1.6, 14.2), "brushed", (50, 0, 0)),
    ]


def _sized(*v: float) -> tuple[Any, ...]:
    """Lengths that grow with the size slider."""
    return tuple(f"{round(x, 4)}*size" if x else 0 for x in v)


def satellite() -> list[F]:
    q = _sized
    wing = [
        *(s("box", q(1.9, 2.3, 0.05, 0), q(0, side * (2.55 + 2.42 * k), 2.55), "solar") for side in (-1, 1) for k in range(3)),
        *(s("box", q(1.96, 0.06, 0.09, 0), q(0, side * (1.36 + 2.42 * k), 2.53), "brushed") for side in (-1, 1) for k in range(4)),
        *(s("cylinder", q(0.05, 1.2), q(0, side * 0.9 if side > 0 else side * 0.9 - 1.2, 2.55), "brushed", (-90, 0, 0)) for side in (-1, 1)),
    ]
    return [
        s("box", q(1.9, 1.8, 2.5, 0.05), q(0, 0, 1.3), "foil"),
        *wing,
        s("box", q(0.06, 1.5, 2.1, 0), q(0.98, 0, 1.5), "white"),
        s("box", q(0.06, 1.5, 2.1, 0), q(-0.98, 0, 1.5), "silver"),
        s("cylinder", q(0.55, 0.35), q(0, 0, 0.98), "brushed"),
        s("bell", q(0.3, 0.09, 0.62), q(0, 0, 0.36), "dark"),
        s("cylinder", q(0.08, 0.45), q(0.35, 0, 3.8), "brushed"),
        s("dish", q(0.95, 0.28), q(0.35, 0, 4.2), "white"),
        s("cylinder", q(0.02, 0.62), q(0.35, 0, 4.25), "steel"),
        s("cylinder", q(0.07, 0.1), q(0.35, 0, 4.85), "gold"),
        s("dish", q(0.45, 0.14), q(1.25, -0.5, 2.6), "white", (0, 90, 0)),
        s("cylinder", q(0.03, 0.3), q(0.95, -0.5, 2.6), "steel", (0, 90, 0)),
        s("cylinder", q(0.14, 0.42), q(-0.55, 0.5, 3.8), "black"),
        s("cylinder", q(0.12, 0.36), q(-0.55, 0.1, 3.8), "black", (0, 20, 0)),
        s("cylinder", q(0.02, 1.9), q(-0.6, -0.6, 3.8), "steel"),
        s("cylinder", q(0.02, 1.4), q(-0.75, -0.7, 3.8), "steel", (15, -20, 0)),
        *(s("bell", q(0.07, 0.025, 0.14), q(0.9 * x, 0.85 * y, 1.18), "dark") for x in (-1, 1) for y in (-1, 1)),
        s("box", q(0.5, 0.4, 0.3, 0.03), q(0.2, 0.93, 1.6), "dark"),
        s("box", q(0.35, 0.3, 0.5, 0.03), q(-0.5, 0.93, 2.9), "quilt"),
        s("box", q(0.4, 0.3, 0.7, 0.03), q(0.4, -0.93, 1.7), "quilt"),
    ]


def space_telescope() -> list[F]:
    q = _sized
    return [
        s("cylinder", q(2.15, 3.6), q(0, 0, 0.4), "silver"),
        s("cylinder", q(1.55, 7.2), q(0, 0, 4.0), "silver"),
        s("cone", q(2.15, 1.55, 0.6), q(0, 0, 4.0), "quilt"),
        s("cylinder", q(1.4, 0.05), q(0, 0, 11.18), "black"),
        s("torus", q(1.52, 0.06), q(0, 0, 11.1), "brushed"),
        s("cylinder", q(1.55, 0.08), q(-2.28, 0, 12.55), "foil", (0, 62, 0)),
        s("box", q(0.3, 0.6, 0.2, 0), q(-1.6, 0, 11.1), "steel"),
        *(s("torus", q(1.545, 0.03), q(0, 0, 4.9 + 1.0 * k), "brushed") for k in range(6)),
        *(s("torus", q(2.14, 0.035), q(0, 0, 0.9 + 0.75 * k), "brushed") for k in range(4)),
        s("box", q(0.24, 1.0, 2.0, 0.04), q(2.1, 0, 1.0), "quilt", rep=ring(8)),
        *(s("cylinder", q(0.07, 2.2), q(0, 1.4 if side > 0 else -3.6, 6.6), "brushed", (-90, 0, 0)) for side in (-1, 1)),
        *(s("box", q(2.4, 2.45, 0.05, 0), q(x, side * 4.9, 6.6), "solar") for side in (-1, 1) for x in (-2.5, 0, 2.5)),
        *(s("box", q(7.4, 0.08, 0.1, 0), q(0, side * y, 6.58), "brushed") for side in (-1, 1) for y in (3.64, 6.16)),
        *(s("cylinder", q(0.05, 3.2), q(side * 1.5, 0, 5.2), "brushed", (0, side * 60, 0)) for side in (-1, 1)),
        *(s("dish", q(0.65, 0.18), q(side * 4.3, 0, 6.8), "white", (0, side * 20, 0)) for side in (-1, 1)),
        s("box", q(0.05, 1.6, 0.05, 0), q(1.6, 0, 8.0), "yellow", rep=row(5, 0, 0, "0.55*size")),
        s("cylinder", q(0.5, 0.4), q(0, 0, 0), "dark"),
        s("cylinder", q(0.3, 0.9), q(1.55, 1.55, 3.4), "black", (0, 0, 45)),
        s("cylinder", q(0.3, 0.9), q(-1.55, 1.55, 3.4), "black"),
    ]


def space_station() -> list[F]:
    q = _sized
    z = 11.0
    along = (0, 90, 0)

    def room(x: float, long: float, r: float, y: float = 0.0, up: float = 0.0, look: str = "white") -> list[F]:
        return [s("cylinder", q(r, long), q(x, y, z + up), look, along),
                s("cone", q(r, r * 0.55, r * 0.5), q(x + long, y, z + up), "quilt", along),
                s("cone", q(r, r * 0.55, r * 0.5), q(x, y, z + up), "quilt", (0, -90, 0)),
                *(s("torus", q(r, 0.05), q(x + long * k / 5, y, z + up), "brushed", along) for k in range(1, 5)),
                s("box", q(long * 0.9, 0.16, 0.12, 0), q(x + long * 0.5, y, z + up + r), "yellow"),
                s("box", q(long * 0.8, 0.5, 0.1, 0), q(x + long * 0.5, y + r * 0.72, z + up + r * 0.66), "grey")]

    wings: list[F] = []
    for side in (-1, 1):
        for y in (14.0, 25.0):
            for x in (-1, 1):
                wings += [s("box", q(15.0, 4.2, 0.06, 0), q(x * 10.4, side * y, z + 4.2), "solar"),
                          s("box", q(15.4, 0.14, 0.14, 0), q(x * 10.4, side * y, z + 4.24), "brushed"),
                          s("box", q(0.2, 4.4, 0.16, 0), q(x * 17.9, side * y, z + 4.18), "brushed"),
                          s("box", q(0.2, 4.4, 0.16, 0), q(x * 2.9, side * y, z + 4.18), "brushed")]
            wings.append(s("cylinder", q(0.5, 1.6), q(0, side * y, z + 3.4), "brushed"))
        wings += [s("box", q(0.1, 3.0, 8.4, 0), q(-2.4, side * 6.6, z - 5.6), "white"),
                  s("box", q(0.14, 3.1, 0.14, 0), q(-2.4, side * 6.6, z - 4.2 + 0.0), "grey", rep=row(4, 0, 0, "2.0*size"))]
    return [
        *room(-11.5, 9.5, 2.1), *room(1.2, 8.5, 2.2), s("sphere", q(2.0,), q(-0.3, 0, z - 2.0), "white"),
        *room(-10.0, 7.0, 1.9, 0, -4.6, "silver"), s("cylinder", q(1.0, 2.8), q(-3.2, 0, z - 4.6), "quilt"),
        s("cylinder", q(1.1, 1.8), q(10.4, 0, z), "brushed", along), s("torus", q(1.05, 0.14), q(12.2, 0, z), "dark", along),
        s("cylinder", q(1.0, 1.4), q(-13.9, 0, z), "brushed", along), s("torus", q(0.95, 0.14), q(-14.0, 0, z), "dark", along),
        s("dome", q(1.25,), q(4.2, 0, z - 2.1), "glass", (180, 0, 0)), s("cylinder", q(1.35, 0.4), q(4.2, 0, z - 2.5), "brushed"),
        s("cylinder", q(0.32, 0.06), q(5.6, 0, z + 2.18), "light"),
        s("truss", q(2.2, 2.2, 58, 2.9, 0.11), q(0, 29, z + 3.4), "steel", (90, 0, 0)),
        s("cylinder", q(0.7, 1.4), q(-0.3, 0, z + 1.7), "brushed"),
        *wings,
        s("cylinder", q(0.06, 2.4), q(-1.6, 3.0, z + 4.4), "steel"), s("dish", q(1.1, 0.3), q(-1.6, 3.0, z + 6.7), "white", (20, 15, 0)),
        s("cylinder", q(0.16, 6.2), q(6.5, 1.6, z + 2.1), "white", (-35, 25, 0)), s("cylinder", q(0.14, 5.4), q(9.0, 4.9, z + 6.7), "white", (-120, 10, 0)),
        s("sphere", q(0.3,), q(9.0, 4.9, z + 6.5), "grey"),
        *(s("cylinder", q(0.55, 1.9), q(-6.5 + 3.4 * k, -2.3, z + 1.1), "foil", along) for k in range(2)),
    ]


ALL = {
    "launch-pad": launch_pad, "launch-tower": launch_tower, "two-stage-rocket": rocket, "landing-pad": landing_pad, "tank-farm": tank_farm,
    "hangar-building": hangar_building, "control-centre": control_centre, "antenna-dish": antenna_dish, "rover": rover, "solar-field": solar_field,
    "reactor": reactor, "habitat": habitat, "dome": dome, "cargo-lander": cargo_lander, "space-tug": space_tug,
    "satellite": satellite, "space-telescope": space_telescope, "space-station": space_station,
}


def main() -> None:
    for key, make in ALL.items():
        f = HANGAR / f"{key}.json"
        d = json.loads(f.read_text())
        d["recipe"]["features"] = [{**x, "id": f"f{i + 1}"} for i, x in enumerate(make())]
        f.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
