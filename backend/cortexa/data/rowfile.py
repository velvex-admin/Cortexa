"""Very large pictures and height maps that lie on a server row after row: only the piece that is wanted is read (D-94).

The finest measured ground of the Moon and Mars is published as single files of up to 50 GB, uncompressed. Such a file need not be kept: the
rows of a piece are asked for one by one, or in whole blocks where the rows are short.
"""

from __future__ import annotations

import bisect
import itertools
import math
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np
from scipy import ndimage

from cortexa.core import machine
from cortexa.data.alone import Alone
from cortexa.data.remote import Remote

BLOCK = 256  # rows looked after together
WIDTH = 16_384  # bytes of a row fetched at once from storage built for many small requests: the pieces beside it then need nothing new
BAND = 2_500_000  # bytes of whole rows fetched at once from the archives' own servers, which ask for few requests
KEPT = machine.at_hand()  # bytes held in memory

_rows: OrderedDict[tuple[str, int, int], np.ndarray] = OrderedDict()  # address, row, part of the row
_guard, _alone, _held = threading.Lock(), Alone(120), [0]
_bands = ThreadPoolExecutor(4, thread_name_prefix="bands")


def _start(s: dict[str, Any], row: int) -> int:
    """Where a row begins in the file. Some files hold a few rows out of their order: `runs` names where each stretch begins."""
    wide = s["cols"] * np.dtype(s["dtype"]).itemsize
    if runs := s.get("runs"):
        first, at = runs[bisect.bisect_right(runs, [row, 1 << 62]) - 1]
        return at + (row - first) * wide
    return s["skip"] + row * wide


def length(s: dict[str, Any]) -> int:
    """Bytes from the beginning of the file to the end of its last row."""
    ends = [r[0] - 1 for r in s.get("runs", [])[1:]] + [s["rows"] - 1]
    return max(_start(s, r) for r in ends) + s["cols"] * np.dtype(s["dtype"]).itemsize


