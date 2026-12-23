"""Shape helpers used by generated scripts. Runs only inside the geometry worker."""

from __future__ import annotations

import math
from typing import Any

from build123d import Axis, Edge, Face, Location, Solid, Vector, Wire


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


def block(length: float, width: float, height: float, edge: float = 0) -> Solid:
    s = Solid.make_box(length, width, height).moved(Location((-length / 2, -width / 2, 0)))
    if edge > 1e-6:
        try:
            r = s.fillet(edge, s.edges())
            return r if isinstance(r, Solid) else r.solids()[0]
        except (ValueError, RuntimeError):
            return s  # an edge too round to make: the plain block will do
    return s


def _turned(outline: list[tuple[float, float, bool]]) -> Solid:
    """Turn an outline of (radius, height, smooth) points round the upright axis."""
    edges, run = [], [outline[0]]
    points = [*outline, outline[0]]
    for a, b in zip(points, points[1:], strict=False):
        if b[2] and a[2]:
            run.append(b)
            continue
        if len(run) > 1:
            edges.append(Edge.make_spline([Vector(r, 0, z) for r, z, _ in run]))
        edges.append(Edge.make_line(Vector(a[0], 0, a[1]), Vector(b[0], 0, b[1])))
        run = [b]
    return Solid.revolve(Face(Wire(edges)), 360, Axis.Z)


def nose(radius: float, top_radius: float, height: float) -> Solid:
    """The rounded tip of a rocket."""
    tip = min(max(top_radius, 0.0), radius * 0.95)
    curve = [(tip + (radius - tip) * math.sqrt(max(0.0, 1 - t ** 1.75)), height * t, True) for t in (0, .15, .3, .45, .6, .74, .86, .94, .985, 1)]
    return _turned([(0, 0, False), *curve, (0, height, False)] if tip > 1e-6 else [(0, 0, False), *curve])


def bell(radius: float, throat: float, height: float) -> Solid:
    """An engine bell, open below, with a real wall."""
    wall = max(0.004, radius * 0.03)
    def r(t: float) -> float:
        return throat + (radius - throat) * (1 - t) ** 0.62 if t < 1 else throat
    ts = (0, .12, .28, .45, .62, .78, .9, 1)
    outer = [(r(t) + wall, height * t, True) for t in ts]
    inner = [(r(t), height * t, True) for t in reversed(ts)]
    return _turned_ring(outer, inner)


def _turned_ring(outer: list[tuple[float, float, bool]], inner: list[tuple[float, float, bool]]) -> Solid:
    v = [Vector(a, 0, b) for a, b, _ in outer]
    w = [Vector(a, 0, b) for a, b, _ in inner]
    edges = [Edge.make_spline(v), Edge.make_line(v[-1], w[0]), Edge.make_spline(w), Edge.make_line(w[-1], v[0])]
    return Solid.revolve(Face(Wire(edges)), 360, Axis.Z)


def dish(radius: float, depth: float) -> Solid:
    wall = max(0.01, radius * 0.012)
    ts = (0, .2, .4, .6, .8, 1)
    top = [Vector(radius * t, 0, wall + depth * t * t) for t in ts]
    low = [Vector(radius * t, 0, depth * t * t) for t in reversed(ts)]
    edges = [Edge.make_spline(top), Edge.make_line(top[-1], low[0]), Edge.make_spline(low), Edge.make_line(low[-1], top[0])]
    return Solid.revolve(Face(Wire(edges)), 360, Axis.Z)


def _bar(length: float, thick: float) -> Solid:
    return Solid.make_box(length, thick, thick).moved(Location((-length / 2, -thick / 2, -thick / 2)))


def truss(length: float, width: float, height: float, bay: float, bar: float) -> list[Solid]:
    """A square lattice tower: legs, rungs and one brace on each side of every bay."""
    n = max(1, round(height / bay))
    step = height / n
    leg = Solid.make_box(bar, bar, height).moved(Location((-bar / 2, -bar / 2, 0)))
    x, y = length / 2 - bar / 2, width / 2 - bar / 2
    out = [leg.moved(Location((i * x, j * y, 0))) for i in (-1, 1) for j in (-1, 1)]
    thin = bar * 0.62
    rx, ry = _bar(2 * x, thin), _bar(2 * y, thin)
    dx, dy = _bar(math.hypot(2 * x, step), thin), _bar(math.hypot(2 * y, step), thin)
    ax, ay = math.degrees(math.atan2(step, 2 * x)), math.degrees(math.atan2(step, 2 * y))
    for k in range(n + 1):
        z = min(height - thin / 2, max(thin / 2, k * step))
        out += [rx.moved(Location((0, j * y, z))) for j in (-1, 1)]
        out += [ry.moved(Location((i * x, 0, z), (0, 0, 90))) for i in (-1, 1)]
        if k < n:
            s = 1 if k % 2 else -1
            out += [dx.moved(Location((0, j * y, (k + 0.5) * step), (0, s * j * ax, 0))) for j in (-1, 1)]
            out += [dy.moved(Location((i * x, 0, (k + 0.5) * step), (0, 0, 90)) * Location((0, 0, 0), (0, s * i * ay, 0))) for i in (-1, 1)]
    return out


