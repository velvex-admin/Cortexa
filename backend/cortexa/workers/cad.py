"""The geometry worker (D-21): the only place the geometry kernel is ever loaded.

Stays running and answers one request per line. If the kernel crashes or hangs, only this
process is lost; the back end starts another.
"""

from __future__ import annotations

import json
import re
import math
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any

import numpy as np


def _load() -> dict[str, Any]:
    import build123d
    from importlib.metadata import version

    return {"build123d": version("build123d"), "kernel": "OCCT via nanocct " + version("nanocct"), "module": build123d}


def _faces(solid: Any, tolerance: float) -> list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray | None]]:
    """Triangles face by face: smooth across a curved face, crisp at its edges.

    Curved faces also carry where each point lies on the unrolled surface, in metres; flat ones get that later.
    """
    from build123d import GeomType
    from nanocct.BRep import BRep_Tool
    from nanocct.BRepAdaptor import BRepAdaptor_Surface
    from nanocct.TopLoc import TopLoc_Location

    out, faces = [], solid.faces()
    box = solid.bounding_box().size
    slim = sorted((box.X, box.Y, box.Z))[1] < 0.16
    angle = 0.8 if slim or len(faces) == 26 else 0.3  # thin bars and rounded edges need few corners
    if len(faces) == 1 and faces[0].geom_type == GeomType.TORUS and sorted((box.X, box.Y, box.Z))[0] < 0.25:
        angle, tolerance = 0.5, max(tolerance, 0.012)
    if len(faces) == 26:
        tolerance = max(tolerance, min(box.X, box.Y, box.Z) * 0.05)
    solid.mesh(tolerance, angle)
    for face in faces:
        v, t = face.tessellate(tolerance, angle)
        if not t:
            continue
        p = np.array([(q.X, q.Y, q.Z) for q in v])
        i = np.array(t)
        flat = np.cross(p[i[:, 1]] - p[i[:, 0]], p[i[:, 2]] - p[i[:, 0]])
        acc = np.zeros_like(p)
        for k in range(3):
            np.add.at(acc, i[:, k], flat)
        length = np.linalg.norm(acc, axis=1, keepdims=True)
        n = acc / np.where(length > 0, length, 1)
        uv = None
        if face.geom_type != GeomType.PLANE:
            poly = BRep_Tool.Triangulation_s(face.wrapped, TopLoc_Location())
            if poly is not None and poly.HasUVNodes() and poly.NbNodes() == len(p):
                q = np.array([(w.X(), w.Y()) for w in (poly.UVNode(j) for j in range(1, len(p) + 1))])
                s = BRepAdaptor_Surface(face.wrapped)
                match face.geom_type:
                    case GeomType.CYLINDER:
                        a, b = s.Cylinder().Radius(), 1.0
                    case GeomType.CONE:
                        c = s.Cone()
                        a, b = abs(c.RefRadius() + float(q[:, 1].mean()) * math.sin(c.SemiAngle())), 1.0
                    case GeomType.SPHERE:
                        a = b = s.Sphere().Radius()
                    case GeomType.TORUS:
                        a, b = s.Torus().MajorRadius(), s.Torus().MinorRadius()
                    case _:  # turned outlines: the long way round, then up
                        a = float(np.hypot(p[:, 0], p[:, 1]).mean())
                        q[:, 1], b = p[:, 2], 1.0
                # a pattern must meet itself when it has gone all the way round
                a = max(a, 1e-3)
                a = max(1, round(2 * math.pi * a / 0.5)) * 0.5 / (2 * math.pi) if a > 0.3 else a
                uv = q * (a, b)
        out.append((p, n, i, uv))
    return out


