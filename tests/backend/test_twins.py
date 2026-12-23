"""The browser and the server must agree about tiles and places: each has its own copy of the formulas.

tests/twins.json holds the server's answers. This test checks the file is current; the engine's test
checks its own answers against the same file. After a deliberate change: python tests/backend/test_twins.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
FILE = ROOT / "tests" / "twins.json"


def answers() -> dict:
    from cortexa.core import geo
    from cortexa.data import tiling

    tiles = [(z, y) for z in range(15) for y in sorted({0, 1, 2, 3, 2**z // 9, 2**z // 5, 2**z // 3, 2**z // 2, 2**z - 1}) if y < 2**z]
    points = [(0.0, 0.0, 0.0), (31.95, 35.93, 800.0), (-89.45, -137.3, 1200.0), (78.0, 179.5, -40.0), (89.9999, 3.0, 5.0)]
    worlds = {"earth": (6378136.6, 6356751.9), "mars": (3396190.0, 3376200.0), "moon": (1737400.0, 1737400.0)}
    return {
        "reduction": [[z, y, tiling.reduction(z, y)] for z, y in tiles],
        "place": [[b, a, c, list(p), [float(v) for v in geo.place(b, a, c, *p)]] for b, (a, c) in worlds.items() for p in points],
        "offset": [[1737400.0, p[0], p[1], 300.0, -450.0, list(geo.offset(1737400.0, p[0], p[1], 300.0, -450.0))] for p in points],
    }


def test_the_shared_answers_are_current():
    assert json.loads(FILE.read_text()) == json.loads(json.dumps(answers()))


if __name__ == "__main__":
    FILE.write_text(json.dumps(answers()) + "\n")
