"""Shape helpers used by generated scripts. Runs only inside the geometry worker."""

from __future__ import annotations

import math
from typing import Any

from build123d import Axis, Face, Location, Solid, Vector, Wire


def _extrude(points: list[tuple[float, float]], height: float) -> Solid:
    face = Face(Wire.make_polygon([Vector(x, y, 0) for x, y in points], close=True))
    return Solid.extrude(face, Vector(0, 0, height))


def prism(radius: float, sides: int, height: float) -> Solid:
    step = 2 * math.pi / sides
    return _extrude([(radius * math.cos(i * step), radius * math.sin(i * step)) for i in range(sides)], height)


def wedge(length: float, width: float, height: float, top_length: float) -> Solid:
    """A block whose top is shorter than its base: a ramp when the top length is zero."""
    a, t = length / 2, top_length / 2
    pts = [Vector(-a, 0, 0), Vector(a, 0, 0)]
    pts += [Vector(0, 0, height)] if top_length <= 1e-9 else [Vector(t, 0, height), Vector(-t, 0, height)]
    face = Face(Wire.make_polygon(pts, close=True))
    return Solid.extrude(face, Vector(0, width, 0)).moved(Location((0, -width / 2, 0)))


def place(shape: Solid, at: list[float], turn: list[float], repeat: dict[str, Any] | None) -> list[Solid]:
    base = Location(tuple(at), tuple(turn))
    if repeat is None:
        return [shape.moved(base)]
    n = repeat["count"]
    if repeat["kind"] == "ring":
        full = abs(repeat["angle"]) >= 360
        step = repeat["angle"] / (n if full else max(1, n - 1))
        return [shape.moved(Location((0, 0, 0), (0, 0, i * step)) * base) for i in range(n)]
    dx, dy, dz = repeat["step"]
    ex, ey, ez = repeat.get("step2", (0, 0, 0))
    return [shape.moved(Location((dx * i + ex * j, dy * i + ey * j, dz * i + ez * j)) * base)
            for j in range(repeat.get("count2", 1)) for i in range(n)]


def cut(parts: list[tuple[str, str, Solid]], tools: list[Solid]) -> list[tuple[str, str, Solid]]:
    out = []
    for fid, look, solid in parts:
        box = solid.bounding_box()
        near = [t for t in tools if _touch(box, t.bounding_box())]
        if not near:
            out.append((fid, look, solid))
            continue
        out += [(fid, look, s) for s in solid.cut(*near).solids()]
    return out


def _touch(a: Any, b: Any) -> bool:
    return (a.min.X <= b.max.X and b.min.X <= a.max.X and a.min.Y <= b.max.Y and b.min.Y <= a.max.Y
            and a.min.Z <= b.max.Z and b.min.Z <= a.max.Z)


__all__ = ["Axis", "cut", "place", "prism", "wedge"]
