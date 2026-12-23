"""Shapes are exact, versions keep everything, files come in and go out (A10 to A12, A24)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from cortexa.core.errors import CortexaError
from cortexa.geometry import recipe
from cortexa.geometry.client import GeometryClient
from cortexa.geometry.designs import Designs
from cortexa.registry import assets


@pytest.fixture(scope="module")
def kernel(tmp_path_factory):
    k = GeometryClient(tmp_path_factory.mktemp("logs"))
    yield k
    k.close()


@pytest.fixture
def designs(db, store, kernel):
    return Designs(db, store, kernel)


def part(**k):
    return {"id": "a", "op": "add", "at": [0, 0, 0], "turn": [0, 0, 0], "look": "white", "repeat": None, **k}


def shape(*features, **parameters):
    return {**recipe.blank(), "parameters": parameters, "features": list(features)}


def test_volumes_are_exact(designs):
    tube = shape(part(type="cylinder", size={"radius": 3, "height": 5}), part(id="b", type="cylinder", op="cut", size={"radius": 2, "height": 5}))
    p = designs.build(tube)[0]["properties"]
    assert math.isclose(p["volume_m3"], math.pi * (9 - 4) * 5, rel_tol=1e-9)


def test_a_slider_changes_the_shape(designs):
    r = shape(part(type="box", size={"length": "w", "width": "w/2", "height": 2}), w={"label": "Width", "value": 4, "unit": "m", "min": 1, "max": 9, "step": 1})
    assert math.isclose(designs.build(r)[0]["properties"]["volume_m3"], 16, rel_tol=1e-9)
    assert math.isclose(designs.build(recipe.with_values(r, {"w": 8}))[0]["properties"]["volume_m3"], 64, rel_tol=1e-9)


@pytest.mark.parametrize("bad", ["__import__('os').system('true')", "open('/etc/passwd')", "w.__class__", "9**9**9", "1/0", "[1]"])
def test_a_formula_can_only_calculate(bad):
    with pytest.raises(CortexaError):
        recipe.evaluate(bad, {"w": 1.0})


def test_new_save_restore_and_export(designs, db, project):
    a = designs.new(project_id=project["id"], name="Shed")
    v1 = designs.save_version(a["id"], "first")
    with db.begin() as tx:
        r = v1["recipe"]
        r["features"][0]["size"]["height"] = 9
        assets.save_draft(tx, a["id"], r, v1["id"])
    v2 = designs.save_version(a["id"], "taller")
    assert (v1["number"], v2["number"]) == (1, 2)
    with pytest.raises(CortexaError):
        designs.save_version(a["id"], "nothing changed")
    with db.begin() as tx:
        assert assets.compare(tx, v1["id"], v2["id"])
    name, data, _ = designs.export(v2["id"], "step")
    assert name == "shed-v2.step" and data[:12] == b"ISO-10303-21"
    back = designs.bring_in(project_id=project["id"], filename=name, content=data, unit=None, source="", mass_kg=None)
    assert math.isclose(back["version"]["properties"]["volume_m3"], v2["properties"]["volume_m3"], rel_tol=1e-6)


def test_the_hangar_builds_once_per_size(designs):
    one, again, big = (designs.hangar_version("rover", s) for s in ({}, {}, {"size": 2}))
    assert one["id"] == again["id"] != big["id"]
    assert big["properties"]["size_m"][0] > 1.9 * one["properties"]["size_m"][0]


def test_stl_needs_a_unit_and_damaged_files_are_refused(designs, project):
    v = designs.hangar_version("rover")
    _, stl, _ = designs.export(v["id"], "stl")
    with pytest.raises(CortexaError) as e:
        designs.bring_in(project_id=project["id"], filename="r.stl", content=stl, unit=None, source="", mass_kg=None)
    assert e.value.detail["needs"] == "unit"
    got = designs.bring_in(project_id=project["id"], filename="r.stl", content=stl, unit="mm", source="", mass_kg=5)
    assert math.isclose(got["version"]["properties"]["size_m"][0], v["properties"]["size_m"][0], rel_tol=0.02)
    for name, junk in (("x.step", b"not a step file"), ("x.glb", b"glTF" + b"\0" * 40), ("x.stl", b"solid nothing"), ("x.exe", b"MZ")):
        with pytest.raises(CortexaError):
            designs.bring_in(project_id=project["id"], filename=name, content=junk, unit="mm", source="", mass_kg=None)


def test_changed_figures_make_a_new_version(designs, project):
    a = designs.new(project_id=project["id"], name="Shed")
    v = designs.save_version(a["id"])
    w = designs.set_facts(v["id"], {"mass_kg": 1234.0}, "weighed")
    assert w["number"] == 2 and w["properties"]["facts"]["mass_kg"] == 1234.0
    assert json.dumps(v["properties"]) != json.dumps(w["properties"])


@pytest.mark.parametrize("kind", sorted(recipe.SHAPES))
def test_every_shape_is_sound_and_counted_right(kind):
    """The limit on parts is checked before anything is built, so the count must agree with what is built."""
    f = {"id": "a", "type": kind, "op": "add", "size": {k: d for k, (_, d) in recipe.SHAPES[kind].items()}}
    r = {"schema_version": 1, "features": [f]}
    scope: dict = {}
    exec(recipe.script(r), scope)  # noqa: S102 (Cortexa's own text)
    solids = [s for _, _, s in scope["parts"]]
    assert len(solids) == recipe.pieces(kind, recipe.resolve(r)[0]["size"])
    assert all(s.is_valid and s.volume > 0 for s in solids)


def test_the_hangar_stays_within_the_limits():
    items = list((Path(__file__).resolve().parents[2] / "hangar").glob("*.json"))
    assert len(items) == 15
    for f in items:
        assert recipe.resolve(json.loads(f.read_text())["recipe"])
