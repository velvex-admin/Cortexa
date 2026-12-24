"""A small, exact GLB writer and reader. glTF is metres and Y-up; the workshop is Z-up."""

from __future__ import annotations

import json
import struct
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError

# base colour, metallic, roughness, emissive strength
LOOK_MATERIALS: dict[str, dict[str, Any]] = {
    "white": {"c": (0.86, 0.87, 0.88), "m": 0.0, "r": 0.55},
    "grey": {"c": (0.45, 0.47, 0.50), "m": 0.1, "r": 0.7},
    "dark": {"c": (0.09, 0.10, 0.12), "m": 0.2, "r": 0.6},
    "steel": {"c": (0.62, 0.65, 0.69), "m": 0.9, "r": 0.38},
    "gold": {"c": (0.95, 0.66, 0.24), "m": 1.0, "r": 0.3},
    "copper": {"c": (0.72, 0.36, 0.20), "m": 0.9, "r": 0.4},
    "orange": {"c": (0.90, 0.36, 0.08), "m": 0.0, "r": 0.6},
    "red": {"c": (0.65, 0.09, 0.07), "m": 0.0, "r": 0.6},
    "blue": {"c": (0.08, 0.22, 0.55), "m": 0.0, "r": 0.5},
    "green": {"c": (0.14, 0.36, 0.17), "m": 0.0, "r": 0.8},
    "glass": {"c": (0.55, 0.75, 0.85), "m": 0.1, "r": 0.08, "a": 0.42},
    "solar": {"c": (0.03, 0.05, 0.16), "m": 0.6, "r": 0.22},
    "concrete": {"c": (0.52, 0.51, 0.48), "m": 0.0, "r": 0.95},
    "regolith": {"c": (0.36, 0.33, 0.30), "m": 0.0, "r": 1.0},
    "light": {"c": (1.0, 0.86, 0.62), "m": 0.0, "r": 0.5, "e": (1.0, 0.78, 0.45)},
    "yellow": {"c": (0.80, 0.50, 0.03), "m": 0.0, "r": 0.55},
    "black": {"c": (0.018, 0.019, 0.021), "m": 0.0, "r": 0.6},
    "foil": {"c": (0.93, 0.60, 0.20), "m": 1.0, "r": 0.25},
    "silver": {"c": (0.80, 0.81, 0.83), "m": 1.0, "r": 0.22},
    "brushed": {"c": (0.55, 0.56, 0.58), "m": 1.0, "r": 0.35},
    "cladding": {"c": (0.62, 0.65, 0.67), "m": 0.3, "r": 0.5},
    "plates": {"c": (0.50, 0.52, 0.55), "m": 0.9, "r": 0.4},
    "deck": {"c": (0.22, 0.23, 0.24), "m": 0.8, "r": 0.5},
    "grating": {"c": (0.42, 0.43, 0.44), "m": 0.8, "r": 0.5},
    "tiles": {"c": (0.03, 0.03, 0.034), "m": 0.0, "r": 0.7},
    "quilt": {"c": (0.80, 0.79, 0.76), "m": 0.0, "r": 0.85},
    "rubber": {"c": (0.03, 0.03, 0.03), "m": 0.0, "r": 0.9},
    "rust": {"c": (0.36, 0.17, 0.09), "m": 0.4, "r": 0.8},
    "hazard": {"c": (0.75, 0.55, 0.04), "m": 0.0, "r": 0.55},
    "grass": {"c": (0.11, 0.20, 0.05), "m": 0.0, "r": 0.95},
    "leaves": {"c": (0.05, 0.13, 0.03), "m": 0.0, "r": 0.8},
    "asphalt": {"c": (0.085, 0.085, 0.088), "m": 0.0, "r": 0.95},
}


def _material(look: str) -> dict[str, Any]:
    k = LOOK_MATERIALS.get(look, LOOK_MATERIALS["white"])
    m: dict[str, Any] = {
        "name": look,
        "pbrMetallicRoughness": {
            "baseColorFactor": [*k["c"], k.get("a", 1.0)], "metallicFactor": k["m"], "roughnessFactor": k["r"],
        },
    }
    if "a" in k:
        m |= {"alphaMode": "BLEND", "doubleSided": True}
    if "e" in k:
        m["emissiveFactor"] = list(k["e"])
    return m


