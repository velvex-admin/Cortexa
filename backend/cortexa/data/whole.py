"""Large files of the archives, fetched whole for a computer with room for them (D-94).

Without them the same ground is shown: it is then read piece by piece over the connection. With them it is there at once, also without a
connection. A few surveys lie on servers that do not bear many small requests; those can only be had whole.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from cortexa.core.errors import CortexaError, NotFound
from cortexa.data import catalogue, downloads, rowfile
from cortexa.data.tilecache import SPARE

Tell = Callable[..., None]


def files(e: dict[str, Any]) -> list[tuple[str, int]]:
    """Address and size of every file of an entry."""
    s = e["source"]
    size = np.dtype(s["dtype"]).itemsize if "dtype" in s else 0
    if s["type"] == "rows":
        return [(s["url"], rowfile.length(s))]
    if s["type"] == "polar":
        return [(s["url"], s["size"] ** 2 * size)]
    if s["type"] == "grid":
        return [(s["url"], s["rows"] * s["cols"] * size)]
    from cortexa.data.heights import Heights

    if s["type"] == "quads":
        return [(Heights._quad_url(s, 90 - 15 * i, 30 * k), 15 * 30 * s["ppd"] ** 2 * size) for i in range(12) for k in range(12)]
    if s["type"] == "molaquads":
        return [(Heights._quad_url(s, top, 90 * k), 44 * 90 * s["ppd"] ** 2 * size) for top in (88, 44, 0, -44) for k in range(4)]
    return []


class Whole:
    def __init__(self, folder: Path, tell: Tell) -> None:
        self.folder, self._tell = folder, tell
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.now: dict[str, Any] | None = None
        self.problem: dict[str, str] = {}

    @staticmethod
    def packs() -> dict[str, dict[str, Any]]:
        """What can be fetched: one pack for a place or a whole world, with all the entries that show it."""
        out: dict[str, dict[str, Any]] = {}
        for e in [*catalogue.of_kind("terrain"), *catalogue.of_kind("imagery")]:
            if not (name := e.get("pack")):
                continue
            p = out.setdefault(f"{e['body']}:{name}", {"name": name, "body": e["body"], "group": e.get("group", "place"), "entries": [], "files": {}})
            p["entries"].append(e)
            p["files"].update(files(e))
        return out

    def _have(self, url: str) -> int:
        f = self.folder / url.rsplit("/", 1)[1]
        part = f.with_name(f.name + ".part")
        return f.stat().st_size if f.exists() else part.stat().st_size if part.exists() else 0

    def _whole(self, url: str) -> bool:
        return (self.folder / url.rsplit("/", 1)[1]).exists()

    def describe(self) -> list[dict[str, Any]]:
        out = []
        for id, p in self.packs().items():
            size, have = sum(p["files"].values()), sum(self._have(u) for u in p["files"])
            state = "here" if all(self._whole(u) for u in p["files"]) else "fetching" if self.now and self.now["id"] == id else "part" if have else "none"
            finest = {k: min((e["resolution_m"] for e in p["entries"] if e["kind"] == k), default=None) for k in ("terrain", "imagery")}
            out.append({"id": id, "name": p["name"], "body": p["body"], "group": p["group"], "bytes": size, "have": have, "state": state, "heights_m": finest["terrain"],
                        "pictures_m": finest["imagery"], "only_whole": any(e.get("only_whole") for e in p["entries"]), "problem": self.problem.get(id),
                        "sources": sorted({e["publisher"] for e in p["entries"]})})
        return out

    def start(self, id: str) -> None:
        p = self.packs().get(id)
        if not p:
            raise NotFound("There is no such area.")
        if self._thread and self._thread.is_alive():
            raise CortexaError("Another area is being fetched. Wait for it, or stop it.", status=409)
        self.folder.mkdir(parents=True, exist_ok=True)
        missing = sum(n - self._have(u) for u, n in p["files"].items() if not self._whole(u))
        free = downloads.free(self.folder)
        if missing > free - SPARE:
            raise CortexaError(f"This takes {missing / 1e9:,.1f} GB more. The disk has {free / 1e9:,.1f} GB free, of which {SPARE / 1e9:,.1f} GB stay free for the rest.")
        self.problem.pop(id, None)
        self._stop = threading.Event()
        self.now = {"id": id, "name": p["name"], "done": 0, "bytes": sum(p["files"].values()), "left_s": None}
        self._thread = threading.Thread(target=self._run, args=(id, p), daemon=True, name="whole")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(35)

    def remove(self, id: str) -> int:
        """Delete the files of a pack that no other fetched pack needs. The ground is then read over the connection again."""
        packs = self.packs()
        if id not in packs:
            raise NotFound("There is no such area.")
        if self.now and self.now["id"] == id:
            self.stop()
        others = {u for k, p in packs.items() if k != id and all(self._whole(u) for u in p["files"]) for u in p["files"]}
        freed = 0
        for url in packs[id]["files"]:
            if url not in others:
                freed += downloads.forget(self.folder / url.rsplit("/", 1)[1])
        return freed

    def _run(self, id: str, p: dict[str, Any]) -> None:
        assert self.now
        total, before = self.now["bytes"], sum(self._have(u) for u in p["files"])
        began, told = time.monotonic(), 0.0
        try:
            for url, size in p["files"].items():
                if self._whole(url):
                    continue
                others = sum(self._have(u) for u in p["files"] if u != url)

                def step(have: int, others: int = others) -> None:
                    nonlocal told
                    if (t := time.monotonic()) - told > 0.7:
                        told, done = t, others + have
                        speed = (done - before) / max(t - began, 0.1)
                        self.now = {"id": id, "name": p["name"], "done": done, "bytes": total, "left_s": (total - done) / speed if speed > 0 else None}
                        self._tell("whole", **self.now)

                if not downloads.large(url, self.folder / url.rsplit("/", 1)[1], size, self._stop, step):
                    break
        except Exception as e:  # what has arrived stays, and the rest can be fetched later
            self.problem[id] = getattr(e, "message", str(e))
        finally:
            self.now = None
            self._tell("whole", id=id, over=True)
