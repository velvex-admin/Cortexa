"""The recipe: the editable form of a design (D-22).

    {"schema_version": 1,
     "parameters": {"height": {"label": "Height", "value": 40, "unit": "m", "min": 10, "max": 120}},
     "features": [{"id": "f1", "type": "cylinder", "op": "add", "size": {"radius": 3, "height": "height"},
                   "at": [0, 0, 0], "turn": [0, 0, 0], "look": "white", "repeat": null}],
     "facts": {"mass_kg": "1200*height", ...}}

Every number may be an expression over the parameters. Lengths are metres, angles degrees.
A shape is placed by the middle of its base, so stacking one on another is simple addition.
"""

from __future__ import annotations

import ast
import copy
import math
import operator
from typing import Any

from cortexa.core.errors import CortexaError

SCHEMA_VERSION = 1

# type -> {size: (label, default)}
SHAPES: dict[str, dict[str, tuple[str, float]]] = {
    "box": {"length": ("Length", 4), "width": ("Width", 4), "height": ("Height", 4), "edge": ("Rounded edges", 0)},
    "cylinder": {"radius": ("Radius", 2), "height": ("Height", 6)},
    "cone": {"radius": ("Base radius", 2), "top_radius": ("Top radius", 0), "height": ("Height", 4)},
    "sphere": {"radius": ("Radius", 2)},
    "dome": {"radius": ("Radius", 4)},
    "torus": {"radius": ("Ring radius", 4), "thickness": ("Tube radius", 0.5)},
    "prism": {"radius": ("Radius", 3), "sides": ("Sides", 6), "height": ("Height", 4)},
    "wedge": {"length": ("Length", 4), "width": ("Width", 4), "height": ("Height", 3), "top_length": ("Top length", 1)},
    "nose": {"radius": ("Base radius", 2), "top_radius": ("Tip radius", 0.1), "height": ("Height", 5)},
    "bell": {"radius": ("Exit radius", 0.8), "throat": ("Throat radius", 0.25), "height": ("Height", 1.6)},
    "dish": {"radius": ("Radius", 4), "depth": ("Depth", 1.2)},
    "truss": {"length": ("Length", 4), "width": ("Width", 4), "height": ("Height", 20), "bay": ("Bay height", 4), "bar": ("Bar thickness", 0.2)},
    "pipe": {"radius": ("Pipe radius", 0.15), "length": ("Length", 6), "height": ("Height", 2)},
    "rail": {"length": ("Length", 6), "height": ("Height", 1.1)},
    "ring_rail": {"radius": ("Radius", 4), "height": ("Height", 1.1)},
    "stairs": {"length": ("Length", 4), "width": ("Width", 1.2), "height": ("Height", 3)},
    "wheel": {"radius": ("Radius", 0.5), "width": ("Width", 0.4)},
}
MAY_BE_ZERO = {"top_radius", "top_length", "edge"}


def pieces(kind: str, size: dict[str, float]) -> int:
    """How many solids one shape is made of. Must agree with workers/cad_shapes.py."""
    match kind:
        case "truss":
            return 8 + 8 * max(1, round(size["height"] / size["bay"]))
        case "pipe":
            return 5
        case "rail":
            return 3 + max(1, math.ceil(size["length"] / 1.6)) + 1
        case "ring_rail":
            return 3 + max(3, math.ceil(2 * math.pi * size["radius"] / 1.6))
        case "stairs":
            return max(2, math.ceil(size["height"] / 0.2)) + 2
        case "wheel":
            return 26
    return 1

LOOKS = (
    "white", "grey", "dark", "steel", "gold", "copper", "orange", "red", "blue", "green", "glass",
    "solar", "concrete", "regolith", "light", "yellow", "black", "foil", "silver", "brushed", "cladding", "plates",
    "deck", "grating", "tiles", "quilt", "rubber", "rust", "hazard", "asphalt", "grass", "leaves",
)

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
}
_FUNCS = {
    "sqrt": math.sqrt, "min": min, "max": max, "abs": abs, "round": round, "floor": math.floor, "ceil": math.ceil,
    "sin": lambda d: math.sin(math.radians(d)), "cos": lambda d: math.cos(math.radians(d)),
}


