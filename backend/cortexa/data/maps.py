"""Pictures of the ground: base maps kept on this computer, finer tiles streamed when wanted.

The engine asks for one simple thing — a 256-pixel picture of a tile — whatever the provider's
own arrangement is. Every answer names the catalogue entry it came from (A7).
"""

from __future__ import annotations

import io
import json
import math
import threading
import warnings
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

from cortexa.core.errors import NoData, NotFound, Unavailable
from cortexa.data import catalogue, downloads, rowfile, tiling
from cortexa.core.files import write_whole
from cortexa.data.alone import Alone
from cortexa.data.remote import Missing, Remote
from cortexa.data.tilecache import TileCache, TilePack

Image.MAX_IMAGE_PIXELS = 300_000_000
warnings.filterwarnings("ignore", message="Palette images with Transparency")  # harmless, and not for the owner's eyes
PX = 256
JPEG = "image/jpeg"
UNSEEN = (58, 58, 60)  # ground no camera has recorded is drawn in one flat grey
Report = Callable[[float], None]


def jpeg(im: Image.Image, quality: int = 88) -> bytes:
    out = io.BytesIO()
    im.convert("RGB").save(out, "JPEG", quality=quality)
    return out.getvalue()


def tinted(im: Image.Image, usual: list[float]) -> Image.Image:
    """The old colour maps of Mars are too dark and lean to purple. Hue: half from the map, half the usual colour of the ground;
    brightness: from the map, with the dark regions lifted."""
    a, weights = np.asarray(im.convert("RGB"), "f4"), np.array([0.3, 0.59, 0.11], "f4")
    light = np.maximum(a @ weights, 4)
    hue = np.array(usual, "f4") / (np.array(usual, "f4") @ weights)
    out = (0.45 * a / light[..., None] + 0.55 * hue) * (255 * (light / 255) ** 0.72)[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype("u1"))


def open_image(data: bytes) -> Image.Image:
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        return im
    except (OSError, SyntaxError) as e:
        raise Unavailable("The picture arrived damaged.") from e


@lru_cache
def _tones() -> dict[str, dict[str, Any]]:
    """Small tables worked out from the photographs once and for all (`tools/derive/photographs.py`)."""
    return json.loads((Path(__file__).parent / "tones.json").read_text())