def _pole(s: dict[str, Any], lat: np.ndarray, lon: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Row and column of points on a map drawn on a plane at a pole (polar stereographic), true to scale at the latitude `true`."""
    e2 = 1 - (s.get("polar_radius", s["radius"]) / s["radius"]) ** 2
    side, e, turn = math.copysign(1.0, s["pole"]), math.sqrt(e2), np.radians(lon - s["middle"])
    la = np.arctan(np.tan(np.radians(lat) * side) / (1 - e2))
    t = np.tan(np.pi / 4 - la / 2) / ((1 - e * np.sin(la)) / (1 + e * np.sin(la))) ** (e / 2)
    scale = (1 + math.sin(math.radians(abs(s.get("true", 90.0))))) / math.sqrt((1 + e) ** (1 + e) * (1 - e) ** (1 - e))
    rho = s["radius"] * scale * t
    return (s["top"] + side * rho * np.cos(turn)) / s["pixel"] - 0.5, (rho * np.sin(turn) - s["left"]) / s["pixel"] - 0.5


def spot(s: dict[str, Any], lat: np.ndarray, lon: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Row and column (as fractions, 0 the middle of the first) of latitudes and longitudes in degrees."""
    if s.get("degrees"):
        return (s["top"] - lat) / s["pixel"] - 0.5, (lon - s["left"]) / s["pixel"] - 0.5
    r = s["radius"]
    east = (lon - s.get("middle", 0.0) + 180.0) % 360.0 - 180.0
    return (s["top"] - r * np.radians(lat)) / s["pixel"] - 0.5, (r * math.cos(math.radians(s.get("true", 0.0))) * np.radians(east) - s["left"]) / s["pixel"] - 0.5


def box(s: dict[str, Any]) -> list[float]:
    """South, west, north, east of the whole file, in degrees."""
    if "box" in s:
        return s["box"]
    if s.get("degrees"):
        return [s["top"] - s["rows"] * s["pixel"], s["left"], s["top"], s["left"] + s["cols"] * s["pixel"]]
    r, wide = s["radius"], s["radius"] * math.cos(math.radians(s.get("true", 0.0)))
    west = math.degrees(s["left"] / wide) + s.get("middle", 0.0)
    east = math.degrees((s["left"] + s["cols"] * s["pixel"]) / wide) + s.get("middle", 0.0)
    west, east = ((v + 180) % 360 - 180 for v in (west, east))
    return [math.degrees((s["top"] - s["rows"] * s["pixel"]) / r), west, math.degrees(s["top"] / r), east]


def _cut(s: dict[str, Any]) -> tuple[int, int]:
    """Rows and columns that are fetched and looked after together."""
    size = np.dtype(s["dtype"]).itemsize
    if "amazonaws.com" in s["url"] and s["cols"] * size > WIDTH:
        return BLOCK, WIDTH // size
    return max(16, min(BLOCK, BAND // (s["cols"] * size))), s["cols"]


def _part(remote: Remote, s: dict[str, Any], rows: list[int], part: int, tall: int, wide: int) -> dict[int, np.ndarray]:
    """One part of some rows of the same block, from memory if it was wanted a moment ago."""
    kind = np.dtype(s["dtype"])
    size, url = kind.itemsize, s["url"]
    with _alone((url, rows[0] // tall, part)):
        out: dict[int, np.ndarray] = {}
        with _guard:
            for r in rows:
                if (got := _rows.get((url, r, part))) is not None:
                    _rows.move_to_end((url, r, part))
                    out[r] = got
        missing = [r for r in rows if r not in out]
        if not missing:
            return out
        whole = s["cols"] <= wide
        if whole:
            first = missing[0] // tall * tall
            missing = list(range(first, min(first + tall, s["rows"])))
        count = min(wide, s["cols"] - part * wide)
        if whole:
            cuts = [missing[0], *(r[0] for r in s.get("runs", []) if missing[0] < r[0] <= missing[-1]), missing[-1] + 1]
            data = b"".join(remote.singles(url, [(_start(s, m), (n - m) * count * size) for m, n in itertools.pairwise(cuts)]))
            new = dict(zip(missing, np.frombuffer(data, kind).reshape(len(missing), count), strict=True))
        else:
            spans = [(_start(s, r) + part * wide * size, count * size) for r in missing]
            new = {r: np.frombuffer(b, kind) for r, b in zip(missing, remote.singles(url, spans), strict=True)}
        with _guard:
            for r, x in new.items():
                _rows[url, r, part] = x
                _held[0] += x.nbytes
            while _held[0] > KEPT and len(_rows) > 1:
                _held[0] -= _rows.popitem(last=False)[1].nbytes
        return out | new


def read(remote: Remote, s: dict[str, Any], rows: list[int], first: int, last: int) -> np.ndarray:
    """The columns `first` to `last` of the named rows, as they stand in the file."""
    tall, wide = _cut(s)
    lines: dict[int, list[np.ndarray]] = {r: [] for r in rows}
    groups: dict[int, list[int]] = {}
    for r in rows:
        groups.setdefault(r // tall, []).append(r)
    for part in range(first // wide, last // wide + 1):
        for got in _bands.map(lambda group, part=part: _part(remote, s, group, part, tall, wide), groups.values()) if len(groups) > 1 else [_part(remote, s, rows, part, tall, wide)]:
            for r in lines:
                if r in got and len(lines[r]) < part - first // wide + 1:
                    lines[r].append(got[r])
    left = first // wide * wide
    return np.stack([np.concatenate(lines[r])[first - left:last - left + 1] for r in rows])


def sample(remote: Remote, s: dict[str, Any], lat: np.ndarray, lon: np.ndarray, *, most: int = 512) -> np.ndarray | None:
    """Values on the grid spanned by the axes `lat` (north first) and `lon`; NaN where the file has none. None: nothing here at all.
    Where the file is finer than the grid, what lies between is averaged, from at most `most` rows."""
    if "pole" in s:
        return _slanted(remote, s, lat, lon, most)
    r, c = spot(s, lat, lon)
    inside_r, inside_c = (r > -0.5) & (r < s["rows"] - 0.5), (c > -0.5) & (c < s["cols"] - 0.5)
    if not inside_r.any() or not inside_c.any():
        return None
    fine_r = max(1.0, float(abs(r[-1] - r[0]) / max(len(r) - 1, 1)))
    fine_c = max(1.0, float(abs(c[-1] - c[0]) / max(len(c) - 1, 1)))
    r0, r1 = int(max(0, math.floor(r[inside_r].min() - fine_r / 2))), int(min(s["rows"] - 1, math.ceil(r[inside_r].max() + fine_r / 2)))
    c0, c1 = int(max(0, math.floor(c[inside_c].min() - fine_c / 2))), int(min(s["cols"] - 1, math.ceil(c[inside_c].max() + fine_c / 2)))
    step = 2 ** max(0, math.ceil(math.log2((r1 - r0 + 1) / most)))
    rows = list(range(r0 // step * step, r1 + 1, step))  # neighbouring pieces then share their rows
    if len(rows) == 1:
        rows = [max(0, r0 - 1), r0] if r0 else [0, 1]
    a = read(remote, s, rows, c0, c1).astype("f4")
    empty = ~np.isfinite(a) | (a <= s["none"]) if s.get("none") is not None else ~np.isfinite(a)
    if empty.all():
        return None
    if s.get("none") == 0:
        empty = _unseen(a, empty)
    a = np.where(empty, 0.0, a)
    weight = (~empty).astype("f4")
    out, sure = (_shrink(_shrink(x, (r - rows[0]) / step, fine_r / step, 0), c - c0, fine_c, 1) for x in (a, weight))
    with np.errstate(all="ignore"):
        out = np.where(sure > 0.98, out / np.maximum(sure, 1e-6), np.nan) * s.get("scale", 1.0)
    out[~inside_r, :] = np.nan
    out[:, ~inside_c] = np.nan
    return out


def _slanted(remote: Remote, s: dict[str, Any], lat: np.ndarray, lon: np.ndarray, most: int) -> np.ndarray | None:
    """The same from a map whose rows do not follow the parallels."""
    r, c = _pole(s, *np.meshgrid(lat, lon, indexing="ij"))
    r0, r1 = max(0, math.floor(r.min())), min(s["rows"] - 1, math.ceil(r.max()))
    c0, c1 = max(0, math.floor(c.min())), min(s["cols"] - 1, math.ceil(c.max()))
    if r1 <= r0 or c1 <= c0:
        return None
    apart = min(float(np.hypot(r[1, 0] - r[0, 0], c[1, 0] - c[0, 0])), float(np.hypot(r[0, 1] - r[0, 0], c[0, 1] - c[0, 0])))
    step = 2 ** max(0, math.floor(math.log2(max(1.0, apart))), math.ceil(math.log2((r1 - r0 + 1) / most)))
    r0, c0 = r0 // step * step, c0 // step * step
    lines = list(range(r0, min(r1 + step, s["rows"] - 1) + 1, step))
    a = read(remote, s, lines, c0, min(c1 + step, s["cols"] - 1))[:, ::step].astype("f4")
    if min(a.shape) < 2:
        return None
    a[~np.isfinite(a) | (a <= s["none"])] = np.nan
    rr, cc = (r - r0) / step, (c - c0) / step
    i, j = np.clip(np.floor(rr).astype(int), 0, a.shape[0] - 2), np.clip(np.floor(cc).astype(int), 0, a.shape[1] - 2)
    u, v = rr - i, cc - j
    out = (a[i, j] * (1 - v) + a[i, j + 1] * v) * (1 - u) + (a[i + 1, j] * (1 - v) + a[i + 1, j + 1] * v) * u
    out[(u < -0.01) | (u > 1.01) | (v < -0.01) | (v > 1.01)] = np.nan
    return None if np.isnan(out).all() else out * s.get("scale", 1.0)


def _unseen(a: np.ndarray, empty: np.ndarray) -> np.ndarray:
    """In these pictures 0 means both "not photographed" and "black". Around a shadow the picture darkens first; at the edge of a photograph it stops."""
    if not empty.any():
        return empty
    usual = float(np.median(a[~empty]))
    parts, count = ndimage.label(empty, np.ones((3, 3)))
    ring = ndimage.grey_dilation(parts, size=(3, 3)) * ~empty  # what stands around each part
    beside = ndimage.median(a, ring, np.arange(1, count + 1))
    black = np.concatenate([[False], np.nan_to_num(beside, nan=1e9) < usual * 0.55])
    outside = empty & ~black[parts]
    return ndimage.binary_dilation(outside, np.ones((3, 3)), iterations=3) if outside.any() else outside  # the outermost points are mixed with nothing


def _shrink(a: np.ndarray, at: np.ndarray, wide: float, axis: int) -> np.ndarray:
    """Values at the positions `at` along an axis: between two neighbours where the file is coarser, the mean of `wide` of them where it is finer."""
    n = a.shape[axis]
    at = np.clip(at, 0, n - 1)
    if wide <= 1.5:
        low = np.minimum(np.floor(at).astype(int), n - 2)
        share = (at - low).reshape((-1, 1) if axis == 0 else (1, -1)).astype("f4")
        return np.take(a, low, axis) * (1 - share) + np.take(a, low + 1, axis) * share
    sums = np.cumsum(a, axis, dtype="f8")
    sums = np.concatenate([np.zeros_like(np.take(sums, [0], axis)), sums], axis)
    low, high = np.clip(np.rint(at - wide / 2 + 0.5).astype(int), 0, n - 1), np.clip(np.rint(at + wide / 2 + 0.5).astype(int), 1, n)
    high = np.maximum(high, low + 1)
    count = (high - low).reshape((-1, 1) if axis == 0 else (1, -1))
    return ((np.take(sums, high, axis) - np.take(sums, low, axis)) / count).astype("f4")
