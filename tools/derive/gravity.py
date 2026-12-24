"""Cuts the published gravity fields down to the degrees which a flight can feel (decision D-85).

    python tools/derive/gravity.py <working folder>

backend/cortexa/flight/gravity.json   Earth: EGM2008 to degree 12; the Moon: GRAIL gggrx_0660pm to degree 30; Mars: JGMRO-120F to degree 20.

The two fields of NASA are fetched. EGM2008 is behind a form: open http://icgem.gfz-potsdam.de/tom_longtime, take EGM2008
as a .gfc file and lay it into the working folder as egm08.gfc.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "backend/cortexa/flight/gravity.json"
GRAIL = "https://pds-geosciences.wustl.edu/grail/grail-l-lgrs-5-rdr-v1/grail_1001/shadr/gggrx_0660pm_sha.tab"
JGMRO = "https://pds-geosciences.wustl.edu/mro/mro-m-rss-5-sdp-v1/mrors_1xxx/data/shadr/jgmro_120f_sha.tab"
Field = tuple[float, float, dict[tuple[int, int], tuple[float, float]]]


def fetched(folder: Path, name: str, url: str) -> Path:
    f = folder / name
    if not f.exists():
        urllib.request.urlretrieve(url, f)
    return f


def of_nasa(f: Path, n: int) -> Field:
    lines = f.read_text(errors="ignore").splitlines()
    head = [float(x) for x in lines[0].split(",")]
    c = {}
    for line in lines[1:]:
        p = line.split(",")
        try:
            a, b, cos, sin = int(p[0]), int(p[1]), float(p[2]), float(p[3])
        except (ValueError, IndexError):
            continue
        if a <= n:
            c[(a, b)] = (cos, sin)
    return head[1] * 1e9, head[0] * 1e3, c


def of_icgem(f: Path, n: int) -> Field:
    c = {}
    for line in f.read_text(errors="ignore").splitlines():
        p = line.replace("d", "e").split() if line.startswith("gfc") else []
        if len(p) >= 5 and int(p[1]) <= n:
            c[(int(p[1]), int(p[2]))] = (float(p[3]), float(p[4]))
    return 0.3986004415e15, 6378136.3, c


def main(folder: Path) -> None:
    out = {}
    for world, (gm, radius, c), n, frame, name, url in (
        ("earth", of_icgem(folder / "egm08.gfc", 12), 12, "ITRF93", "EGM2008", "http://icgem.gfz-potsdam.de/tom_longtime"),
        ("moon", of_nasa(fetched(folder, "gggrx_0660pm_sha.tab", GRAIL), 30), 30, "MOON_PA", "GRAIL gggrx_0660pm", GRAIL),
        ("mars", of_nasa(fetched(folder, "jgmro_120f_sha.tab", JGMRO), 20), 20, "IAU_MARS", "JGMRO_120F", JGMRO),
    ):
        rows = [[v for b in range(a + 1) for v in c[(a, b)]] for a in range(2, n + 1)]
        out[world] = {"model": name, "source": url, "frame": frame, "gm": gm, "radius": radius, "degree": n, "normalised": rows}
    OUT.write_text("{\n" + ",\n".join(
        f'"{w}": {{' + ", ".join(f'"{k}": {json.dumps(v)}' for k, v in d.items() if k != "normalised")
        + ', "normalised": [\n' + ",\n".join(json.dumps(r) for r in d["normalised"]) + "\n]}" for w, d in out.items()) + "\n}\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