class Maps:
    def __init__(self, datasets: Path, cache: TileCache, remote: Remote) -> None:
        self.datasets, self.cache, self.remote = datasets, cache, remote
        self._packs: dict[str, TilePack] = {}
        self._alone, self._making_clouds, self._guard = Alone(), Alone(150), threading.Lock()
        self._cutters = ThreadPoolExecutor(8, thread_name_prefix="cutters")

    # -- the layers of a world -----------------------------------------------------
    @staticmethod
    def layers(body: str, role: str = "color") -> list[dict[str, Any]]:
        found = [e for e in catalogue.of_kind("imagery") if e["body"] == body and e["role"] == role]
        return sorted(found, key=lambda e: e["levels"][0])

    def describe(self, body: str) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for role in ("color", "night", "clouds"):
            if ls := self.layers(body, role):
                out[role] = {"max_level": max(e["levels"][1] for e in ls if "areas" not in e),
                             "near": [a for e in ls for a in self._areas(e)], "layers": [
                    {k: e.get(k) for k in ("id", "title", "attribution", "licence", "landing", "period", "notes",
                                           "resolution_m", "levels", "areas", "product_type", "publisher", "retrieved")}
                    | {"class": catalogue.PRODUCT_TYPES[e["product_type"]], "ready": self._ready(e)} for e in ls]}
        return out

    @staticmethod
    def _areas(e: dict[str, Any]) -> list[dict[str, Any]]:
        """Where a layer has something, as south, west, north, east, and down to which level."""
        return [{"box": a, "level": e["levels"][1]} for a in e.get("areas", [])]

    def pack(self, id: str) -> TilePack:
        if id not in self._packs:
            self._packs[id] = TilePack(self.datasets / "maps" / f"{id}.v{tiling.EDITION}.tiles")
        return self._packs[id]

    def forget(self) -> None:
        """Look at the files afresh: one of them was set aside or replaced."""
        self._packs.clear()

    def _ready(self, e: dict[str, Any]) -> bool:
        return self.pack(e["id"]).exists if e.get("local") else self.remote.enabled

    # -- tiles ---------------------------------------------------------------------------
    def tile(self, body: str, role: str, z: int, x: int, y: int) -> tuple[bytes, str] | None:
        """JPEG bytes and the catalogue entry; None when nothing finer exists."""
        if not tiling.exists(z, x, y):
            raise NotFound("There is no such tile.")
        able = [e for e in self.layers(body, role) if e["levels"][0] <= z <= e["levels"][1]]
        for e in able:  # photographs from aircraft, where a country gives them away
            if "areas" in e and any(tiling.meets(z, x, y, a) for a in e["areas"]) and (data := self._streamed(e, z, x, y)):
                return data, e["id"]
        entry = next((e for e in able if "areas" not in e), None)
        if entry is None:
            return None
        if entry.get("local") or (entry.get("base_levels") and z <= entry["base_levels"][1]):
            data = self.pack(entry["id"]).get(z, x, y)
            if data:
                return data, entry["id"]
            if entry.get("local"):
                raise Unavailable("The base map of this world has not been downloaded yet.")
        data = self._streamed(entry, z, x, y)
        return (data, entry["id"]) if data else None

    def _streamed(self, e: dict[str, Any], z: int, x: int, y: int) -> bytes:
        name = "map:" + e["id"]
        if fades := e.get("fades_between"):
            name += "-faded"
            north, _, tall, _ = tiling.box(z, x, y)
            if min(abs(north), abs(north - tall)) >= fades[1]:
                return b""  # the global map is better there: keep it
        if hit := self.cache.get(name, z, x, y):
            return hit[0]
        with self._alone((name, z, x, y)):
            if hit := self.cache.get(name, z, x, y):
                return hit[0]
            im = self._fine(e, z, x, y)
            data = jpeg(im) if im else b""
            self.cache.put(name, z, x, y, data, JPEG)
        return data

    def _source(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        """One tile exactly as the provider cuts it (plain halving, no reduction)."""
        s = e["source"]
        try:
            if s["type"] == "wms":
                f = 180 / 2**z
                im = open_image(self.remote.get(f"{s['url']}&SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS={s['layers']}&STYLES=&SRS=EPSG:4326"
                                                f"&BBOX={-180 + x * f},{90 - (y + 1) * f},{-180 + (x + 1) * f},{90 - y * f}"
                                                f"&WIDTH={PX}&HEIGHT={PX}&FORMAT=image/png&TRANSPARENT=TRUE", seconds=25).content).convert("RGBA")
                a = np.asarray(im).copy()
                a[(a[..., :3].max(-1) < 3) | (a[..., :3].min(-1) > 253), 3] = 0
                return Image.fromarray(a)
            return open_image(self.remote.get(s["url"].format(z=z, x=x, y=y)).content)
        except Missing:
            return None

    def _window(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        """The provider's picture of one of our tiles, joined from several near the poles."""
        k = tiling.reduction(z, y)
        if k == 0:
            return self._source(e, z, x, y)
        # near a pole: read a coarser level so that at most four pictures are joined
        up = max(0, k - 2)
        s = z - up
        if s < e["levels"][0]:
            return None
        n = 2 ** (k - up)  # source tiles side by side
        parts = [self._source(e, s, x * n + i, y >> up) for i in range(n)]
        real = [p for p in parts if p]
        if not real:
            return None
        w, h = real[0].size
        joined = Image.new("RGBA", (w * n, h), (0, 0, 0, 0))
        for i, p in enumerate(parts):
            if p:
                joined.paste(p.convert("RGBA"), (i * w, 0))
        share = h / 2**up
        top = (y - ((y >> up) << up)) * share
        return joined.resize((w, h), Image.Resampling.BILINEAR, box=(0, top, w * n, top + share))

    # -- photographs from aircraft --------------------------------------------------------
    def _mercator(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        """One of our tiles from a provider that cuts the world the way web maps do. Unphotographed parts are left clear."""
        north, west, tall, wide = tiling.box(z, x, y)
        m = z + 1  # the same number of pixels per degree of longitude
        left, right = ((lon + 180) / 360 * 2**m for lon in (west, west + wide))
        top, bottom = ((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2**m for lat in (north, north - tall))
        x0, x1, y0, y1 = int(left), math.ceil(right - 1e-9), int(top), math.ceil(bottom - 1e-9)
        cells = [(i, j) for j in range(y0, y1) for i in range(x0, x1)]

        def one(c: tuple[int, int]) -> Image.Image | None:
            try:
                return open_image(self.remote.get(e["source"]["url"].format(z=m, x=c[0], y=c[1])).content).convert("RGBA")
            except Missing:
                return None

        out = Image.new("RGBA", ((x1 - x0) * PX, (y1 - y0) * PX), (0, 0, 0, 0))
        found = False
        for (i, j), im in zip(cells, self._cutters.map(one, cells), strict=True):
            if im is None:
                continue
            a = np.asarray(im).copy()
            rgb = a[..., :3]
            empty = (rgb.min(-1) >= 254) | (rgb.max(-1) <= 1)
            a[empty, 3] = 0
            if empty.mean() > 0.98:
                continue
            found = True
            out.paste(Image.fromarray(a).resize((PX, PX)) if im.size != (PX, PX) else Image.fromarray(a), ((i - x0) * PX, (j - y0) * PX))
        if not found:
            return None
        # within one tile the curvature of that projection is far below a pixel
        return out.resize((PX, PX), Image.Resampling.LANCZOS, box=((left - x0) * PX, (top - y0) * PX, (right - x0) * PX, (bottom - y0) * PX))

    def _aerial(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        im = self._mercator(e, z, x, y)
        if im is None:
            return None
        under = self._under(e["body"], z, x, y, e["levels"][0] - 1)
        if under is None:
            return None
        a = np.asarray(im, "f4")
        rgb = np.clip(a[..., :3] * self._tones(e, z, x, y), 0, 255)
        share = (a[..., 3:] / 255) ** 2
        return Image.fromarray((rgb * share + np.asarray(under, "f4") * (1 - share)).astype("u1"))

    def _tones(self, e: dict[str, Any], z: int, x: int, y: int) -> np.ndarray | float:
        """How much brighter and redder the satellite picture is than the photographs, some hundred metres around."""
        base = e["levels"][0] - 2
        ax, ay = self._up(z, x, y, z - base)
        key = ("tones", e["id"], ax, ay)
        with self._guard:
            keep = getattr(self, "_toned", None)
            if keep is None:
                keep = self._toned = {}
            got = keep.get(key)
        if got is None:
            photo, seen = self._mercator(e, base, ax, ay), self._under(e["body"], base, ax, ay, base)
            if photo is None or seen is None:
                return 1.0
            p = np.asarray(photo, "f4")
            w = p[..., 3:] / 255

            def soft(v: np.ndarray) -> np.ndarray:
                return np.dstack([np.asarray(Image.fromarray(v[..., c]).resize((24, 24), Image.Resampling.BOX).resize((PX, PX), Image.Resampling.BICUBIC)) for c in range(v.shape[2])])

            cover = np.maximum(soft(w), 0.02)
            mine, theirs = soft(p[..., :3] * w) / cover, soft(np.asarray(seen, "f4") * w) / cover
            got = np.where(cover > 0.1, 1 + (np.clip((theirs + 8) / (mine + 8), 0.55, 1.7) - 1) * 0.8, 1.0).astype("f2")
            with self._guard:
                if len(keep) > 60:
                    keep.clear()
                keep[key] = got
        box = self._crop(z, x, y, base, ax, ay)
        return np.dstack([np.asarray(Image.fromarray(got[..., c].astype("f4")).resize((PX, PX), Image.Resampling.BICUBIC, box=box)) for c in range(3)])

    # -- photographs from low orbits, whose ground is surveyed as well (D-94) ----------------
    def _photograph(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        """A grey photograph without the light of the day it was taken on, in the colour of the global map.

        The survey made from the same pictures knows how the ground leans, and the table `light` how much brighter it was, place by place, for
        each unit of slope towards the east and the north. So the light can be divided out, and every hour of the Sun is right afterwards. What
        is smaller than the survey can resolve keeps its own light and shade; ground that leaned away from the Sun, or lay in the shadow of
        something large, gets the mean tone of its surroundings, for nobody has seen it.
        """
        north, west, tall, wide = tiling.box(z, x, y)
        half = (np.arange(PX) + 0.5) / PX
        lat, lon = north - half * tall, west + half * wide
        grey = rowfile.sample(self.remote, e["source"], lat, lon)
        colour = self._under(e["body"], z, x, y, e["detail_over"]) if grey is not None else None
        if grey is None or colour is None:
            return None
        about = catalogue.entry(e["tones_from"]) if "tones_from" in e else e
        there, grey = np.isfinite(grey), np.nan_to_num(grey) / e.get("gain", 1.0)
        tone = np.maximum(self._table(about, "values", lat, lon), 12.0)
        lit = np.nan_to_num(self._light(about, lat, lon, tall / PX), nan=1.0)
        dark = ndimage.uniform_filter((there & (grey < 0.3 * np.clip(lit, 0.1, 1.0) * tone)).astype("f4"), max(3, round(24 / (tall / PX * math.radians(1) * e["source"]["radius"]))))
        # down to a tenth of the usual light the calculated and the photographed brightness agree (Apollo 12: 0.09 gives 0.12, 0.23 gives 0.26, 1.60 gives 1.65)
        seen = np.clip((lit - 0.08) / 0.12, 0, 1) * np.clip((0.75 - dark) / 0.25, 0, 1)
        flat = seen * np.clip(grey / (np.maximum(lit, 0.1) * tone), 0.05, 2.6) + (1 - seen)
        out = np.asarray(colour, "f4") * flat[..., None]
        if not there.all() and (beside := self._under(e["body"], z, x, y, about["levels"][0] - 1)) is not None:
            out = np.where(there[..., None], out, np.asarray(beside, "f4"))
        return Image.fromarray(np.clip(out, 0, 255).astype("u1"))

    def _light(self, e: dict[str, Any], lat: np.ndarray, lon: np.ndarray, step: float) -> np.ndarray:
        """How bright the ground was made by the way it leans, 1 for level ground; NaN where nothing is surveyed."""
        survey = catalogue.entry(e["relief"])["source"]
        metre = math.radians(1) * survey["radius"]
        gap = max(step * metre, survey["pixel"])
        across = (lon[-1] - lon[0]) * PX / (PX - 1)
        north, west = lat[0] + step / 2, lon[0] - across / PX / 2
        tall, wide = PX * step * metre, across * metre * math.cos(math.radians(float(lat.mean())))
        rows, cols = max(4, round(tall / gap)), max(4, round(wide / gap))
        r, c = (np.arange(-1, rows + 1) + 0.5) / rows, (np.arange(-1, cols + 1) + 0.5) / cols
        la, lo = north - r * tall / metre, west + c * across
        h = rowfile.sample(self.remote, survey, la, lo)
        if h is None:
            return np.full((PX, PX), np.nan)
        down, right = np.gradient(h, tall / rows, wide / cols)
        east, up = right[1:-1, 1:-1], -down[1:-1, 1:-1]
        k = [self._table(e, name, la[1:-1], lo[1:-1]) for name in ("east", "north")]
        lit = np.clip((1 + k[0] * east + k[1] * up) / np.sqrt(1 + east**2 + up**2), 0.0, 3.0)
        gone = np.isnan(lit)
        shown = np.asarray(Image.fromarray(np.where(gone, 1.0, lit).astype("f4")).resize((PX, PX), Image.Resampling.BICUBIC))
        return np.where(np.asarray(Image.fromarray(gone.astype("f4")).resize((PX, PX), Image.Resampling.BILINEAR)) > 0.01, np.nan, shown)

    @staticmethod
    def _table(e: dict[str, Any], name: str, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        """What the catalogue notes for every 600 m of a photograph: its mean brightness without the light, or what the light added."""
        t, (south, west, north, east) = _tones()[e["id"]], e["areas"][0]
        table = np.array(t[name], "f4").reshape(t["rows"], t["cols"])
        r = np.clip((north - lat) / (north - south) * t["rows"] - 0.5, 0, t["rows"] - 1)
        c = np.clip((lon - west) / ((east - west) % 360) * t["cols"] - 0.5, 0, t["cols"] - 1)
        return ndimage.map_coordinates(table, np.meshgrid(r, c, indexing="ij"), order=1, mode="nearest")

    # -- strips photographed in passing --------------------------------------------------
    def _fine(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        if e["source"]["type"] == "mercator":
            return self._aerial(e, z, x, y)
        if e["source"]["type"] == "rows":
            return self._photograph(e, z, x, y)
        im = self._window(e, z, x, y)
        if im is None:
            return None
        base_level = e.get("detail_over")
        if usual := e.get("tint"):
            return tinted(im, usual)
        if base_level is None:
            if im.mode in ("RGBA", "LA") and np.asarray(im.getchannel("A")).min() < 200:
                under = self._under(e["body"], z, x, y, e["levels"][0] - 1)
                if under is None:
                    return None
                im = im.convert("RGBA").resize((PX, PX))
                under.paste(im, (0, 0), im)
                return under
            return im
        return self._detail(e, im, z, x, y, base_level)

    def _detail(self, e: dict[str, Any], im: Image.Image, z: int, x: int, y: int, base: int) -> Image.Image | None:
        """Fine detail from this image, colour and overall brightness from the global map.

        Each pixel is the global map multiplied by (fine picture / the same picture blurred to the
        global map's own sharpness), so the two sources meet without a visible seam.
        """
        under = self._under(e["body"], z, x, y, base)
        if under is None:
            return None
        rgba = im.convert("RGBA")
        size = max(PX, rgba.size[0])
        a = np.asarray(rgba, "f4")
        grey, alpha = a[..., :3].mean(-1), a[..., 3] / 255
        blurred = self._ancestor_grey(e, z, x, y, base, size)
        if blurred is None:
            ok = alpha > 0.5
            blurred = np.full_like(grey, grey[ok].mean() if ok.any() else 128)
        ratio = np.clip((grey + 6) / (blurred + 6), 0.35, 2.2)
        ratio = 1 + (ratio - 1) * np.where((alpha > 0.8) & (grey > 1), 1, 0)
        if fades := e.get("fades_between"):  # towards the poles this camera saw little but long, hard shadows
            north, _, tall, _ = tiling.box(z, x, y)
            lat = np.abs(north - (np.arange(size) + 0.5) * tall / size)
            ratio = 1 + (ratio - 1) * np.clip((fades[1] - lat) / (fades[1] - fades[0]), 0, 1)[:, None]
        out = np.asarray(under.resize((size, size), Image.Resampling.BICUBIC), "f4") * ratio[..., None]
        return Image.fromarray(np.clip(out, 0, 255).astype("u1")).resize((PX, PX), Image.Resampling.LANCZOS) \
            if size > 512 else Image.fromarray(np.clip(out, 0, 255).astype("u1"))

    def _ancestor_grey(self, e: dict[str, Any], z: int, x: int, y: int, base: int, size: int) -> np.ndarray | None:
        first = max(base, 0)
        up = z - first
        ax, ay = self._up(z, x, y, up)
        key = ("grey", e["id"], first, ax, ay)
        with self._guard:
            keep = getattr(self, "_grey", None)
            if keep is None:
                keep = self._grey = {}
            got = keep.get(key)
        if got is None:
            im = self._window({**e, "levels": [0, e["levels"][1]]}, first, ax, ay)
            if im is None:
                return None
            a = np.asarray(im.convert("RGBA").resize((PX, PX)), "f4")
            got = a[..., :3].mean(-1)
            got[a[..., 3] < 128] = np.nan
            if np.isnan(got).all():
                return None
            got = np.where(np.isnan(got), np.nanmean(got), got)
            with self._guard:
                if len(keep) > 96:
                    keep.clear()
                keep[key] = got = got.astype("f2")
        box = self._crop(z, x, y, first, ax, ay)
        return np.asarray(Image.fromarray(got.astype("f4")).resize((size, size), Image.Resampling.BICUBIC, box=box), "f4")

    @staticmethod
    def _up(z: int, x: int, y: int, levels: int) -> tuple[int, int]:
        """The tile `levels` above that contains this one."""
        for i in range(levels):
            if tiling.reduction(z - i, y) == tiling.reduction(z - i - 1, y >> 1):
                x >>= 1
            y >>= 1
        return x, y

    @staticmethod
    def _crop(z: int, x: int, y: int, az: int, ax: int, ay: int) -> tuple[float, float, float, float]:
        n, w, tall, wide = tiling.box(z, x, y)
        an, aw, at, awide = tiling.box(az, ax, ay)
        left, top = (w - aw) / awide * PX, (an - n) / at * PX
        return left, top, min(PX, left + wide / awide * PX), min(PX, top + tall / at * PX)

    def _under(self, body: str, z: int, x: int, y: int, level: int) -> Image.Image | None:
        """What the coarser layers show here, enlarged."""
        level = min(level, z)
        ax, ay = self._up(z, x, y, z - level)
        got = self.tile(body, "color", level, ax, ay)  # when it cannot be reached just now, say so: "nothing here" would be kept for good
        if got is None:
            return self._under(body, z, x, y, level - 1) if level > 0 else None
        im = open_image(got[0]).convert("RGB")
        scale = im.size[0] / PX
        box = tuple(v * scale for v in self._crop(z, x, y, level, ax, ay))
        return im.resize((PX, PX), Image.Resampling.BICUBIC, box=box)  # type: ignore[arg-type]

    # -- base maps ---------------------------------------------------------------------------
    def base_layers(self) -> list[dict[str, Any]]:
        return [e for e in catalogue.of_kind("imagery") if e.get("local") or e.get("base_levels")]

    def install(self, e: dict[str, Any], report: Report = lambda _: None) -> None:
        """Fetch one world's whole map once and cut it into tiles on this computer."""
        pack = self.pack(e["id"])
        if pack.exists:
            return
        whole = self._whole(e, lambda f: report(f * 0.85))
        if usual := e.get("tint"):
            whole = tinted(whole, usual)
        top = (e.get("base_levels") or e["levels"])[1]
        tiles = []
        for z in range(top, -1, -1):
            for y in range(2**z):
                for x in range(tiling.columns(z, y)):
                    north, west, tall, wide = tiling.box(z, x, y)
                    w, h = whole.size
                    box = ((west + 180) / 360 * w, (90 - north) / 180 * h,
                           (west + 180 + wide) / 360 * w, (90 - north + tall) / 180 * h)
                    tiles.append((z, x, y, jpeg(whole.resize((PX, PX), Image.Resampling.BOX if box[2] - box[0] > PX
                                                             else Image.Resampling.BICUBIC, box=box), 86)))
            report(0.85 + 0.15 * (top - z + 1) / (top + 1))
        TilePack.write(pack.path, tiles)
        self._packs.pop(e["id"], None)
        catalogue.note_installed(self.datasets, e["id"], file=f"maps/{pack.path.name}", tiles=len(tiles),
                                 bytes=pack.path.stat().st_size, sha256=downloads.sha256(pack.path))

    def _whole(self, e: dict[str, Any], report: Report) -> Image.Image:
        s = e["source"]
        width = PX * 2 ** ((e.get("base_levels") or e["levels"])[1] + 1)
        match s["type"]:
            case "image":
                raw = self.datasets / "maps" / (e["id"] + ".download")
                downloads.fetch(s["url"], raw, progress=report, expected=e.get("sha256"), patience=120)
                try:
                    im = Image.open(raw)
                    im.draft("RGB", (width, width // 2))  # lets the decoder shrink as it reads
                    return im.convert("RGB").resize((width, width // 2), Image.Resampling.BOX)
                finally:
                    raw.unlink()
            case "wms":
                return self._wms(e, s["size"], report)
            case "xyz":
                z = e["base_levels"][1]
                out = Image.new("RGB", (width, width // 2))
                total = 2 ** (2 * z + 1)
                for i in range(total):
                    x, y = i % 2 ** (z + 1), i // 2 ** (z + 1)
                    if im := self._source(e, z, x, y):
                        out.paste(im.convert("RGB"), (x * PX, y * PX))
                    report((i + 1) / total)
                return out
        raise Unavailable("This map cannot be fetched.")

    def _wms(self, e: dict[str, Any], width: int, report: Report) -> Image.Image:
        s, block = e["source"], 1024
        out = Image.new("RGB", (width, width // 2), UNSEEN)
        jobs = [(x, y) for y in range(0, width // 2, block) for x in range(0, width, block)]
        for i, (x, y) in enumerate(jobs):
            f = 360 / width
            box = f"{-180 + x * f},{90 - (y + block) * f},{-180 + (x + block) * f},{90 - y * f}"
            url = (f"{s['url']}&SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS={s['layers']}&STYLES=&SRS=EPSG:4326"
                   f"&BBOX={box}&WIDTH={block}&HEIGHT={block}&FORMAT=image/png&TRANSPARENT=TRUE")
            im = open_image(self.remote.get(url, attempts=6, seconds=90).content).convert("RGBA")
            a = np.asarray(im).copy()
            rgb = a[..., :3]
            a[(rgb.max(-1) < 3) | (rgb.min(-1) > 253), 3] = 0  # providers mark unseen ground black or white
            im = Image.fromarray(a)
            out.paste(im, (x, y), im)
            report((i + 1) / len(jobs))
        return out

    # -- clouds as they really were ---------------------------------------------------------------
    def clouds(self, day: date) -> tuple[bytes, dict[str, Any]]:
        """Cloud cover from the satellite picture of that day, as a grey map (white = cloud).

        For a day not yet photographed, the latest complete day stands in, and says so.
        """
        entry = catalogue.entry("earth-clouds")
        latest = (datetime.now(UTC) - timedelta(days=1, hours=6)).date()
        actual = min(day, latest)
        folder = self.datasets / "clouds"
        for back in range(4):
            d = actual - timedelta(days=back)
            layer = next((n for n, a, b in entry["source"]["layers"]
                          if date.fromisoformat(a) <= d and (b is None or d <= date.fromisoformat(b))), None)
            if layer is None:
                raise NoData("No satellite pictured the whole Earth's clouds on that date (they begin in July 2002).")
            f = folder / f"{d.isoformat()}.jpg"
            with self._making_clouds(d):
                if not f.exists():
                    try:
                        data = self._make_clouds(entry, layer, d)
                    except (Missing, NoData):
                        continue
                    folder.mkdir(parents=True, exist_ok=True)
                    write_whole(f, data)
                    kept = sorted(folder.glob("*.jpg"), key=lambda p: p.stat().st_mtime)
                    for old in kept[:-40]:
                        old.unlink()
            return f.read_bytes(), {"date": d.isoformat(), "exact": d == day, "layer": layer, "source": entry["id"]}
        raise Unavailable("The day's cloud pictures are not available yet.")

    def _make_clouds(self, e: dict[str, Any], layer: str, d: date) -> bytes:
        width, block = 4096, 1024
        ground = self.pack("earth-blue-marble")
        if not ground.exists:
            raise Unavailable("The base map of Earth is needed first.")
        clear = Image.new("RGB", (width, width // 2))
        for y in range(8):
            for x in range(tiling.columns(3, y)):
                north, west, tall, wide = tiling.box(3, x, y)
                t = open_image(ground.get(3, x, y) or b"")
                clear.paste(t.resize((int(wide / 360 * width), 256)), (int((west + 180) / 360 * width), y * 256))
        day = Image.new("RGB", (width, width // 2))
        for y in range(0, width // 2, block):
            for x in range(0, width, block):
                f = 360 / width
                url = (f"{e['source']['url']}?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS={layer}&STYLES="
                       f"&SRS=EPSG:4326&BBOX={-180 + x * f},{90 - (y + block) * f},{-180 + (x + block) * f},{90 - y * f}"
                       f"&WIDTH={block}&HEIGHT={block}&FORMAT=image/jpeg&TIME={d.isoformat()}")
                day.paste(open_image(self.remote.get(url, attempts=4, seconds=45).content).convert("RGB"), (x, y))
        a, c = np.asarray(day, "f4"), np.asarray(clear, "f4")
        seen = a.max(-1) > 6
        # between 50° south and north every place has daylight: anything dark there was not photographed
        h = width // 2
        band = seen[int(h * 40 / 180):int(h * 140 / 180)].mean()
        if band < (0.975 if "VIIRS" in layer else 0.80):
            raise NoData("That day's picture is incomplete.")
        white = a.min(-1)
        ground_white = c.min(-1)
        cloud = np.clip((white - ground_white - 28) / (215 - 0.75 * ground_white), 0, 1)
        colourful = (a.max(-1) - white) / (a.max(-1) + 1)
        cloud = cloud * np.clip(1.25 - 2.2 * colourful, 0, 1) * seen
        # the winter pole is dark and unseen: let the clouds thin out towards it instead of ending at an edge
        soft = np.asarray(Image.fromarray((seen * 255).astype("u1")).resize((512, 256), Image.Resampling.BOX)
                          .filter(ImageFilter.GaussianBlur(5)).resize((width, width // 2), Image.Resampling.BICUBIC), "f4") / 255
        cloud = cloud * np.clip((soft - 0.55) / 0.42, 0, 1)
        return jpeg(Image.fromarray((np.clip(cloud * 1.15, 0, 1) * 255).astype("u1")), 85)
