"""How many tracked objects fly at each height, and which of them can steer (D-122).

    python tools/derive/population.py <currentcat.tsv>     # writes backend/cortexa/orbit/population.json

Source: General Catalog of Artificial Space Objects (J. McDowell, planet4589.org/space/gcat), file tsv/derived/currentcat.tsv, licence CC-BY 4.0.
Each object is spread over the heights through which its orbit leads, by the time it spends there. Left out: what is lost, docked, attached or down.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[2] / "backend" / "cortexa" / "orbit" / "population.json"
EDGES = np.arange(150.0, 2201.0, 25.0)  # km
GONE = ("Lost", "Docked", "Attached", "Reentered", "Landed", "solar", "Deorbited", "Grappled", "Berthed")
EARTH = 6371.0
NETS = {"Kuiper": "Kuiper", "Qianfan": "Qianfan", "Guowang": "WHDW", "OneWeb": "OneWeb"}  # how their satellites are called in the catalogue


def rows(file: Path) -> tuple[str, list[dict[str, str]]]:
    head: list[str] = []
    date, out = "", []
    for line in file.read_text(encoding="utf8", errors="replace").splitlines():
        cells = [x.strip() for x in line.split("\t")]
        if line.startswith("#JCAT"):
            head = [x.strip("# ") for x in cells]
        elif line.startswith("#"):
            date = date or line.strip("# ").removeprefix("Updated ")
        elif len(cells) >= len(head):
            out.append(dict(zip(head, cells, strict=False)))
    return date, out


def number(x: str) -> float | None:
    try:
        return float(x)
    except ValueError:
        return None


def dense(objects: list[dict[str, str]]) -> list[float]:
    """Objects in each cubic kilometre, shell by shell."""
    n = np.zeros(len(EDGES) - 1)
    for o in objects:
        low, high = number(o["Perigee"]), number(o["Apogee"])
        if low is None or high is None or low > EDGES[-1] or high < EDGES[0]:
            continue
        a = (low + high) / 2 + EARTH
        e = max((high - low) / 2 / a, 1e-5)
        u = np.arccos(np.clip((1 - (EDGES + EARTH) / a) / e, -1, 1))
        n += np.diff(u - e * np.sin(u)) / np.pi  # the share of its time
    volume = 4 / 3 * np.pi * np.diff((EDGES + EARTH) ** 3)
    return [float(f"{x:.4g}") for x in n / volume]


def main() -> None:
    date, every = rows(Path(sys.argv[1]))
    there = [o for o in every if number(o["Perigee"]) is not None and not any(g in o["ExpandedStatus"] for g in GONE)]
    works = [o for o in there if o["Active"].startswith("A")]
    star = [o for o in works if "tarlink" in o["Name"]]
    steers = [o for o in works if "tarlink" not in o["Name"]]
    loose = [o for o in there if not o["Active"].startswith("A")]
    whole = [o for o in loose if o["Type"][:1] in ("P", "R")]
    OUT.write_text(json.dumps({"source": "GCAT (J. McDowell, planet4589.org/space/gcat), CC-BY 4.0", "state": date, "counts": {"loose": len(loose), "whole": len(whole), "steers": len(steers), "starlink": len(star)},
                               "km": ((EDGES[1:] + EDGES[:-1]) / 2).tolist(), "loose": dense(loose), "whole": dense(whole), "steers": dense(steers), "starlink": dense(star), "own": {k: dense([o for o in steers if o["Name"].startswith(n)]) for k, n in NETS.items()}}, indent=1).replace(",\n  ", ", ") + "\n")
    print(date, len(loose), len(whole), len(steers), len(star))


if __name__ == "__main__":
    main()
