"""Scanned materials for what is built and for ground seen up close (D-67).

They are free (CC0) and never claim to show the real place: everything drawn with them is labelled so.
Each arrives as several pictures and is kept as two: colour, and slope with roughness in one.
"""

from __future__ import annotations

import io
import json
import shutil
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from cortexa.core.errors import CortexaError, NotFound
from cortexa.core.files import write_whole
from cortexa.data import catalogue, downloads

SIZES = (2048, 1024, 512)
_ZIP = {"color": "Color.jpg", "normal": "NormalGL.jpg", "rough": "Roughness.jpg", "ao": "AmbientOcclusion.jpg", "holes": "Opacity.jpg"}


def linear(a: np.ndarray) -> np.ndarray:
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def shown(a: np.ndarray) -> np.ndarray:
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)


class Skins:
    def __init__(self, datasets: Path) -> None:
        self.datasets, self.folder = datasets, datasets / "skins"

    @staticmethod
    def wanted() -> list[dict[str, Any]]:
        return catalogue.of_kind("skin")

    def has(self, id: str) -> bool:
        return (self.folder / id / "about.json").exists()

    @property
    def ready(self) -> bool:
        return all(self.has(e["id"]) for e in self.wanted())

    def listing(self) -> dict[str, Any]:
        """What the engine needs to know of each installed material."""
        out = {}
        for e in self.wanted():
            if self.has(e["id"]):
                out[e["id"].removeprefix("skin-")] = json.loads((self.folder / e["id"] / "about.json").read_text())
        return out

    def picture(self, name: str, which: str, size: int) -> Path:
        e = catalogue.entry(f"skin-{name}")
        f = self.folder / e["id"] / f"{which}-{size}.jpg"
        if which not in ("c", "n") or size not in SIZES or not f.exists():
            raise NotFound("There is no such material.")
        return f

    def install(self, report: Callable[[float, str], None] = lambda *_: None) -> None:
        todo = [e for e in self.wanted() if not self.has(e["id"])]
        done, problems = 0, []
        with ThreadPoolExecutor(3) as pool:
            for e, problem in zip(todo, pool.map(self._try, todo), strict=True):
                done += 1
                report(done / len(todo), e["title"])
                if problem:
                    problems.append(problem)
        if problems:
            raise problems[0]

    def _try(self, e: dict[str, Any]) -> Exception | None:
        try:
            self._one(e)
        except (CortexaError, OSError, ValueError, KeyError, zipfile.BadZipFile) as x:
            return x
        return None

    def _one(self, e: dict[str, Any]) -> None:
        work = self.folder / f"{e['id']}.new"
        work.mkdir(parents=True, exist_ok=True)
        raw: dict[str, Path | bytes] = {}
        if a := e.get("archive"):
            f = work / "all.zip"
            downloads.fetch(a["url"], f, expected=a["sha256"])
            with zipfile.ZipFile(f) as z:
                names = set(z.namelist())
                raw = {role: z.read(a["prefix"] + end) for role, end in _ZIP.items() if a["prefix"] + end in names}
            f.unlink()
        else:
            for role, x in e["files"].items():
                f = work / f"{role}.jpg"
                downloads.fetch(x["url"], f, expected=x["sha256"])
                raw[role] = f
        pack(raw, work, grey=e["grey"], metres=e["metres"])
        for f in work.iterdir():
            if f.name not in {"about.json", *(f"{k}-{s}.jpg" for k in "cn" for s in SIZES)}:
                f.unlink()
        final = self.folder / e["id"]
        if final.exists():
            shutil.rmtree(final)
        work.rename(final)
        catalogue.note_installed(self.datasets, e["id"], sha256=(e.get("archive") or e["files"]["color"])["sha256"], file=f"skins/{e['id']}")


def _read(x: Path | bytes, mode: str) -> np.ndarray:
    im = Image.open(io.BytesIO(x) if isinstance(x, bytes) else x)
    if im.mode.startswith("I"):  # 16-bit greys
        return np.asarray(im, "f4")[..., None].repeat(3, 2)[..., : 3 if mode == "RGB" else 1].squeeze() / 65535
    return np.asarray(im.convert(mode).resize((SIZES[0], SIZES[0]), Image.Resampling.LANCZOS), "f4") / 255


def pack(raw: dict[str, Any], out: Path, *, grey: bool, metres: float) -> None:
    c = linear(_read(raw["color"], "RGB"))
    if "ao" in raw:
        c = c * (0.35 + 0.65 * _read(raw["ao"], "L"))[..., None]
    if grey:  # the look of the design gives the colour; the scan gives only its unevenness
        c = (c @ np.array([0.2126, 0.7152, 0.0722], "f4"))[..., None].repeat(3, 2)
    holes = "holes" in raw
    solid = _read(raw["holes"], "L") if holes else np.ones(c.shape[:2], "f4")
    mean = [float((c[..., k] * solid).sum() / solid.sum()) for k in range(3)]
    n = _read(raw["normal"], "RGB")
    rough = _read(raw["rough"], "L") if "rough" in raw else np.full(c.shape[:2], 0.6, "f4")
    n = np.dstack([n[..., 0], n[..., 1], rough])
    view = shown(c)
    if holes:
        view[..., 1] = solid
    for a, name in ((view, "c"), (n, "n")):
        whole = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype("u1"))
        for s in SIZES:
            b = io.BytesIO()
            (whole if s == SIZES[0] else whole.resize((s, s), Image.Resampling.BOX)).save(b, "JPEG", quality=91 if name == "c" else 93, subsampling=0 if name == "n" or holes else 2)
            write_whole(out / f"{name}-{s}.jpg", b.getvalue())
    write_whole(out / "about.json", json.dumps({"mean": mean, "rough": float(rough.mean()), "metres": metres, "holes": holes, "grey": grey}).encode())