def _mesh(solid: Any, tolerance: float, known: dict[int, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """The same shape standing in many places is worked out once."""
    from nanocct.TopLoc import TopLoc_Location

    w = solid.wrapped
    key = hash(w.Located(TopLoc_Location()))
    if key not in known:
        base = type(solid)(w.Located(TopLoc_Location()))
        known[key] = (base, _faces(base, tolerance))
    t = w.Location().Transformation()
    turn = np.array([[t.Value(r, c) for c in (1, 2, 3)] for r in (1, 2, 3)])
    shift = np.array([t.Value(r, 4) for r in (1, 2, 3)])
    pos, nor, tri, uvs, n = [], [], [], [], 0
    for p, m, i, uv in known[key][1]:
        p, m = p @ turn.T + shift, m @ turn.T
        if uv is None:  # flat: measured on the face itself, upright where it can be
            f = m[0]
            up = np.array([0.0, 0, 1]) - f * f[2] if abs(f[2]) < 0.8 else np.array([0.0, 1, 0]) - f * f[1]
            up /= np.linalg.norm(up)
            uv = np.stack([p @ np.cross(up, f), p @ up], 1)
        pos.append(p)
        nor.append(m)
        tri.append(i + n)
        uvs.append(uv)
        n += len(p)
    if not pos:
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 2))
    return np.concatenate(pos), np.concatenate(nor), np.concatenate(tri), np.concatenate(uvs)


STEPS = (0.03, 0.06, 0.12, 0.25, 0.5, 1.0, 2.0)  # metres


def _weight(mesh: tuple[np.ndarray, ...]) -> float:
    """How much a part contributes to the picture: the side of a square as large as its average outline."""
    p, t = mesh[0], mesh[2]
    area = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1).sum() / 2 if len(t) else 0.0
    return float(np.sqrt(area / 4))


COMES_OFF = re.compile(r"(stage\d+|booster|nose|cargo|wing|leg|tower|shield|back|inner)_")  # parts that leave or unfold on the way


def _groups(parts: list[tuple[str, str, Any]], size: float) -> dict[Any, Any]:
    """Shapes of one look together, except that what comes off in flight is kept apart."""
    tolerance = max(0.002, min(0.05, size / 1500))
    by: dict[Any, list[Any]] = {}
    known: dict[int, Any] = {}
    for id, look, s in parts:
        apart = COMES_OFF.match(id)
        by.setdefault((look, apart[1]) if apart else look, []).append(_mesh(s, tolerance, known))
    out = {}
    for look, ms in by.items():
        ms = sorted(((_weight(m), m) for m in ms), key=lambda x: -x[0])
        weights, ms = [w for w, _ in ms], [m for _, m in ms]
        ends = np.cumsum([m[2].size for m in ms])
        steps = [[w, int(ends[n - 1]) if n else 0] for w in STEPS if (n := sum(x >= w for x in weights)) < len(ms)]
        offs = np.cumsum([0] + [len(m[0]) for m in ms[:-1]])
        out[look] = (np.concatenate([m[0] for m in ms]), np.concatenate([m[1] for m in ms]),
                     np.concatenate([m[2] + o for m, o in zip(ms, offs, strict=True)]), np.concatenate([m[3] for m in ms]), steps)
    return out


def _properties(solids: list[Any], *, union: bool) -> dict[str, Any]:
    from build123d import Compound

    boxes = [s.bounding_box() for s in solids]
    low = [min(getattr(b.min, a) for b in boxes) for a in "XYZ"]
    high = [max(getattr(b.max, a) for b in boxes) for a in "XYZ"]
    note = ""
    whole = solids
    if union and len(solids) > 1:
        if len(solids) <= 80:
            joined = solids[0].fuse(*solids[1:])
            whole = list(joined.solids()) if hasattr(joined, "solids") else [joined]
        else:
            note = "Where shapes overlap, the overlap is counted twice."
    volume = sum(s.volume for s in whole)
    centre = [sum(s.volume * getattr(s.center(), a) for s in whole) / volume for a in "XYZ"] if volume else [0, 0, 0]
    _ = Compound
    return {
        "volume_m3": volume, "area_m2": sum(s.area for s in whole), "centre_m": centre,
        "box_low_m": low, "box_high_m": high, "size_m": [h - l for l, h in zip(low, high, strict=True)],
        "solids": len(whole), "note": note,
    }


