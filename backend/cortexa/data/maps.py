"""Pictures of the ground: base maps kept on this computer, finer tiles streamed when wanted.

The engine asks for one simple thing — a 256-pixel picture of a tile — whatever the provider's
own arrangement is. Every answer names the catalogue entry it came from (A7).
"""

from __future__ import annotations

import io
import math
import threading
import warnings
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageFilter

from cortexa.core.errors import NoData, NotFound, Unavailable
from cortexa.data import catalogue, downloads, tiling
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


def open_image(data: bytes) -> Image.Image:
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        return im
    except (OSError, SyntaxError) as e:
        raise Unavailable("The picture arrived damaged.") from e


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
        if pieces := e["source"].get("pieces"):
            return [{"box": p["box"], "level": p["level"]} for p in pieces]
        return [{"box": a, "level": e["levels"][1]} for a in e.get("areas", [])]

    def pack(self, id: str) -> TilePack:
        if id not in self._packs:
            self._packs[id] = TilePack(self.datasets / "maps" / f"{id}.tiles")
        return self._packs[id]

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
        return joined.resize((PX, PX), Image.Resampling.BILINEAR, box=(0, top, w * n, top + share))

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
            got = np.where(cover > 0.1, 1 + (np.clip((theirs + 8) / (mine + 8), 0.55, 1.7) - 1) * 0.8, 1.0).astype("f4")
            with self._guard:
                if len(keep) > 60:
                    keep.clear()
                keep[key] = got
        box = self._crop(z, x, y, base, ax, ay)
        return np.dstack([np.asarray(Image.fromarray(got[..., c]).resize((PX, PX), Image.Resampling.BICUBIC, box=box)) for c in range(3)])

    # -- strips photographed in passing --------------------------------------------------
    def _strips(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        """What the close-ups add at this level to the picture of the level above.

        Each strip was taken in other light. Only the unevenness that the coarser level cannot show is taken from it
        (the strip divided by its own coarser version), so colour and brightness stay those of the global map.
        """
        here = [p for p in e["source"]["pieces"] if p["level"] >= z and tiling.meets(z, x, y, p["box"])]
        gain = None
        for p in here:  # coarse to fine: where strips overlap, the sharper one counts
            one = {**e, "source": {"type": "xyz", "url": e["source"]["url"].replace("{name}", p["name"])}, "levels": [0, p["level"]]}
            im = self._window(one, z, x, y)
            if im is None:
                continue
            up = self._up(z, x, y, 1)
            parent = self._window(one, z - 1, *up)
            if parent is None:
                continue
            a = np.asarray(im.convert("RGBA").resize((PX, PX)), "f4")
            box = self._crop(z, x, y, z - 1, *up)
            b = np.asarray(parent.convert("RGBA").resize((PX, PX)).resize((PX, PX), Image.Resampling.BICUBIC, box=box), "f4")
            seen = (a[..., 3] > 250) & (b[..., 3] > 250) & (a[..., :3].max(-1) > 2)
            if not seen.any():
                continue
            ratio = np.clip((a[..., :3].mean(-1) + 6) / (np.maximum(b[..., :3].mean(-1), 0) + 6), 0.5, 2.0)
            gain = np.where(seen, ratio, 1.0 if gain is None else gain)
        if gain is None:
            return None
        under = self._under(e["body"], z, x, y, z - 1)
        if under is None:
            return None
        return Image.fromarray(np.clip(np.asarray(under, "f4") * gain[..., None], 0, 255).astype("u1"))

    def _fine(self, e: dict[str, Any], z: int, x: int, y: int) -> Image.Image | None:
        if e["source"]["type"] == "mercator":
            return self._aerial(e, z, x, y)
        if e["source"]["type"] == "pieces":
            return self._strips(e, z, x, y)
        im = self._window(e, z, x, y)
        if im is None:
            return None
        base_level = e.get("detail_over")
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
                if len(keep) > 200:
                    keep.clear()
                keep[key] = got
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
            case "opal":
                return self._bands(e, width)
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

    def _bands(self, e: dict[str, Any], width: int) -> Image.Image:
        """Hubble's maps of Uranus and Neptune: the median colour of each latitude, unseen rows filled."""
        a = np.asarray(open_image(self.remote.get(e["source"]["url"], attempts=6, seconds=90).content).convert("RGB"), "f4")
        rows = np.median(a, axis=1)
        spread = (np.percentile(a, 90, axis=1) - np.percentile(a, 10, axis=1)).max(-1)
        good = np.where((rows.max(-1) > 25) & (spread < 60))[0]
        if len(good) < 20:
            raise Unavailable("This map is not usable.")
        good = good[(good >= good[0] + 4) & (good <= good[-1] - 4)]
        idx = np.arange(len(rows))
        full = np.stack([np.interp(idx, good, rows[good, c]) for c in range(3)], -1)
        full = full / full.max() * 225
        im = Image.fromarray(np.clip(full, 0, 255).astype("u1")[:, None, :].repeat(4, 1))
        return im.resize((width, width // 2), Image.Resampling.BICUBIC)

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
