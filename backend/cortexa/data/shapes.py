"""Reads the shapefiles the official gazetteers publish. Small, and only what Cortexa needs."""

from __future__ import annotations

import struct
import zipfile
from pathlib import Path
from typing import Any

import numpy as np


def _member(z: zipfile.ZipFile, suffix: str) -> bytes:
    return z.read(next(n for n in z.namelist() if n.lower().endswith(suffix)))


def attributes(archive: Path) -> list[dict[str, str]]:
    with zipfile.ZipFile(archive) as z:
        b = _member(z, ".dbf")
    count, head, width = struct.unpack_from("<IHH", b, 4)
    fields, o = [], 32
    while b[o] != 0x0D:
        fields.append((b[o:o + 11].split(b"\0")[0].decode(), b[o + 16]))
        o += 32
    out = []
    for i in range(count):
        p, row = head + i * width + 1, {}
        for name, size in fields:
            row[name.lower()] = b[p:p + size].decode("utf-8", "replace").replace("\0", "").strip()
            p += size
        out.append(row)
    return out


def geometry(archive: Path) -> list[list[np.ndarray]]:
    """For each record, its rings (or one single-point array), as longitude/latitude pairs."""
    with zipfile.ZipFile(archive) as z:
        b = _member(z, ".shp")
    out: list[list[np.ndarray]] = []
    o = 100
    while o < len(b):
        size = struct.unpack_from(">i", b, o + 4)[0] * 2
        p = o + 8
        kind = struct.unpack_from("<i", b, p)[0] % 10
        if kind == 1:
            out.append([np.frombuffer(b, "<f8", 2, p + 4).reshape(1, 2)])
        elif kind in (3, 5):
            parts, points = struct.unpack_from("<ii", b, p + 36)
            starts = [*struct.unpack_from(f"<{parts}i", b, p + 44), points]
            xy = np.frombuffer(b, "<f8", points * 2, p + 44 + 4 * parts).reshape(-1, 2)
            out.append([xy[a:c] for a, c in zip(starts, starts[1:], strict=False)])
        else:
            out.append([])
        o += 8 + size
    return out


def inside(rings: list[np.ndarray], lon: float, lat: float) -> bool:
    """Even-odd rule, so lakes and holes count as outside."""
    odd = False
    for r in rings:
        x, y = r[:, 0], r[:, 1]
        x2, y2 = np.roll(x, -1), np.roll(y, -1)
        cross = (y > lat) != (y2 > lat)
        if cross.any():
            at = x[cross] + (lat - y[cross]) / (y2[cross] - y[cross]) * (x2[cross] - x[cross])
            odd ^= bool((at > lon).sum() % 2)
    return odd


def label_point(rings: list[np.ndarray]) -> tuple[float, float]:
    """A place for the name: the middle of the largest piece."""
    def area(r: np.ndarray) -> float:
        x, y = r[:, 0], r[:, 1]
        return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2

    r = max(rings, key=area)
    x, y = r[:, 0], r[:, 1]
    k = x * np.roll(y, -1) - np.roll(x, -1) * y
    s = k.sum()
    if abs(s) < 1e-12:
        return float(x.mean()), float(y.mean())
    return float(((x + np.roll(x, -1)) * k).sum() / (3 * s)), float(((y + np.roll(y, -1)) * k).sum() / (3 * s))