def build(request: dict[str, Any], out: Path) -> dict[str, Any]:
    from build123d import Compound, export_brep, export_step

    from cortexa.geometry import glb, recipe

    text = recipe.script(request["recipe"])
    scope: dict[str, Any] = {}
    exec(compile(text, "recipe", "exec"), scope)  # text is generated from checked numbers only
    parts = scope["parts"]
    if not parts:
        raise ValueError("Everything was cut away.")
    solids = [s for _, _, s in parts]
    properties = _properties(solids, union=not request.get("preview"))
    (out / "display.glb").write_bytes(glb.write(_groups(parts, max(properties["size_m"]))))
    if not request.get("preview"):
        whole = Compound(children=[]) if False else Compound(solids)
        export_brep(whole, str(out / "shape.brep"))
        export_step(_in_mm(whole), str(out / "shape.step"))
        (out / "script.py").write_text(text)
    return {"properties": properties}


def _in_mm(shape: Any) -> Any:
    """STEP files are in millimetres by custom; the workshop is in metres. Converted here only."""
    return shape.scale(1000.0)


def import_step(request: dict[str, Any], out: Path) -> dict[str, Any]:
    from build123d import Compound, export_brep
    from build123d import import_step as read

    from cortexa.geometry import glb

    shape = read(request["path"]).scale(0.001)
    solids = list(shape.solids())
    warnings = []
    if not solids:
        faces = list(shape.faces())
        if not faces:
            raise ValueError("There are no shapes in this file.")
        warnings.append("This file holds surfaces, not solids, so it has no volume.")
        m = _groups([("import", "steel", shape)], max(1e-3, _span(shape)))
        properties = {**_box(shape), "volume_m3": 0.0, "area_m2": shape.area, "solids": 0, "note": warnings[0]}
    else:
        properties = _properties(solids, union=False)
        m = _groups([("import", "steel", s) for s in solids], max(properties["size_m"]))
    (out / "display.glb").write_bytes(glb.write(m))
    export_brep(Compound(solids) if solids else shape, str(out / "shape.brep"))
    return {"properties": properties, "warnings": warnings}


def _box(shape: Any) -> dict[str, Any]:
    b = shape.bounding_box()
    low, high = [b.min.X, b.min.Y, b.min.Z], [b.max.X, b.max.Y, b.max.Z]
    return {"box_low_m": low, "box_high_m": high, "size_m": [h - l for l, h in zip(low, high, strict=True)],
            "centre_m": [(l + h) / 2 for l, h in zip(low, high, strict=True)]}


def _span(shape: Any) -> float:
    return max(_box(shape)["size_m"])


def export(request: dict[str, Any], out: Path) -> dict[str, Any]:
    from build123d import export_step, export_stl, import_brep

    shape = import_brep(request["path"])
    if request["format"] == "step":
        export_step(_in_mm(shape), str(out / "export.step"))
    else:
        export_stl(_in_mm(shape), str(out / "export.stl"), tolerance=0.5, angular_tolerance=0.2)
    return {}


def tank(request: dict[str, Any], out: Path) -> dict[str, Any]:
    """A plain check that the kernel works, for the self-test."""
    from build123d import Solid

    return {"volume": Solid.make_cylinder(2, 5).volume}


OPERATIONS = {"build": build, "import_step": import_step, "export": export, "selftest": tank}


def main() -> None:
    # Libraries may print; keep the answer channel private.
    answers = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)
    started = time.monotonic()
    info = _load()
    stamp = {k: v for k, v in info.items() if k != "module"}
    answers.write(json.dumps({"ready": True, "stamp": stamp, "seconds": time.monotonic() - started}) + "\n")
    for line in sys.stdin:
        request = json.loads(line)
        try:
            out = Path(request["out"])
            data = OPERATIONS[request["op"]](request, out)
            reply = {"ok": True, "stamp": stamp, **data}
        except Exception as e:
            traceback.print_exc()
            text = getattr(e, "message", None) or str(e) or type(e).__name__
            reply = {"ok": False, "message": text}
        answers.write(json.dumps(reply) + "\n")


if __name__ == "__main__":
    main()
