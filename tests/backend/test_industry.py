"""The register as the program shows it (D-80)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from cortexa.core.errors import NotFound
from cortexa.industry.register import FIGURES, KINDS, STATUS, TYPES, regions, register, words

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import check_register  # noqa: E402


def test_every_word_of_the_register_has_a_name_on_screen():
    used = {k for names in check_register.VOCABULARY.values() for k in names}
    assert not used - set(FIGURES)
    assert set(KINDS) == check_register.KINDS
    assert set(STATUS) == check_register.STATUS
    assert set(TYPES) == check_register.PLACES


def test_figures_are_written_as_engineers_write_them():
    assert words(549000, "kg") == "549 t"
    assert words(104, "kg") == "104 kg"
    assert words(0.012, "kg/h") == "12 g/h"
    assert words(7605000, "N") == "7,605 kN"
    assert words(74.5e6, "N") == "74.5 MN"
    assert words(29650, "Pa") == "29.65 kPa"
    assert words(610, "Pa") == "610 Pa"
    assert words(-180, "°C") == "−180 °C"
    assert words(0.45, "m") == "45 cm"
    assert words(1958, "year") == "1958"
    assert words("2 to 3", "kg/h") == "2 to 3 kg/h"
    assert words(7605000, "N", beside=80.8e6) == "7.605 MN"  # side by side in one unit


def test_who_is_who():
    assert regions("US") == ["US"]
    assert regions("France and Germany") == ["EU"]
    assert regions("United States and Europe") == ["US", "EU"]
    assert regions("KZ (run by RU)") == ["RU"]
    assert regions("AE") == ["other"]
    assert regions("Antarctica (FR and IT)") == ["EU"]


def test_an_entry_shows_its_owner_its_parts_and_who_names_it():
    reg = register()
    f = reg.full("falcon-9")
    assert f["who"]["id"] == "spacex"
    assert f["stages"][0]["engine_name"].startswith("Merlin 1D")
    assert any(x["kind"] == "place" for x in f["named_by"])  # the pads it flies from
    height = next(x for x in f["figures"] if x["key"] == "height_m")
    assert height["text"] == "70 m"
    assert height["range"] == "70 m to 75.2 m"
    assert height["source"]["url"].startswith("https://")
    with pytest.raises(NotFound):
        reg.full("death-star")


def test_what_nobody_has_published_stays_empty():
    reg = register()
    empty = [(e["id"], x) for e in reg.entries.values() for x in reg.full(e["id"])["figures"] if x["basis"] == "not_published"]
    assert len(empty) > 30
    assert all(x["value"] is None and x["text"] == "Not published" and x["source"] is None for _, x in empty)


def test_searching_and_comparing():
    reg = register()
    assert reg.search("starship")[0]["id"].startswith("starship")
    assert "plasma-co2-splitting" in [e["id"] for e in reg.search("carbon dioxide plasma")]
    assert any(e["id"] == "falcon-9" for e in reg.search("spacex rocket falcon"))
    assert reg.search("   ") == []
    c = reg.compare(["falcon-9", "long-march-5"])
    assert [e["id"] for e in c["entries"]] == ["falcon-9", "long-march-5"]
    assert all(len(r["cells"]) == 2 for r in c["rows"])
    assert any(r["key"] == "payload_leo_kg" for r in c["rows"])


def test_every_place_stands_on_a_world_that_exists():
    places = [e for e in register().all() if e["kind"] == "place"]
    assert len(places) > 150
    assert {e["body"] for e in places} == {"earth", "moon", "mars"}


def test_the_towers_of_the_pads_reach_the_picture_and_the_page():
    from cortexa.industry.register import register

    r = register()
    for id, pad, name, h in (("ksc", "lc-39b", "Lightning tower", 178.9), ("ccsfs", "lc-36", "Launch tower", 175.0), ("starbase", "pad-2", "Integration tower 2", 144.5), ("kourou", "ela-4", "Mobile gantry", 90)):
        brief = next(p for p in r.brief(r.get(id))["pads"] if p["id"] == pad)
        assert any(w["name"] == name and w["h"] == h for w in brief["works"]) and "note" not in brief["works"][0]
        full = next(p for p in r.full(id)["pads"] if p["id"] == pad)
        t = next(t for t in full["towers"] if t["label"].startswith(name))
        assert t["value"] == h and t["source"]["url"].startswith("https://") and "works" not in full
