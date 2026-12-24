"""The stress solver against Lamé's exact answer, and honest verdicts on either side of the limit (A15 to A17)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

CCX = Path(sys.prefix) / "bin" / "ccx"
pytestmark = pytest.mark.skipif(not CCX.exists(), reason="no solver here")


def run(folder: Path, **inputs):
    (folder / "outputs").mkdir()
    base = {"youngs": 73.1e9, "poisson": 0.33, "yield": 395e6, "safety_factor": 1.5}
    (folder / "job.json").write_text(json.dumps({"inputs": {**base, **inputs}}))
    subprocess.run([sys.executable, "-m", "cortexa.workers.stress", str(folder)], env={**os.environ, "CCX": str(CCX), "PYTHONPATH": str(Path(__file__).parents[2] / "backend")},
                   check=False, capture_output=True, timeout=55)
    return json.loads((folder / "result.json").read_text())


def test_thick_cylinder(tmp_path):
    r = run(tmp_path, shape="lame", radius_m=0.1, length_m=0.05, wall_m=0.1, pressure_pa=100e6, youngs=210e9, poisson=0.3)
    assert r["check"]["ok"] and abs(r["check"]["expected"] - 166.667e6) < 1e3


@pytest.mark.parametrize(("wall", "outcome"), [(0.005, "within_limits"), (0.002, "exceeds_limit")])
def test_verdicts(tmp_path, wall, outcome):
    r = run(tmp_path, shape="tank", radius_m=1.8, length_m=8, wall_m=wall, pressure_pa=6e5)
    assert r["outcome"] == outcome and r["converged"]
    assert abs(r["headline"]["stress"] / r["headline"]["expected"] - 1) < 0.01


def test_a_ball_is_compared_with_the_formula_for_a_ball(tmp_path):
    """Error A26: it was compared with a cylinder, whose wall carries twice as much."""
    r = run(tmp_path, shape="tank", radius_m=1.8, length_m=3.6, wall_m=0.0105, pressure_pa=6e5)
    h = r["headline"]
    assert abs(h["stress"] / h["expected"] - 1) < 0.01 and abs(h["expected"] / (6e5 * 1.8 / (2 * 0.0105)) - 1) < 0.03


def test_a_short_tank_has_no_formula_and_says_so(tmp_path):
    r = run(tmp_path, shape="tank", radius_m=1.8, length_m=4.0, wall_m=0.01, pressure_pa=6e5)
    assert r["converged"] and "expected" not in r["headline"]
