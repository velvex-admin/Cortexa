"""The drawn shapes of the real industry: as tall as published, and each part in the place where the flight lets it go."""

from __future__ import annotations

import pytest

from cortexa.geometry import industry_shape, recipe
from cortexa.industry.craft import parts
from cortexa.industry.register import register
from cortexa.simulation.shelf import shelf

R = register()
FLYING = [r["id"] for r in shelf()["rockets"] if not r["problem"]]
# as published the stages leave no room for these: the picture is that much shorter or lower
SHORT = {"angara-a5": 2.2, "electron": 0.15}


@pytest.mark.parametrize("id", FLYING)
def test_a_rocket_is_as_tall_as_published(id):
    e = R.get(id)
    r = industry_shape.rocket(e)
    recipe.resolve(r)
    s = r["facts"]["stack"]
    top = s["nose"]["high"] if s["nose"] else s["top"]
    if (whole := e["figures"]["height_m"].get("value")) is not None:
        assert top == pytest.approx(whole, abs=SHORT.get(id, 0.1))
    main = [p for p in s["parts"] if not p["booster"]]
    assert [p["stage"] for p in s["parts"]] == sorted(p["stage"] for p in s["parts"]) or len(main) < len(s["parts"])
    for a, b in zip(main, main[1:], strict=False):
        assert b["low"] == pytest.approx(a["high"], abs=0.01), "one stage stands on the other"
    names = {f["id"].split("_")[0] for f in r["features"]}
    assert {p["id"].rstrip("_") for p in s["parts"]} <= names, "every stage can be let go"


@pytest.mark.parametrize("id", [c["id"] for c in shelf()["craft"]])
def test_every_part_of_a_craft_can_be_drawn(id):
    e = R.get(id)
    for i, p in enumerate(parts(e)):
        r = industry_shape.craft(e, i)
        recipe.resolve(r)
        size = r["facts"]["part"]
        assert 0.3 < size["high"] < 60 and 0.2 < size["radius"] < 30, p["name"]


def test_a_flight_wears_what_its_plan_names():
    ship = [dict(p) for c in shelf()["craft"] if c["id"] == "crew-dragon" for p in c["parts"]]
    out = industry_shape.outfit({"rocket": {"entry": R.get("falcon-9")}, "craft": ship, "waiting": {}}, R.get)
    assert out["rocket"]["url"].startswith("/shapes/rocket/falcon-9?fairing=0"), "a crew flies without a fairing"
    assert set(out["parts"]) == {p["name"] for p in ship}
    assert all(p["url"].startswith("/shapes/craft/crew-dragon/") for p in out["parts"].values())
    load = industry_shape.outfit({"rocket": {"entry": R.get("falcon-9")}, "payload_kg": 5000}, R.get)
    assert "fairing=1" in load["rocket"]["url"] and list(load["parts"]) == ["Cargo"]