def write(groups: dict[Any, tuple[np.ndarray, ...]], *, z_up: bool = True,
          extras: dict[str, Any] | None = None) -> bytes:
    """`groups`: look, or look and the part it belongs to -> (positions n×3, normals n×3, triangles m×3, place on the unrolled surface in metres n×2, steps of detail)."""
    doc: dict[str, Any] = {
        "asset": {"version": "2.0", "generator": "Cortexa"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}], "meshes": [{"primitives": []}], "materials": [], "accessors": [],
        "bufferViews": [], "buffers": [{}],
    }
    if extras:
        doc["asset"]["extras"] = extras
    blob = bytearray()

    def view(data: np.ndarray, target: int) -> int:
        while len(blob) % 4:
            blob.append(0)
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": data.nbytes, "target": target})
        blob.extend(data.tobytes())
        return len(doc["bufferViews"]) - 1

    for key, (pos, nor, tri, *more) in groups.items():
        if len(tri) == 0:
            continue
        look, belongs = key if isinstance(key, tuple) else (key, None)
        if z_up:
            pos = pos[:, [0, 2, 1]] * (1, 1, -1)
            nor = nor[:, [0, 2, 1]] * (1, 1, -1)
        pos, nor = pos.astype("<f4"), nor.astype("<f4")
        wide = len(pos) > 65535
        idx = tri.reshape(-1).astype("<u4" if wide else "<u2")
        a = doc["accessors"]
        a.append({"bufferView": view(pos, 34962), "componentType": 5126, "count": len(pos), "type": "VEC3",
                  "min": [float(x) for x in pos.min(0)], "max": [float(x) for x in pos.max(0)]})
        a.append({"bufferView": view(nor, 34962), "componentType": 5126, "count": len(nor), "type": "VEC3"})
        a.append({"bufferView": view(idx, 34963), "componentType": 5125 if wide else 5123, "count": len(idx),
                  "type": "SCALAR"})
        n = len(a)
        places, more_facts = {}, {}
        if len(more) > 1 and more[1]:  # parts come largest first: [weight in metres, how many corners are at least that heavy]
            more_facts = {"extras": {"steps": more[1]}}
        if belongs:
            more_facts = {"extras": {**more_facts.get("extras", {}), "belongs": belongs}}
        if more:
            uv = more[0].astype("<f4")
            a.append({"bufferView": view(uv, 34962), "componentType": 5126, "count": len(uv), "type": "VEC2"})
            places = {"TEXCOORD_0": n}
        doc["materials"].append(_material(look))
        doc["meshes"][0]["primitives"].append(
            {"attributes": {"POSITION": n - 3, "NORMAL": n - 2, **places}, "indices": n - 1, "material": len(doc["materials"]) - 1, **more_facts})
    if not doc["accessors"]:
        raise CortexaError("There is nothing to show in this design.")
    while len(blob) % 4:
        blob.append(0)
    doc["buffers"][0]["byteLength"] = len(blob)
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(blob)
    return b"".join([struct.pack("<4sII", b"glTF", 2, total), struct.pack("<I4s", len(text), b"JSON"), text,
                     struct.pack("<I4s", len(blob), b"BIN\0"), bytes(blob)])


def read_header(data: bytes) -> dict[str, Any]:
    try:
        magic, version, _ = struct.unpack_from("<4sII", data)
        size, kind = struct.unpack_from("<I4s", data, 12)
        if magic != b"glTF" or version != 2 or kind != b"JSON":
            raise ValueError
        return json.loads(data[20:20 + size])
    except (struct.error, ValueError) as e:
        raise CortexaError("This is not a GLB file that Cortexa can read.") from e


def bounds(doc: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, int]:
    """Bounding box in glTF axes and triangle count, through every node's transform."""
    low, high, triangles = np.full(3, np.inf), np.full(3, -np.inf), 0
    nodes, meshes, acc = doc.get("nodes", []), doc.get("meshes", []), doc.get("accessors", [])

    def matrix(n: dict[str, Any]) -> np.ndarray:
        if "matrix" in n:
            return np.array(n["matrix"], float).reshape(4, 4).T
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m = np.eye(4)
        m[:3, :3] = r * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0))
        return m

    def walk(i: int, parent: np.ndarray, depth: int) -> None:
        nonlocal low, high, triangles
        if depth > 64:
            raise CortexaError("This model is nested too deeply.")
        n = nodes[i]
        m = parent @ matrix(n)
        if "mesh" in n:
            for p in meshes[n["mesh"]]["primitives"]:
                a = acc[p["attributes"]["POSITION"]]
                lo, hi = np.array(a["min"], float), np.array(a["max"], float)
                corners = np.array([[(lo, hi)[(c >> k) & 1][k] for k in range(3)] for c in range(8)])
                world = corners @ m[:3, :3].T + m[:3, 3]
                low, high = np.minimum(low, world.min(0)), np.maximum(high, world.max(0))
                triangles += (acc[p["indices"]]["count"] if "indices" in p else a["count"]) // 3
        for c in n.get("children", []):
            walk(c, m, depth + 1)

    scene = doc.get("scenes", [{}])[doc.get("scene", 0)] if doc.get("scenes") else {}
    try:
        for i in scene.get("nodes", range(len(nodes))):
            walk(i, np.eye(4), 0)
    except (KeyError, IndexError, TypeError) as e:
        raise CortexaError("This model is damaged or incomplete.") from e
    if not np.isfinite(low).all():
        raise CortexaError("This model has no shapes in it.")
    return low, high, triangles