def pipe(radius: float, length: float, height: float) -> list[Solid]:
    """Up, across and down again, with round bends."""
    bend = min(3 * radius, 0.45 * length, 0.9 * height)
    bend = max(bend, radius * 1.05)
    up = Solid.make_cylinder(radius, max(0.01, height - bend))
    over = Solid.make_cylinder(radius, max(0.01, length - 2 * bend)).moved(Location((0, 0, 0), (0, 90, 0)))
    elbow = Solid.make_torus(bend, radius, major_angle=90)  # in the level plane, turned upright below
    a = length / 2
    return [
        up.moved(Location((-a, 0, 0))), up.moved(Location((a, 0, 0))), over.moved(Location((-a + bend, 0, height))),
        elbow.moved(Location((-a + bend, 0, height - bend), (90, 0, 0)) * Location((0, 0, 0), (0, 0, 90))),
        elbow.moved(Location((a - bend, 0, height - bend), (90, 0, 0))),
    ]


def rail(length: float, height: float) -> list[Solid]:
    n = max(1, math.ceil(length / 1.6))
    post = Solid.make_cylinder(0.028, height)
    bar = Solid.make_cylinder(0.024, length).moved(Location((-length / 2, 0, 0), (0, 90, 0)))
    return [post.moved(Location((-length / 2 + length * i / n, 0, 0))) for i in range(n + 1)] + [
        bar.moved(Location((0, 0, height * k))) for k in (1, 0.62, 0.28)]


def ring_rail(radius: float, height: float) -> list[Solid]:
    n = max(3, math.ceil(2 * math.pi * radius / 1.6))
    post = Solid.make_cylinder(0.028, height)
    ring = Solid.make_torus(radius, 0.024)
    return [post.moved(Location((radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), 0))) for i in range(n)] + [
        ring.moved(Location((0, 0, height * k))) for k in (1, 0.62, 0.28)]


def stairs(length: float, width: float, height: float) -> list[Solid]:
    """A flight rising along the length, between two side plates."""
    n = max(2, math.ceil(height / 0.2))
    tread = Solid.make_box(length / n * 1.08, width, 0.04).moved(Location((-length / n * 0.54, -width / 2, -0.04)))
    out = [tread.moved(Location((-length / 2 + length * (i + 0.5) / n, 0, height * (i + 1) / n))) for i in range(n)]
    long = math.hypot(length, height)
    side = Solid.make_box(long, 0.05, 0.26).moved(Location((-long / 2, -0.025, -0.2)))
    tilt = -math.degrees(math.atan2(height, length))
    return out + [side.moved(Location((0, k * width / 2, height / 2), (0, tilt, 0))) for k in (-1, 1)]


def wheel(radius: float, width: float) -> list[Solid]:
    """A tyre with lugs on a hub; it stands on the ground and rolls along x."""
    core = Solid.make_cylinder(radius * 0.93, width).moved(Location((0, width / 2, radius), (90, 0, 0)))
    hub = Solid.make_cylinder(radius * 0.5, width * 1.08).moved(Location((0, width * 0.54, radius), (90, 0, 0)))
    lug = Solid.make_box(radius * 0.09, width, radius * 0.12).moved(Location((-radius * 0.045, -width / 2, radius * 0.88)))
    return [core, hub] + [lug.moved(Location((0, 0, radius)) * Location((0, 0, 0), (0, i * 15, 0))) for i in range(24)]


def place(shape: Solid | list[Solid], at: list[float], turn: list[float], repeat: dict[str, Any] | None) -> list[Solid]:
    if isinstance(shape, list):
        return [p for s in shape for p in place(s, at, turn, repeat)]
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


__all__ = ["bell", "block", "cut", "dish", "nose", "pipe", "place", "prism", "rail", "ring_rail", "stairs", "truss", "wedge", "wheel"]
