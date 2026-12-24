"""Designs: the Hangar's ready-made structures, the owner's own, and imported models (D-22, D-24, D-50)."""

from __future__ import annotations

import json
import re
import tempfile
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

import numpy as np

from cortexa import __version__
from cortexa.core.errors import CortexaError
from cortexa.core.jsonio import digest
from cortexa.core.settings import PROGRAM_ROOT
from cortexa.geometry import glb, recipe
from cortexa.geometry.client import GeometryClient
from cortexa.registry import assets, events
from cortexa.registry.db import Database, Tx
from cortexa.registry.store import BlobStore

HANGAR = PROGRAM_ROOT / "hangar"
UNITS = {"m": 1.0, "mm": 0.001, "cm": 0.01, "in": 0.0254, "ft": 0.3048}
LARGEST = 250 * 1024 * 1024


class Designs:
    def __init__(self, db: Database, store: BlobStore, kernel: GeometryClient) -> None:
        self.db, self.store, self.kernel = db, store, kernel
        self._built: OrderedDict[str, tuple[dict[str, Any], dict[str, bytes]]] = OrderedDict()

    # -- the Hangar -----------------------------------------------------------------
    @staticmethod
    def hangar() -> list[dict[str, Any]]:
        items = [json.loads(f.read_text()) for f in HANGAR.glob("*.json")]
        return sorted(items, key=lambda i: i["order"])

    @staticmethod
    def hangar_item(key: str) -> dict[str, Any]:
        f = HANGAR / f"{key}.json"
        if not re.fullmatch(r"[a-z0-9-]+", key) or not f.exists():
            raise CortexaError("That is not in the Hangar.")
        return json.loads(f.read_text())

    # -- building shapes ----------------------------------------------------------------
    def build(self, r: dict[str, Any], *, preview: bool = False) -> tuple[dict[str, Any], dict[str, bytes]]:
        """Shape and figures for a recipe. The same recipe is only worked out once."""
        key = digest({"r": r, "p": preview, "v": __version__})
        if key in self._built:
            self._built.move_to_end(key)
            return self._built[key]
        recipe.resolve(r)
        facts = recipe.facts(r)
        answer, files = self.kernel.call("build", recipe=r, preview=preview, timeout=45 if preview else 120)
        properties = {**answer["properties"], "facts": facts, "sizes": recipe.values(r)}
        size = properties["size_m"]
        facts.setdefault("footprint_m", [size[0], size[1]])
        facts.setdefault("height_m", properties["box_high_m"][2])
        if not facts.get("mass_kg"):
            density = float(r.get("density_kg_m3") or 300)
            facts["mass_kg"] = properties["volume_m3"] * density
            facts["mass_from"] = f"volume × {density:g} kg/m³"
        out = {"properties": properties, "stamp": {**answer["stamp"], "cortexa": __version__}}
        self._built[key] = (out, files)
        while len(self._built) > 40:
            self._built.popitem(last=False)
        return out, files

    def _commit(self, tx: Tx, asset_id: str, r: dict[str, Any], built: tuple[dict[str, Any], dict[str, bytes]], *,
                parent_id: str | None, message: str, derived_from_id: str | None = None) -> dict[str, Any]:
        info, files = built
        return assets.commit(
            tx, self.store, asset_id=asset_id, parent_id=parent_id, asset_class="parametric", recipe=r,
            properties=info["properties"], stamp=info["stamp"], message=message, derived_from_id=derived_from_id,
            files={
                "recipe.json": ("recipe", json.dumps(r, sort_keys=True).encode()), "build.py": ("script", files["script.py"]),
                "shape.brep": ("brep", files["shape.brep"]), "display.glb": ("display", files["display.glb"]),
            })

    def hangar_version(self, key: str, sizes: dict[str, float] | None = None) -> dict[str, Any]:
        """The stored version of a Hangar item at these sizes, made the first time it is wanted."""
        item = self.hangar_item(key)
        r = recipe.with_values(item["recipe"], sizes or {})
        want = digest(r)
        with self.db.begin() as tx:
            row = tx.rows("asset", hangar_key=key)
            if row:
                for v in assets.versions(tx, row[0]["id"]):
                    if digest(v["recipe"]) == want and v["stamp"].get("cortexa") == __version__:
                        return v
        built = self.build(r)
        with self.db.begin() as tx:
            row = tx.rows("asset", hangar_key=key)
            a = row[0] if row else assets.create(tx, name=item["name"], kind=item["kind"], origin="hangar", project_id=None,
                                                 hangar_key=key, source="Cortexa generic design")
            last = assets.latest(tx, a["id"])
            v = self._commit(tx, a["id"], r, built, parent_id=last["id"] if last else None, message="Hangar")
            return tx.need("asset_version", v["id"])

    # -- the owner's own designs -----------------------------------------------------------
    def new(self, *, project_id: str, name: str, kind: str = "structure", start: str | None = None,
            sizes: dict[str, float] | None = None) -> dict[str, Any]:
        """A new design with a draft to work on: from one block, from a Hangar item or from another version."""
        derived = None
        if start is None:
            r = recipe.blank()
        elif start.startswith("version:"):
            with self.db.begin() as tx:
                v = tx.need("asset_version", start[8:])
                derived, r = v["id"], v["recipe"]
                kind = tx.need("asset", v["asset_id"])["kind"]
            if r is None:
                raise CortexaError("An imported model has no recipe to start from.")
        else:
            item = self.hangar_item(start)
            r, kind = recipe.with_values(item["recipe"], sizes or {}), item["kind"]
        with self.db.begin() as tx:
            a = assets.create(tx, name=name, kind=kind, origin="owner", project_id=project_id,
                              source=f"started from {start}" if start else "")
            assets.save_draft(tx, a["id"], r, None)
            if derived:
                assets.save_draft(tx, a["id"], {**r, "derived_from": derived}, None)
        return a

    def put(self, *, project_id: str, asset_id: str | None, name: str, kind: str, recipe: dict[str, Any], message: str = "") -> dict[str, Any]:
        """Save a finished recipe as a new design, or as the next version of one."""
        built = self.build(recipe)
        with self.db.begin() as tx:
            if asset_id:
                last = assets.latest(tx, tx.need("asset", asset_id)["id"])
                if name.strip():
                    tx.update("asset", asset_id, name=name.strip())
            else:
                asset_id = assets.create(tx, name=name.strip() or "My rocket", kind=kind, origin="owner", project_id=project_id, source="the rocket works")["id"]
                last = None
            v = self._commit(tx, asset_id, recipe, built, parent_id=last["id"] if last else None, message=message)
            return tx.need("asset_version", v["id"])

    def save_version(self, asset_id: str, message: str = "") -> dict[str, Any]:
        with self.db.begin() as tx:
            d = tx.get("asset_draft", asset_id)
        if d is None:
            raise CortexaError("There is nothing new to save.")
        r = d["recipe"]
        derived = r.pop("derived_from", None)
        built = self.build(r)
        with self.db.begin() as tx:
            v = self._commit(tx, asset_id, r, built, parent_id=d["base_version_id"], message=message, derived_from_id=derived)
            tx.delete("asset_draft", asset_id)
        return v

    # -- models from elsewhere ----------------------------------------------------------------
    def bring_in(self, *, project_id: str, filename: str, content: bytes, unit: str | None, source: str,
                 mass_kg: float | None, up: str = "auto") -> dict[str, Any]:
        """Import a STEP, GLB or STL file. The original is stored untouched before anything else."""
        if len(content) > LARGEST:
            raise CortexaError("That file is larger than 250 MB.")
        suffix = Path(filename).suffix.lower()
        name = re.sub(r"[_-]+", " ", Path(filename).stem).strip() or "Imported model"
        warnings: list[str] = []
        if suffix in (".step", ".stp"):
            with tempfile.NamedTemporaryFile(suffix=".step") as f:
                f.write(content)
                f.flush()
                answer, files = self.kernel.call("import_step", path=f.name, timeout=180)
            cls, properties, stamp = "exact", answer["properties"], answer["stamp"]
            warnings = answer["warnings"]
            extra = {"display.glb": ("display", files["display.glb"]), "shape.brep": ("brep", files["shape.brep"])}
        elif suffix == ".glb":
            doc = glb.read_header(content)
            low, high, triangles = glb.bounds(doc)
            if any("uri" in b for b in doc.get("buffers", [])) or any("uri" in i and not i["uri"].startswith("data:") for i in doc.get("images", [])):
                raise CortexaError("This model keeps its parts in separate files. Save it as one self-contained GLB.")
            needs = set(doc.get("extensionsRequired", [])) - {"KHR_materials_unlit", "KHR_texture_transform", "KHR_mesh_quantization"}
            if needs:
                raise CortexaError(f"This model uses a feature Cortexa cannot show yet ({', '.join(sorted(needs))}).")
            size = high - low  # glTF is Y-up: width, height, depth
            cls, stamp = "mesh", {"reader": "Cortexa GLB"}
            properties = _mesh_figures([low[0], -high[2], low[1]], [high[0], -low[2], high[1]], triangles)
            if max(size) > 2000 or max(size) < 0.02:
                warnings.append(f"This model says it is {max(size):.3g} m across. Check its size.")
            extra = {"display.glb": ("display", content)}
        elif suffix == ".stl":
            if unit not in UNITS:
                raise CortexaError("An STL file does not say its unit. Choose one.", needs="unit")
            tri = _read_stl(content) * UNITS[unit]
            cls, stamp = "mesh", {"reader": "Cortexa STL", "unit": unit}
            flat = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            length = np.linalg.norm(flat, axis=1, keepdims=True)
            nor = np.repeat(flat / np.where(length > 0, length, 1), 3, axis=0)
            pos = tri.reshape(-1, 3)
            low, high = pos.min(0), pos.max(0)
            shift = np.array([-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2]])
            pos = pos + shift
            display = glb.write({"steel": (pos, nor, np.arange(len(pos)).reshape(-1, 3))})
            properties = _mesh_figures(list(low + shift), list(high + shift), len(tri))
            warnings.append(f"The file does not state its unit; you chose {unit}.")
            extra = {"display.glb": ("display", display)}
        else:
            raise CortexaError("Cortexa can bring in STEP, GLB and STL files.")
        size_m = properties["size_m"]
        facts: dict[str, Any] = {"footprint_m": [size_m[0], size_m[1]], "height_m": properties["box_high_m"][2]}
        if mass_kg:
            facts |= {"mass_kg": mass_kg, "mass_from": "entered by you"}
        elif properties.get("volume_m3"):
            facts |= {"mass_kg": properties["volume_m3"] * 300, "mass_from": "volume × 300 kg/m³"}
        properties |= {"facts": facts, "warnings": warnings}
        with self.db.begin() as tx:
            a = assets.create(tx, name=name, kind="mesh" if cls == "mesh" else "structure", origin="import",
                              project_id=project_id, source=source)
            v = assets.commit(tx, self.store, asset_id=a["id"], parent_id=None, asset_class=cls, recipe=None,
                              properties=properties, stamp={**stamp, "cortexa": __version__, "at": time.strftime("%Y-%m-%d")},
                              message=f"Imported from {filename}",
                              files={f"original{suffix}": ("original", content), **extra})
        return {**a, "version": v, "warnings": warnings}

    def set_facts(self, version_id: str, changes: dict[str, Any], message: str) -> dict[str, Any]:
        """Declare figures (mass, engines…) for a design. Versions never change, so this saves a new one."""
        with self.db.begin() as tx:
            v = tx.need("asset_version", version_id)
            files = {f["path"]: (f["role"], self.store.read(f["blob_hash"])) for f in tx.rows("version_file", version_id=version_id)
                     if f["role"] != "original"}
            originals = {f["path"]: (f["role"], self.store.read(f["blob_hash"])) for f in tx.rows("version_file", version_id=version_id, role="original")}
            p = json.loads(json.dumps(v["properties"]))
            p["facts"] = {**p.get("facts", {}), **changes}
            return assets.commit(tx, self.store, asset_id=v["asset_id"], parent_id=v["id"], asset_class=v["asset_class"],
                                 recipe={**v["recipe"], "facts": {**v["recipe"].get("facts", {}), **changes}} if v["recipe"] else None,
                                 properties=p, stamp=v["stamp"], message=message, files={**files, **originals})

    # -- sending out ------------------------------------------------------------------------------
    def export(self, version_id: str, kind: str) -> tuple[str, bytes, str]:
        with self.db.begin() as tx:
            v = tx.need("asset_version", version_id)
            a = tx.need("asset", v["asset_id"])
            roles = {f["role"]: f["blob_hash"] for f in tx.rows("version_file", version_id=version_id)}
        stem = re.sub(r"[^A-Za-z0-9]+", "-", a["name"]).strip("-").lower() or "design"
        stem = f"{stem}-v{v['number']}"
        if kind == "glb":
            out = (f"{stem}.glb", self.store.read(roles["display"]), "model/gltf-binary")
        elif kind in ("step", "stl"):
            if "brep" not in roles:
                raise CortexaError("This is a mesh. It has no exact shape to send out in that form.")
            with tempfile.NamedTemporaryFile(suffix=".brep") as f:
                f.write(self.store.read(roles["brep"]))
                f.flush()
                _, files = self.kernel.call("export", path=f.name, format=kind, timeout=120)
            out = (f"{stem}{'-mm' if kind == 'stl' else ''}.{kind}", files[f"export.{kind}"], f"model/{kind}")
        else:
            raise CortexaError("Cortexa can send out STEP, GLB and STL files.")
        with self.db.begin() as tx:
            events.record(tx, "version.exported", project_id=a["project_id"], subject_type="asset", subject_id=a["id"],
                          version_id=version_id, format=kind, file=out[0])
        return out


def _mesh_figures(low: list[float], high: list[float], triangles: int) -> dict[str, Any]:
    low, high = [float(x) for x in low], [float(x) for x in high]
    return {"box_low_m": low, "box_high_m": high, "size_m": [b - a for a, b in zip(low, high, strict=True)],
            "triangles": int(triangles), "note": "A mesh: it can be placed and flown, but its dimensions cannot be edited."}


def _read_stl(data: bytes) -> np.ndarray:
    if len(data) >= 84:
        n = int.from_bytes(data[80:84], "little")
        if n and len(data) >= 84 + 50 * n:
            rec = np.frombuffer(data, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
            return rec["v"].astype(float)
    found = re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data)
    if len(found) < 3 or len(found) % 3:
        raise CortexaError("This STL file is damaged.")
    return np.array(found, dtype="S32").astype(float).reshape(-1, 3, 3)