def evaluate(expression: Any, names: dict[str, float]) -> float:
    """Arithmetic only: nothing a recipe contains can run code."""
    if isinstance(expression, bool) or expression is None:
        raise CortexaError("A size is missing.")
    if isinstance(expression, (int, float)):
        value = float(expression)
    else:
        text = str(expression)
        if len(text) > 200:
            raise CortexaError("That formula is too long.")

        def walk(n: ast.AST) -> Any:
            match n:
                case ast.Expression(body=b):
                    return walk(b)
                case ast.Constant(value=v) if isinstance(v, (int, float)) and not isinstance(v, bool):
                    return v
                case ast.Name(id=name) if name == "pi":
                    return math.pi
                case ast.Name(id=name) if name in names:
                    return names[name]
                case ast.Name(id=name):
                    raise CortexaError(f"“{name}” is not one of this design's sizes.")
                case ast.BinOp(left=a, op=op, right=b) if type(op) in _OPS:
                    x, y = walk(a), walk(b)
                    if isinstance(op, ast.Pow) and abs(y) > 8:
                        raise CortexaError("That power is too large.")
                    return _OPS[type(op)](x, y)
                case ast.UnaryOp(op=op, operand=a) if type(op) in _OPS:
                    return _OPS[type(op)](walk(a))
                case ast.Call(func=ast.Name(id=f), args=args, keywords=[]) if f in _FUNCS:
                    return _FUNCS[f](*[walk(a) for a in args])
            raise CortexaError(f"Cannot work out “{text}”.")

        try:
            value = float(walk(ast.parse(text, mode="eval")))
        except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError) as e:
            raise CortexaError(f"Cannot work out “{text}”.") from e
    if not math.isfinite(value) or abs(value) > 1e7:
        raise CortexaError("A size came out far too large.")
    return value


def values(recipe: dict[str, Any], overrides: dict[str, float] | None = None) -> dict[str, float]:
    out: dict[str, float] = {}
    for key, p in recipe.get("parameters", {}).items():
        raw = (overrides or {}).get(key, p["value"])
        v = evaluate(raw, out)
        low, high = p.get("min"), p.get("max")
        if (low is not None and v < low) or (high is not None and v > high):
            raise CortexaError(f"{p.get('label', key)} must be between {low:g} and {high:g} {p.get('unit', '')}".strip() + ".")
        out[key] = v
    return out


def with_values(recipe: dict[str, Any], overrides: dict[str, float]) -> dict[str, Any]:
    out = copy.deepcopy(recipe)
    for k, v in overrides.items():
        if k in out.get("parameters", {}):
            out["parameters"][k]["value"] = float(v)
    values(out)
    return out


def resolve(recipe: dict[str, Any]) -> list[dict[str, Any]]:
    """Check a recipe and turn every expression into a number."""
    if recipe.get("schema_version") != SCHEMA_VERSION:
        raise CortexaError("This design was made by a different version of Cortexa.")
    names = values(recipe)
    features = recipe.get("features") or []
    if not features:
        raise CortexaError("There is nothing in this design yet.")
    if len(features) > 300:
        raise CortexaError("That is more shapes than one design can hold (300).")
    out, solids = [], 0
    for i, f in enumerate(features):
        kind = f.get("type")
        if kind not in SHAPES:
            raise CortexaError(f"Unknown shape “{kind}”.")
        size = {k: evaluate(f.get("size", {}).get(k, d), names) for k, (_, d) in SHAPES[kind].items()}
        for k, v in size.items():
            if v < 0 or (v == 0 and k not in MAY_BE_ZERO):
                raise CortexaError(f"{SHAPES[kind][k][0]} must be more than zero.")
        if kind == "prism":
            size["sides"] = float(min(24, max(3, round(size["sides"]))))
        if kind == "torus" and size["thickness"] >= size["radius"]:
            raise CortexaError("The tube of a ring must be thinner than the ring itself.")
        if kind == "box":
            size["edge"] = min(size["edge"], 0.499 * min(size["length"], size["width"], size["height"]))
        if kind == "bell" and size["throat"] >= size["radius"]:
            raise CortexaError("The throat of an engine bell must be narrower than its exit.")
        if kind == "truss" and size["height"] / size["bay"] > 100:
            raise CortexaError("That lattice has too many bays.")
        each = pieces(kind, size)
        at = [evaluate(x, names) for x in f.get("at", [0, 0, 0])]
        turn = [evaluate(x, names) for x in f.get("turn", [0, 0, 0])]
        repeat = None
        if r := f.get("repeat"):
            n = int(evaluate(r.get("count", 1), names))
            if not 1 <= n <= 200:
                raise CortexaError("Copies must be between 1 and 200.")
            repeat = {"kind": r["kind"], "count": n}
            if r["kind"] == "ring":
                repeat["angle"] = evaluate(r.get("angle", 360), names)
            elif r["kind"] in ("row", "grid"):
                repeat["step"] = [evaluate(x, names) for x in r.get("step", [1, 0, 0])]
                if r["kind"] == "grid":
                    m = int(evaluate(r.get("count2", 1), names))
                    if not 1 <= m <= 200:
                        raise CortexaError("Copies must be between 1 and 200.")
                    repeat["count2"], n = m, n * m
                    repeat["step2"] = [evaluate(x, names) for x in r.get("step2", [0, 1, 0])]
            else:
                raise CortexaError("Copies can be made in a row, a grid or a ring.")
            solids += n * each
        else:
            solids += each
        if solids > 6000:
            raise CortexaError("That is too many copies for one design.")
        op = f.get("op", "add")
        if op not in ("add", "cut"):
            raise CortexaError("A shape can be added or cut away.")
        if op == "cut" and i == 0:
            raise CortexaError("The first shape cannot be a cut; there is nothing to cut from.")
        look = f.get("look", "white")
        out.append({"id": f.get("id", f"f{i + 1}"), "type": kind, "op": op, "size": size, "at": at, "turn": turn,
                    "repeat": repeat, "look": look if look in LOOKS else "white"})
    return out


