"""Terrain: heights of the ground on Earth, the Moon and Mars, from several real sources.

Every world uses one tile scheme (D-54): latitude/longitude, 2 x 1 tiles at level 0.
A height tile is a 67 x 67 grid: 65 x 65 posts that land exactly on the tile's edges,
plus one extra ring so that slopes agree across neighbouring tiles.

Bytes: float32 lowest, float32 step, uint32 flags (1 = water mask follows), 67x67 uint16,
[67x67 uint8 water: 255 sea, 110 perhaps, 0 land]
"""

from __future__ import annotations

import io
import math
import re
import struct
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from cortexa.core.errors import NoData, Unavailable
from cortexa.data import catalogue, downloads, rowfile, shapes, tiling
from cortexa.core.files import write_whole
from cortexa.data.alone import Alone
from cortexa.data.remote import Missing, Remote
from cortexa.data.tilecache import TileCache

PERHAPS = 110  # out of 255; the shader in packages/engine knows this number
N = 65
GRID = N + 2
ICE_ZOOM = 11  # from this level on the web source shows the surface of the ice
MOST_PIECES = 64  # of a source, for one tile
ROWS = 100  # asked for at once from NOAA's server
STRIP = 8  # tiles fetched together from a row-by-row archive file: same requests, eight times the ground


def bilinear(a: np.ndarray, r: np.ndarray, c: np.ndarray, wrap: bool) -> np.ndarray:
    rows, cols = a.shape
    r = np.clip(r, 0, rows - 1)
    r0 = np.minimum(np.floor(r).astype(int), rows - 2)
    c0 = np.floor(c).astype(int)
    fr, fc = r - r0, c - c0
    if wrap:
        c1, c0 = (c0 + 1) % cols, c0 % cols
    else:
        c0 = np.clip(c0, 0, cols - 2)
        fc = np.clip(c - c0, 0, 1)
        c1 = c0 + 1
    top = a[r0, c0] * (1 - fc) + a[r0, c1] * fc
    low = a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c1] * fc
    return top * (1 - fr) + low * fr


