"""Development tool: turns two public catalogues into the two small sky files shipped with the game.

    python tools/build_sky.py <heasarc_bsc5p.tdat.gz> <milkyway linear array .npy>

stars.bin   one row per star, five 32-bit floats: J2000 unit vector, visual magnitude, B-V colour
milkyway.jpg  plate-carrée, 0h right ascension in the middle, right ascension increasing to the left
Sources and licences: catalogue/sky.json.
"""

import gzip
import sys
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "apps/web/public/sky"


def stars(source: Path) -> None:
    text = gzip.open(source, "rt", encoding="latin-1").read()
    head, data = text.split("<DATA>\n", 1)
    fields = [line[6:line.index("]")] for line in head.splitlines() if line.startswith("field[")]
    ra, dec, mag, bv = (fields.index(k) for k in ("ra", "dec", "vmag", "bv_color"))
    rows = []
    for line in data.splitlines():
        v = line.split("|")
        if len(v) < len(fields) or not (v[ra] and v[dec] and v[mag]):
            continue
        a, d = np.radians(float(v[ra])), np.radians(float(v[dec]))
        rows.append((np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d), float(v[mag]), float(v[bv] or 0.6)))
    out = np.array(sorted(rows, key=lambda r: r[3]), "<f4")
    (OUT / "stars.bin").write_bytes(out.tobytes())
    print(len(out), "stars; brightest", out[0])


def milky_way(source: Path) -> None:
    a = np.load(source)
    x = np.clip(a / 0.42, 0, 1) ** (1 / 2.2)
    Image.fromarray((x * 255).astype("u1")).save(OUT / "milkyway.jpg", quality=82, optimize=True)


if __name__ == "__main__":
    stars(Path(sys.argv[1]))
    milky_way(Path(sys.argv[2]))
