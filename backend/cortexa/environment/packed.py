"""Tables that travel with the program, packed without loss: differences between neighbours, then xz.

A table of whole bytes over latitude and longitude changes little from one cell to the next, so the
differences pack a third smaller than the values themselves (D-85).
"""

from __future__ import annotations

import io
import lzma
from pathlib import Path

import numpy as np


def save(path: Path, tables: dict[str, np.ndarray]) -> None:
    out = {}
    for name, a in tables.items():
        if a.dtype.itemsize == 1 and a.ndim > 1:
            b = a.view(np.uint8)
            for axis in (-1, -2):
                b = np.diff(b, axis=axis, prepend=np.zeros_like(np.take(b, [0], axis=axis)))
            out[f"~{name}"] = b.view(a.dtype)
        else:
            out[name] = a
    held = io.BytesIO()
    np.savez(held, **out)  # type: ignore[arg-type]
    path.write_bytes(lzma.compress(held.getvalue(), preset=6))


def load(path: Path) -> dict[str, np.ndarray]:
    out = {}
    with np.load(io.BytesIO(lzma.decompress(path.read_bytes()))) as f:
        for name in f.files:
            a = f[name]
            if name.startswith("~"):
                b = a.view(np.uint8)
                for axis in (-2, -1):
                    b = np.cumsum(b, axis=axis, dtype=np.uint8)
                a, name = b.view(a.dtype), name[1:]
            out[name] = a
    return out
