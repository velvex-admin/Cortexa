"""The walls of the owner's own rockets: strength against published tests, and what a climb does to them (D-119)."""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pytest

from cortexa.rocketry import rockets, walls

DATA = os.environ.get("CORTEXA_TEST_DATA")


def test_the_tested_tanks_come_out():
    assert all(c.agrees for c in walls.cases()), [(c.name, c.real, c.calculated) for c in walls.cases()]


def test_a_plain_cylinder_buckles_where_the_classic_formula_says():
    e, r, t = 70e9, 1.5, 0.003
    plain = walls.ideal(e, 0.3, r, 6.0, t, rib=1e-4, gap=40.0, thick=1e-4)
    assert plain == pytest.approx(e * t * t / r / np.sqrt(3 * (1 - 0.09)), rel=0.01)


def test_a_wall_grows_with_the_margin_and_with_the_width():
    a, b, c = (walls.wall("aluminium", m, r, 30, 2, 1030) for m, r in ((1.4, 1.85), (2.0, 1.85), (1.4, 5.0)))
    assert a["by"] == "weight" and b["skin_mm"] > 1.4 * a["skin_mm"] and c["by"] == "pressure" and b["bears_n_m"] > 1.9 * a["bears_n_m"]
    assert walls.wall("carbon", 1.4, 1.85, 30, 2, 1030) is None  # nothing is known of its strength here


def test_a_design_carries_its_walls():
    s = rockets.start()
    f = rockets.facts(s, rockets.work_out(s))
    assert all(x["wall"]["skin_mm"] > 1 for x in f["stages"]) and f["tall_m"] > 40


@pytest.mark.skipif(not DATA, reason="needs the positions of the worlds")
def test_a_weak_wall_ends_the_flight_and_a_strong_one_does_not():
    from cortexa.astro import frozen
    from cortexa.astro.service import Astronomy
    from cortexa.flight import plan
    a = Astronomy(Path(str(DATA)) / "datasets")
    pad = {"world": "earth", "latitude": 28.608, "longitude": -80.604, "height": 3, "name": "39A"}

    def fly(margin: float, load: float, sound: float | None = None) -> dict:
        s = rockets.start() | {"margin": margin, "metal": "steel"}
        r = {"facts": rockets.facts(s, rockets.work_out(s)), "name": "Own"} | ({"made": {"stages": {"0": {"wall": sound}, "1": {"wall": sound}}}} if sound else {})
        return plan.fly(a, a.et(frozen.ARRANGEMENT), {"rocket": r, "pad": pad, "payload_kg": load, "orbit": {"height_km": 200}, "steps": []})

    good, tight, worst = fly(1.8, 9000), fly(1.2, 9000), fly(1.2, 9000, 0.65)
    a.close()
    assert good["ok"] and max(w["buckling"] for w in good["marks"]["walls"]) < 0.8
    assert tight["ok"] and max(w["buckling"] for w in tight["marks"]["walls"]) > 1 and any("NASA" in n for n in tight["notes"])  # beyond the guide, but a sound wall holds
    assert not worst["ok"] and worst["kind"] == "buckled" and "Stage 1" in worst["why"] and plan.summary(worst, {"steps": []})[0] == "destroyed"