def facts(recipe: dict[str, Any]) -> dict[str, Any]:
    """What a design declares about itself (mass, slope limit, thrust…), worked out from its sizes."""
    names = values(recipe)

    def go(v: Any) -> Any:
        if isinstance(v, dict):
            return {k: go(x) for k, x in v.items()}
        if isinstance(v, list):
            return [go(x) for x in v]
        if isinstance(v, str) and not v.startswith("'"):
            return evaluate(v, names)
        return v[1:] if isinstance(v, str) else v

    return go(recipe.get("facts", {}))


# -- the script, kept with every version so it is known exactly what was built ---

_CTOR = {
    "box": "block({length!r}, {width!r}, {height!r}, {edge!r})",
    "cylinder": "Solid.make_cylinder({radius!r}, {height!r})",
    "cone": "Solid.make_cone({radius!r}, {top_radius!r}, {height!r})",
    "sphere": "Solid.make_sphere({radius!r}, angle1=-90, angle2=90, angle3=360).moved(Location((0, 0, {radius!r})))",
    "dome": "Solid.make_sphere({radius!r}, angle1=0, angle2=90, angle3=360)",
    "torus": "Solid.make_torus({radius!r}, {thickness!r}).moved(Location((0, 0, {thickness!r})))",
    "prism": "prism({radius!r}, {sides:.0f}, {height!r})",
    "wedge": "wedge({length!r}, {width!r}, {height!r}, {top_length!r})",
    "nose": "nose({radius!r}, {top_radius!r}, {height!r})",
    "bell": "bell({radius!r}, {throat!r}, {height!r})",
    "dish": "dish({radius!r}, {depth!r})",
    "truss": "truss({length!r}, {width!r}, {height!r}, {bay!r}, {bar!r})",
    "pipe": "pipe({radius!r}, {length!r}, {height!r})",
    "rail": "rail({length!r}, {height!r})",
    "ring_rail": "ring_rail({radius!r}, {height!r})",
    "stairs": "stairs({length!r}, {width!r}, {height!r})",
    "wheel": "wheel({radius!r}, {width!r})",
}


def script(recipe: dict[str, Any]) -> str:
    lines = [
        "# Generated by Cortexa from a recipe. build123d, millimetre-free: 1 unit = 1 metre.",
        "from build123d import Location, Solid, Face, Wire, Vector",
        "from cortexa.workers.cad_shapes import bell, block, cut, dish, nose, pipe, place, prism, rail, ring_rail, stairs, truss, wedge, wheel",
        "", "parts = []  # (feature, look, solid)",
    ]
    for f in resolve(recipe):
        straight = f["type"] == "cone" and abs(f["size"]["radius"] - f["size"]["top_radius"]) < 1e-5  # the kernel refuses a cone that is none
        ctor = _CTOR["cylinder" if straight else f["type"]].format(**f["size"])
        lines.append(f"shape = {ctor}")
        lines.append(f"copies = place(shape, {f['at']!r}, {f['turn']!r}, {f['repeat']!r})")
        if f["op"] == "add":
            lines.append(f"parts += [({f['id']!r}, {f['look']!r}, s) for s in copies]")
        else:
            lines.append("parts = cut(parts, copies)")
    return "\n".join(lines) + "\n"


def blank() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION, "parameters": {},
        "features": [{"id": "f1", "type": "box", "op": "add", "size": {"length": 6, "width": 6, "height": 4},
                      "at": [0, 0, 0], "turn": [0, 0, 0], "look": "white", "repeat": None}],
        "facts": {},
    }
