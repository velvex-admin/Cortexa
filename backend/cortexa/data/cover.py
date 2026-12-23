"""What the ground is on Earth: land, sea, lake, glacier or ice shelf."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.data import catalogue, downloads, shapes

WORDS = {
    "sea": "at sea", "ice": "on an ice sheet or glacier", "shelf": "on floating ice shelf", "lake": "on a lake",
    "land": "on land",
}


class Cover:
    def __init__(self, datasets: Path) -> None:
        self.folder = datasets / "cover"
        self._data: dict[str, list[tuple[np.ndarray, list[np.ndarray]]]] | None = None
        self._lock = threading.Lock()

    @property
    def ready(self) -> bool:
        return all((self.folder / f"{e['id']}.zip").exists() for e in catalogue.of_kind("cover"))

    def install(self, report: Any = lambda *_: None) -> None:
        todo = catalogue.of_kind("cover")
        for i, e in enumerate(todo):
            report(i / len(todo), e["title"])
            f = self.folder / f"{e['id']}.zip"
            if not f.exists():
                sha = downloads.fetch(e["url"], f)
                catalogue.note_installed(self.folder.parent, e["id"], sha256=sha, file=f"cover/{f.name}")

    def _load(self) -> dict[str, list[tuple[np.ndarray, list[np.ndarray]]]]:
        with self._lock:
            if self._data is None:
                out = {}
                for e in catalogue.of_kind("cover"):
                    polys = []
                    for rings in shapes.geometry(self.folder / f"{e['id']}.zip"):
                        if rings:
                            xy = np.concatenate(rings)
                            polys.append((np.concatenate([xy.min(0), xy.max(0)]), rings))
                    out[e["id"]] = polys
                self._data = out
            return self._data

    def at(self, lat: float, lon: float) -> str | None:
        """One of WORDS, or None when the outlines are not installed."""
        if not self.ready:
            return None
        data = self._load()

        def hit(id: str) -> bool:
            return any(b[0] <= lon <= b[2] and b[1] <= lat <= b[3] and shapes.inside(r, lon, lat) for b, r in data[id])

        if lat < -89:  # outlines close along the map's lower edge
            return "ice"
        if hit("cover-shelf"):
            return "shelf"
        if not hit("cover-land"):
            return "sea"
        if hit("cover-ice"):
            return "ice"
        return "lake" if hit("cover-lakes") else "land"