class Heights:
    def __init__(self, datasets: Path, cache: TileCache, remote: Remote) -> None:
        self.folder = datasets / "terrain"
        self.cache, self.remote = cache, remote
        self._grids: dict[str, np.ndarray] = {}
        self._pyramids: dict[str, list[np.ndarray]] = {}
        self._sea: tuple[np.ndarray, np.ndarray, bool] | None = None
        self._alone, self._guard = Alone(), threading.Lock()
        self._absent: set[tuple[str, int, int, int]] = set()

    # -- which source ------------------------------------------------------------
    def sources(self, body: str) -> list[dict[str, Any]]:
        """Without those that can only be had whole and have not been fetched."""
        return [e for e in catalogue.of_kind("terrain") if e["body"] == body and (not e.get("only_whole") or self.remote.here(e["source"]["url"]))]

    def max_level(self, body: str, near: bool = True) -> int:
        """The finest level anywhere on a world; without `near`: the finest that covers all of it."""
        return max((s["levels"][1] for s in self.sources(body) if near or not self._part(s)), default=-1)

    def finest(self, body: str, lat: float, lon: float) -> int:
        """The finest level that is known at one place."""
        return max((e["levels"][1] for e in self._pick(body, 24, lat, lon)), default=-1)

    @staticmethod
    def _part(entry: dict[str, Any]) -> list[float] | None:
        """South, west, north, east of a source that covers only a part of its world and is finer there."""
        s = entry["source"]
        if s["type"] == "rows" and not s.get("everywhere"):
            return rowfile.box(s)
        limit = s.get("limit")
        return None if limit is None or not entry.get("finest") else [-90.0, -180.0, limit, 180.0] if limit < 0 else [limit, -180.0, 90.0, 180.0]

    def near(self, body: str) -> list[dict[str, Any]]:
        """Where the ground is known more finely than elsewhere, and down to which level."""
        return [{"box": b, "level": s["levels"][1]} for s in self.sources(body) if (b := self._part(s))]

    def _pick(self, body: str, z: int, lat: float, lon: float) -> list[dict[str, Any]]:
        """Best source first, then coarser ones that can stand in when it cannot be reached."""
        fit = []
        tall = wide = 180 / 2**z
        for s in self.sources(body):
            if s["levels"][0] > z:
                continue
            limit = s["source"].get("limit")
            if limit is not None and (lat > limit if limit < 0 else lat < limit):
                continue
            if s["source"]["type"] == "molaquads" and abs(lat) > 87.5:
                continue
            if s["source"]["type"] == "terrarium" and abs(lat) > 84.9:
                continue
            box = s["source"].get("box")
            if s["source"]["type"] == "rows" and not s["source"].get("everywhere"):
                south, west, north, east = rowfile.box(s["source"])
                if not (south < lat + tall / 2 and north > lat - tall / 2 and west < lon + wide / 2 and east > lon - wide / 2):
                    continue
            if box and not (box[1] <= lat - tall / 2 and lat + tall / 2 <= box[0] + 1e-9
                            and box[2] <= lon - wide / 2 and lon + wide / 2 <= box[3] + 1e-9):
                continue
            fit.append(s)
        return sorted(fit, key=lambda s: (z > s["levels"][1], -s.get("priority", 0), s["resolution_m"]))

    # -- local grids -----------------------------------------------------------------
    def local_path(self, entry: dict[str, Any]) -> Path:
        return self.folder / f"{entry['id']}.npy"

    def install(self, entry: dict[str, Any], progress: downloads.Progress = lambda _: None) -> None:
        """Download a small global grid once and keep it as a plain array."""
        out = self.local_path(entry)
        if out.exists():
            return
        s = entry["source"]
        if s["type"] == "opendap":
            return self._in_pieces(entry, out, progress)
        raw = out.with_suffix(".raw")
        sha = downloads.fetch(s["url"], raw, progress=progress, expected=entry.get("sha256"), patience=60)
        data = raw.read_bytes()
        if s["type"] == "polar":
            grid = np.frombuffer(data, s["dtype"]).reshape(s["size"], s["size"])  # kept in the steps of the file
        else:
            grid = np.frombuffer(data, s["dtype"]).reshape(s["rows"], s["cols"]) * s["scale"]
            grid = np.roll(grid, s["cols"] // 2, axis=1)  # 0–360° becomes −180–180°
        write_whole(out, lambda f: np.save(f, grid if s["type"] == "polar" else grid.astype("<f4")))
        raw.unlink()
        catalogue.note_installed(self.folder.parent, entry["id"], file=f"terrain/{out.name}", sha256=sha,
                                 bytes=out.stat().st_size)

    def _in_pieces(self, entry: dict[str, Any], out: Path, progress: downloads.Progress) -> None:
        """NOAA's server reads the rows from its own large file before it sends anything, which takes minutes for all of them at once. A
        hundred rows take seconds; what has arrived stays when the rest is interrupted."""
        s, parts = entry["source"], []
        first, step, last = (int(x) for x in re.search(r"\?z\[(\d+):(\d+):(\d+)\]", s["url"]).groups())  # type: ignore[union-attr]
        starts = range(0, s["rows"], ROWS)
        for i, row in enumerate(starts):
            rows = min(ROWS, s["rows"] - row)
            begin = first + row * step
            url = re.sub(r"\?z\[\d+:\d+:\d+\]", f"?z[{begin}:{step}:{min(begin + rows * step - 1, last)}]", s["url"])
            raw = out.with_suffix(f".raw{i}")
            if not raw.exists():
                downloads.fetch(url, raw, progress=lambda f, i=i: progress((i + f) / len(starts)))
            data = raw.read_bytes()
            mark = data.find(b"\nData:\n")
            if mark < 0 or len(data) < mark + 15 + 4 * rows * s["cols"] or struct.unpack_from(">I", data, mark + 7)[0] != rows * s["cols"]:
                raw.unlink()
                raise Unavailable("The terrain file arrived incomplete.")
            parts.append(np.frombuffer(data, ">f4", rows * s["cols"], mark + 15).reshape(rows, s["cols"]))
            progress((i + 1) / len(starts))
        write_whole(out, lambda f: np.save(f, np.concatenate(parts)[::-1].astype("<f4")))  # south first in the file
        for i in range(len(starts)):
            out.with_suffix(f".raw{i}").unlink(missing_ok=True)
        catalogue.note_installed(self.folder.parent, entry["id"], file=f"terrain/{out.name}", sha256=downloads.sha256(out), bytes=out.stat().st_size)

    def forget(self) -> None:
        """Look at the files afresh: one of them was set aside or replaced."""
        with self._guard:
            self._grids.clear()
        self._absent.clear()

    def _grid(self, entry: dict[str, Any]) -> np.ndarray:
        with self._guard:
            if entry["id"] not in self._grids:
                p = self.local_path(entry)
                if not p.exists():
                    raise Unavailable("The terrain for this world has not been downloaded yet.")
                self._grids[entry["id"]] = np.load(p, mmap_mode="r")
            return self._grids[entry["id"]]

    def _levels(self, entry: dict[str, Any]) -> list[np.ndarray]:
        """Averaged copies at half, quarter… size, so far-away views do not sparkle."""
        g = self._grid(entry)
        with self._guard:
            if entry["id"] not in self._pyramids:
                out = [g]
                while out[-1].shape[0] > 100:
                    a = np.asarray(out[-1])
                    out.append(a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean((1, 3)).astype("f4")
                               if a.shape[0] % 2 == 0 else a[:-1:2, ::2])
                    if out[-1].shape[0] % 2:
                        break
                self._pyramids[entry["id"]] = out
            return self._pyramids[entry["id"]]

    def _sample_local(self, entry: dict[str, Any], lat: np.ndarray, lon: np.ndarray, step: float) -> np.ndarray:
        levels = self._levels(entry)
        north, south, west, east = entry["source"].get("box") or (90, -90, -180, 180)
        native = (north - south) / levels[0].shape[0]
        k = min(len(levels) - 1, max(0, int(math.floor(math.log2(max(1.0, step / native))))))
        a = levels[k]
        r = (north - lat) / (north - south) * a.shape[0] - 0.5
        c = (lon - west) / (east - west) * a.shape[1] - 0.5
        return bilinear(a, r, c, wrap=east - west >= 360)

    # -- remote sources ----------------------------------------------------------------
    def _terrarium(self, entry: dict[str, Any], lat: np.ndarray, lon: np.ndarray, step: float) -> np.ndarray:
        """Web-Mercator tiles whose colours encode height."""
        la = np.radians(np.clip(lat, -85.05, 85.05))
        middle = math.cos(float(la.mean()))

        def window(zoom: int) -> tuple[np.ndarray, np.ndarray, int, int, int, int]:
            world = 256 * 2**zoom
            px = (lon + 180) / 360 * world - 0.5
            py = (1 - np.arcsinh(np.tan(la)) / math.pi) / 2 * world - 0.5
            return (px, py, math.floor(px.min() / 256), math.floor((px.max() + 1) / 256),
                    max(0, math.floor(py.min() / 256)), min(2**zoom - 1, math.floor((py.max() + 1) / 256)))

        # one mercator pixel no larger than the spacing of the posts
        zoom = min(14, max(0, math.ceil(math.log2(360 / (256 * step / middle)) - 0.25)))
        px, py, x0, x1, y0, y1 = window(zoom)
        cold = abs(float(lat.mean())) > 59 and zoom < ICE_ZOOM  # coarser levels of this source show the rock under the ice sheets
        if cold:
            fine = window(ICE_ZOOM)
            if (fine[3] - fine[2] + 1) * (fine[5] - fine[4] + 1) <= MOST_PIECES:
                zoom, cold = ICE_ZOOM, False
                px, py, x0, x1, y0, y1 = fine
        mosaic = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), "f4")
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                url = entry["source"]["url"].format(z=zoom, x=tx % 2**zoom, y=ty)
                a = np.asarray(Image.open(io.BytesIO(self.remote.get(url).content)).convert("RGB"), "f4")
                mosaic[(ty - y0) * 256:(ty - y0 + 1) * 256, (tx - x0) * 256:(tx - x0 + 1) * 256] = (
                    a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768)
        h = bilinear(mosaic, py - y0 * 256, px - x0 * 256, wrap=False)
        return self._on_ice(h, lat, lon, step) if cold else h

    def _on_ice(self, h: np.ndarray, lat: np.ndarray, lon: np.ndarray, step: float) -> np.ndarray:
        """The surface of the two ice sheets from the maps kept here, where the fine survey would cost thousands of pieces."""
        for entry in self.sources("earth"):
            box = entry["source"].get("box")
            if not box or not entry.get("local") or not self.local_path(entry).exists():
                continue
            east = (lon + 180) % 360 - 180
            inside = (lat <= box[0]) & (lat >= box[1]) & (east >= box[2]) & (east <= box[3])
            if inside.any():
                h = np.where(inside, self._sample_local(entry, lat, east, step), h)
        return h

    def _rows(self, url: str, shape: tuple[int, int], dtype: str, r: np.ndarray, c: np.ndarray, dense: bool) -> np.ndarray:
        """Bilinear samples from a row-by-row binary file on a server, reading only what is needed.

        `r` and `c` are pixel positions (r varies by row of the request, c by column).
        """
        rows, cols = shape
        if dense:  # the file is finer than we need: the nearest row and column will do
            need_r, need_c = np.clip(np.rint(r).astype(int), 0, rows - 1), np.clip(np.rint(c).astype(int), 0, cols - 1)
            wanted, first, last = sorted(set(need_r.tolist())), int(need_c.min()), int(need_c.max())
        else:
            base = np.clip(np.floor(r).astype(int), 0, rows - 2)
            wanted = sorted(set(base.tolist()) | {b + 1 for b in base.tolist()})
            first = int(np.clip(math.floor(c.min()), 0, cols - 2))
            last = int(np.clip(math.floor(c.max()) + 1, 1, cols - 1))
        size = np.dtype(dtype).itemsize
        spans = [((row * cols + first) * size, (last - first + 1) * size) for row in wanted]
        block = np.stack([np.frombuffer(b, dtype) for b in self.remote.ranges(url, spans)]).astype("f4")
        index = {row: i for i, row in enumerate(wanted)}
        if dense:
            wide = max(1, round(float(c[1] - c[0]))) if len(c) > 1 else 1  # the mean of the columns between, not one at random
            return ndimage.uniform_filter1d(block, wide, axis=1)[np.array([index[i] for i in need_r.tolist()])][:, need_c - first]
        ri = np.array([index[b] for b in base.tolist()]) + (np.clip(r, 0, rows - 1) - base)
        rr, cc = np.meshgrid(ri, np.clip(c - first, 0, last - first), indexing="ij")
        return bilinear(block, rr, cc, wrap=False)

    def _archive(self, entry: dict[str, Any], lat: np.ndarray, lon: np.ndarray, step: float) -> np.ndarray:
        """Cylindrical archive files. `lat` and `lon` are the axes of a regular grid."""
        s = entry["source"]
        if s["type"] == "grid":
            ppd = s["rows"] / 180
            turn = np.floor(lon / 360)  # the file runs from 0 to 360: what lies on either side of its edge is read apart
            return np.hstack([self._rows(s["url"], (s["rows"], s["cols"]), s["dtype"], (90 - lat) * ppd - 0.5,
                                         (lon[turn == t] - 360 * t) * ppd - 0.5, step > 1.25 / ppd)
                              for t in np.unique(turn)]) * s["scale"]
        ppd = s["ppd"]
        out = np.empty((len(lat), len(lon)), "f4")
        dlat, dlon = (15, 30) if s["type"] == "quads" else (44, 90)
        east = lon % 360
        tops = [90 - 15 * i for i in range(12)] if s["type"] == "quads" else [88, 44, 0, -44]
        row_top = np.array([max(t for t in tops if t - dlat <= max(-90 if dlat == 15 else -88, min(v, tops[0]))
                                and t > v - 1e-12 or t == tops[-1]) for v in lat])
        col_left = (np.floor(east / dlon) * dlon).astype(int)
        for top in sorted(set(row_top.tolist())):
            for left in sorted(set(col_left.tolist())):
                ri, ci = np.where(row_top == top)[0], np.where(col_left == left)[0]
                part = self._rows(self._quad_url(s, int(top), int(left)), (dlat * ppd, dlon * ppd), s["dtype"],
                                  (top - lat[ri]) * ppd - 0.5, (east[ci] - left) * ppd - 0.5, step > 1.25 / ppd)
                out[np.ix_(ri, ci)] = part * s["scale"]
        return out

    @staticmethod
    def _quad_url(s: dict[str, Any], top: int, left: int) -> str:
        def name(v: int) -> str:
            return f"{abs(v):02d}{'n' if v >= 0 else 's'}"

        if s["type"] == "quads":
            low, high = name(top - 15), name(top)
            if top <= 0:  # southern files name the edge farther from the equator first
                low, high = f"{abs(top - 15):02d}s", f"{abs(top):02d}s"
            return s["url"].format(lat=f"{low}_{high}", lon=f"{left:03d}_{left + 30:03d}")
        return s["url"].format(lat=name(top), lon=f"{left:03d}")

    def _polar(self, entry: dict[str, Any], lat: np.ndarray, lon: np.ndarray, step: float) -> np.ndarray:
        """Polar stereographic archive files around a lunar pole."""
        s = entry["source"]
        south = s["pole"] < 0
        gla, glo = np.meshgrid(np.radians(np.abs(lat)), np.radians(lon), indexing="ij")
        rho = 2 * 1737400.0 * np.tan((math.pi / 2 - gla) / 2) / s["pixel"]
        col = (s["size"] - 1) / 2 + rho * np.sin(glo)
        row = (s["size"] - 1) / 2 - rho * np.cos(glo) * (1 if south else -1)
        r0, r1 = max(0, math.floor(row.min())), min(s["size"] - 1, math.floor(row.max()) + 1)
        c0, c1 = max(0, math.floor(col.min())), min(s["size"] - 1, math.floor(col.max()) + 1)
        k = max(1, math.floor((r1 - r0) / 85))  # thin the rows when the window is large
        rows = list(range(r0, r1 + 1, k))
        if len(rows) < 2:
            rows = [r0, min(r0 + 1, s["size"] - 1)]
        if entry.get("local"):
            block = np.asarray(self._grid(entry)[rows, c0:c1 + 1]).astype("f4")
        else:
            size = np.dtype(s["dtype"]).itemsize
            spans = [((r * s["size"] + c0) * size, (c1 - c0 + 1) * size) for r in rows]
            block = np.stack([np.frombuffer(b, s["dtype"]) for b in self.remote.ranges(s["url"], spans)]).astype("f4")
        return bilinear(block, (row - r0) / k, col - c0, wrap=False) * s["scale"]

    def _sample(self, entry: dict[str, Any], lat: np.ndarray, lon: np.ndarray, step: float) -> np.ndarray:
        """Heights on the grid spanned by the axes `lat` and `lon`."""
        kind = entry["source"]["type"]
        if kind == "polar" and entry.get("local"):
            return self._polar(entry, lat, lon, step)
        if entry.get("local"):
            gla, glo = np.meshgrid(lat, lon, indexing="ij")
            return self._sample_local(entry, gla, glo, step)
        if kind == "terrarium":
            gla, glo = np.meshgrid(lat, lon, indexing="ij")
            return self._terrarium(entry, gla, glo, step)
        if kind == "polar":
            return self._polar(entry, lat, lon, step)
        if kind == "rows":
            got = rowfile.sample(self.remote, entry["source"], lat, (lon + 180) % 360 - 180 if entry["source"].get("everywhere") else lon, most=GRID * 2)
            if got is None:
                raise Missing
            return got
        return self._archive(entry, lat, lon, step)

    # -- the sea ------------------------------------------------------------------------
    @property
    def _outline(self) -> Path:
        return self.folder.parent / "cover" / "cover-land.zip"

    def _coast(self) -> tuple[np.ndarray, np.ndarray]:
        """Two world maps: where water may be sea, and where the ground is surely on the land side of the coast."""
        if self._sea is None or self._sea[2] != self._outline.exists():
            everywhere = np.ones((3, 3), bool)
            if self._outline.exists():
                rows, cols = 3600, 7200
                picture = Image.new("1", (cols, rows))
                pen = ImageDraw.Draw(picture)
                for rings in shapes.geometry(self._outline):
                    for i, r in enumerate(rings):
                        # the first ring is the coast; the ones after it are the waters it encloses
                        pen.polygon([((x + 180) / 360 * cols, (90 - y) / 180 * rows) for x, y in r], fill=int(i == 0))
                land = np.asarray(picture)
                sea = ~land
                marks, _ = ndimage.label(sea[840:1120, 4500:4720], everywhere)
                sea[840:1120, 4500:4720] &= marks != marks[120, 120]  # the Caspian lies 28 m lower than the ocean
                self._sea = ndimage.binary_dilation(sea, iterations=3), ndimage.binary_erosion(land), True
            else:
                g = np.asarray(self._grid(catalogue.entry("earth-etopo")))
                marks, _ = ndimage.label(g < 0, everywhere)
                sizes = np.bincount(marks.ravel())
                sizes[0] = 0
                sea = marks == sizes.argmax()
                self._sea = ndimage.binary_dilation(sea, iterations=2), np.zeros_like(sea), False
        return self._sea[0], self._sea[1]

    def _is_sea(self, h: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Which of these heights are the sea, and which may be: noisy surveys put the water by the shore
        a few metres up, and there the engine lets the colour of the picture decide.
        The maps give the sea as zero, a little above it, or the depth of its bed."""
        sea, land = self._coast()
        rows, cols = sea.shape
        r = np.clip(((90 - lat) / 180 * rows).astype(int), 0, rows - 1)
        c = ((lon + 180) / 360 * cols).astype(int) % cols
        # some surveys level the water by the shore to one height a little above zero; no ground is that flat
        even = (h < 4) & (ndimage.maximum_filter(h, 3) - ndimage.minimum_filter(h, 3) < 0.02)
        wet = (h <= 0.5) | (ndimage.binary_dilation(even) & (h < 4))
        wet |= ndimage.binary_closing(np.pad(wet, 2, "edge"), np.ones((3, 3), bool), 2)[2:-2, 2:-2] & (h < 2)  # seams between surveys
        near = sea[r, c] & (~land[r, c] | (h > -0.7))
        return near & wet, near & ~wet & (h < 6)

    def sea_floor(self, lat: float, lon: float) -> tuple[float, float, dict[str, Any]] | None:
        """Height of the bed of the sea (negative), the width of ground it is averaged over, and the source; None on land."""
        entry = catalogue.entry("earth-terrarium")
        try:
            at = np.array([[lat]]), np.array([[lon]])
            h, wide = float(self._terrarium(entry, *at, 180 / 2**9 / (N - 1))[0, 0]), 600.0
        except (Unavailable, Missing):
            entry, wide = catalogue.entry("earth-etopo"), 11000.0
            h = float(self._sample_local(entry, np.array([[lat]]), np.array([[lon]]), 0.1)[0, 0])
        return (h, wide, entry) if h < 0 else None

    # -- tiles ----------------------------------------------------------------------------
    def tile(self, body: str, z: int, x: int, y: int, here: bool = False) -> tuple[bytes, str] | None:
        """Encoded tile and the catalogue entry it came from; None where no finer data exists.
        With `here` only what lies on this computer already is used, and nothing is asked of a server."""
        if not tiling.exists(z, x, y) or z > self.max_level(body):
            return None
        north, west, tall, wide = tiling.box(z, x, y)
        choices = self._pick(body, z, north - tall / 2, west + wide / 2)
        problem: Exception | None = None
        for entry in choices:
            if entry["levels"][1] < z and not (entry["id"] == "earth-etopo" and z <= 8):
                break  # only a coarser source is left: let the engine keep what it has
            if here and not entry.get("local"):
                if hit := self.cache.get(self._name(entry), z, x, y):
                    return hit[0], entry["id"]
                continue
            try:
                return self._tile_from(entry, z, x, y), entry["id"]
            except Missing:
                continue
            except Unavailable as e:
                problem = e
        if problem:
            raise problem
        return None

    def _name(self, entry: dict[str, Any]) -> str:
        kind = ("-tide" if self._outline.exists() else "-rough") if entry["body"] == "earth" else ""
        return f"ground{kind}:{entry['id']}"  # tiles kept from before the sea was level are left behind

    def _tile_from(self, entry: dict[str, Any], z: int, x: int, y: int) -> bytes:
        name = self._name(entry)
        if hit := self.cache.get(name, z, x, y):
            return hit[0]
        if (name, z, x, y) in self._absent:
            raise Missing
        strip = 1
        if entry["source"]["type"] in ("grid", "quads", "molaquads", "rows") and not entry.get("local"):
            strip = max(1, min(STRIP, int(45 / tiling.box(z, x, y)[3])))
        first = x // strip * strip
        with self._alone((name, z, first, y)):
            if hit := self.cache.get(name, z, x, y):
                return hit[0]
            north, west, tall, wide = tiling.box(z, first, y)
            step, across = tall / (N - 1), wide / (N - 1)
            lat = np.clip(north - (np.arange(GRID) - 1) * step, -90, 90)
            lon = west + (np.arange(strip * (N - 1) + 3) - 1) * across
            h = self._sample(entry, lat, lon, step)
            if not np.isfinite(h[:, (x - first) * (N - 1):(x - first) * (N - 1) + GRID]).all():
                self._absent.add((name, z, x, y))  # looked at once: this source has nothing there
                raise Missing
            answer = b""
            for i in range(strip):
                a, b = i * (N - 1), i * (N - 1) + GRID
                if not np.isfinite(h[:, a:b]).all():
                    continue  # this neighbour reaches beyond what was measured
                data = self._encode(entry["body"], h[:, a:b], lat, lon[a:b])
                if not entry.get("local"):
                    self.cache.put(name, z, first + i, y, data, "application/octet-stream")
                if first + i == x:
                    answer = data
        return answer

    def _encode(self, body: str, h: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> bytes:
        water = b""
        if body == "earth" and h.min() < 6:
            gla, glo = np.meshgrid(lat, (lon + 180) % 360 - 180, indexing="ij")
            sure, perhaps = self._is_sea(h, gla, glo)
            if sure.any() or perhaps.any():
                h = np.where(sure, 0.0, h)  # the surface of the sea, not its bed
                water = (sure * 255 + perhaps * PERHAPS).astype("u1").tobytes()
        low, high = float(h.min()), float(h.max())
        step = max((high - low) / 65535, 1e-4)
        q = np.rint((h - low) / step).astype("<u2")
        return struct.pack("<ffI", low, step, 1 if water else 0) + q.tobytes() + water

    @staticmethod
    def decode(data: bytes) -> np.ndarray:
        low, step, _ = struct.unpack_from("<ffI", data)
        return np.frombuffer(data, "<u2", GRID * GRID, 12).reshape(GRID, GRID) * step + low

    # -- heights at a spot -------------------------------------------------------------------
    def patch(self, body: str, lat: float, lon: float, span_m: float, radius: float, n: int = 9, enough: float = 0.0) -> dict[str, Any]:
        """Heights on a small square around a spot, from the finest tiles that exist there: rows from north to south,
        columns from west to east, at equal distances on the ground. So it is right at the poles too, where degrees are not.
        `enough`: metres between two measured points that suffice; finer tiles are then not fetched."""
        if not self.sources(body):
            raise NoData("There is no terrain map of this world.")
        away = np.linspace(-span_m / 2, span_m / 2, n)
        east, north = np.meshgrid(away, -away)
        la, lo = math.radians(lat), math.radians(lon)
        up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
        e = np.array([-math.sin(lo), math.cos(lo), 0.0])
        p = up * radius + east[..., None] * e + north[..., None] * np.cross(up, e)
        lats, lons = np.degrees(np.arctan2(p[..., 2], np.hypot(p[..., 0], p[..., 1]))), np.degrees(np.arctan2(p[..., 1], p[..., 0]))
        problem: Exception | None = None
        top = self.max_level(body)
        while enough and top > 0 and 180 / 2 ** (top - 1) / (N - 1) * math.radians(1) * radius <= enough:
            top -= 1
        for z in range(top, -1, -1):
            try:
                h, source = self._from_tiles(body, z, lats, lons)
            except Unavailable as x:
                problem = x
                continue
            if h is not None:
                return {"lat": lats, "lon": lons, "height": h, "source": source,
                        "spacing_m": 180 / 2**z / (N - 1) * math.radians(1) * radius}
        raise problem or NoData("There is no terrain here.")

    def scattered(self, body: str, lat: np.ndarray, lon: np.ndarray, z: int, here: bool = False, unreached: list[int] | None = None) -> np.ndarray:
        """Heights at any points, from tiles of one level; NaN where this level has none. Into `unreached` go the levels
        of which something exists but could not be fetched just now."""
        out = np.full(lat.shape, np.nan)
        rows = np.clip(((90 - lat) / 180 * 2**z).astype(int), 0, 2**z - 1)
        cols = np.empty_like(rows)
        for y in np.unique(rows):
            i, n = rows == y, tiling.columns(z, int(y))
            cols[i] = np.minimum(n - 1, ((lon[i] + 180) % 360 / 360 * n).astype(int))
        wanted = sorted(set(zip(rows.tolist(), cols.tolist(), strict=True)))

        def one(key: tuple[int, int]) -> tuple[tuple[int, int], np.ndarray | None]:
            try:
                t = self.tile(body, z, key[1], key[0], here)
            except Unavailable:
                t = None
                if unreached is not None:
                    unreached.append(z)
            return key, None if t is None else self.decode(t[0])

        if here or len(wanted) < 3:
            tiles = map(one, wanted)
        else:
            with ThreadPoolExecutor(6) as pool:
                tiles = list(pool.map(one, wanted))
        for (y, x), h in tiles:
            if h is None:
                continue
            i = (rows == y) & (cols == x)
            north, west, tall, wide = tiling.box(z, x, y)
            out[i] = bilinear(h, (north - lat[i]) / tall * (N - 1) + 1, ((lon[i] - west) % 360) / wide * (N - 1) + 1, wrap=False)
        return out

    def _from_tiles(self, body: str, z: int, lats: np.ndarray, lons: np.ndarray) -> tuple[np.ndarray | None, str]:
        out, source = np.empty(lats.shape), ""
        tiles: dict[tuple[int, int], np.ndarray] = {}
        if lats.size > 1000:  # a large square: its tiles are fetched side by side, and first one, which tells whether this level exists here at all
            wanted = sorted({tiling.at(z, float(la), float(lo)) for la, lo in zip(lats.ravel(), lons.ravel(), strict=True)})
            if self.tile(body, z, *wanted[0]) is None:
                return None, ""
            with ThreadPoolExecutor(6) as pool:
                for got in pool.map(lambda q: self.tile(body, z, *q), wanted[1:]):
                    if got is None:
                        return None, ""
        for i in np.ndindex(lats.shape):
            la, lo = float(lats[i]), float(lons[i])
            x, y = tiling.at(z, la, lo)
            if (x, y) not in tiles:
                t = self.tile(body, z, x, y)
                if t is None:
                    return None, ""
                source = t[1]
                tiles[x, y] = self.decode(t[0])
            north, west, tall, wide = tiling.box(z, x, y)
            out[i] = bilinear(tiles[x, y], np.array((north - la) / tall * (N - 1) + 1), np.array(((lo - west) % 360) / wide * (N - 1) + 1), wrap=False)
        return out, source
