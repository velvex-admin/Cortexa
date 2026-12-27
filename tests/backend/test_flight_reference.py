"""The flight core against real flights (D-83): Artemis II, Apollo 11, Saturn V, Perseverance, and the published loads of rockets."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from cortexa.astro.service import Astronomy
from cortexa.flight import reference
from cortexa.flight.ascent import Goal, Pad, most
from cortexa.flight.vehicle import from_register

DATA = os.environ.get("CORTEXA_TEST_DATA")
REGISTER = Path(__file__).parents[2] / "register"


@pytest.mark.parametrize("part", [f for _, f in reference.PARTS if f not in (reference.artemis, reference.halo_orbit, reference.lander, reference.on_the_way)], ids=lambda f: f.__name__)
def test_a_real_flight_is_reproduced(part):
    for c in part():
        assert c.agrees, f"{c.name}: {c.calculated:.3f} against {c.real:.3f} {c.unit}, allowed {c.allowed:.3f}"


@pytest.mark.skipif(not DATA, reason="needs the positions of the worlds")
@pytest.mark.parametrize("part", [reference.artemis, reference.halo_orbit, reference.lander, reference.on_the_way], ids=lambda f: f.__name__)
def test_what_needs_the_sky_is_reproduced(part):
    astro = Astronomy(Path(str(DATA)) / "datasets")
    try:
        for c in part(astro):
            assert c.agrees, f"{c.name}: {c.calculated:.3f} against {c.real:.3f} {c.unit}, allowed {c.allowed:.3f}"
    finally:
        astro.close()


def test_every_case_names_its_source():
    for c in reference.lunar_ascent() + reference.homecoming():
        assert c.source and c.allowed > 0 and c.unit


def entries() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in ("rockets-us", "rockets-world"):
        out.update({e["id"]: e for e in json.loads((REGISTER / f"{f}.json").read_text())["entries"]})
    return out


def test_the_published_load_of_falcon_nine_is_near():
    """The stage masses are outside estimates, and the company does not say what it holds back: the calculation gives about a seventh more."""
    e = entries()
    real = e["falcon-9"]["figures"]["payload_leo_kg"]["value"]
    kg, _ = most(from_register(e["falcon-9"], e, real), Pad("earth", 28.6, -80.6, 3), Goal(200e3, 28.6), first=real)
    assert abs(kg / real - 1) < 0.16, kg
