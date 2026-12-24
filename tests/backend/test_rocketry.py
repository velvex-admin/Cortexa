"""Engines and rockets against real ones, and flights with a failure chosen for the test."""

from __future__ import annotations

import numpy as np
import pytest
from conftest import needs_data

from cortexa.astro import frozen
from cortexa.core.errors import CortexaError
from cortexa.flight import plan
from cortexa.geometry import recipe, rocket_shape
from cortexa.industry.register import register
from cortexa.rocketry import engines, rockets
from cortexa.simulation import trials

# published figures: chamber pressure (bar), nozzle, seconds in vacuum and at sea level
REAL = [
    ("Merlin 1D", "kerosene", "simple", 97, 16, 311, 282), ("Merlin Vacuum", "kerosene", "simple", 97, 165, 348, None), ("F-1", "kerosene", "simple", 70, 16, 304, 263),
    ("RD-180", "kerosene", "strong", 267, 36.9, 338, 311), ("Raptor 2", "methane", "strong", 300, 34, 347, 327), ("RS-25", "hydrogen", "strong", 206, 69, 452, 366),
    ("Vulcain 2", "hydrogen", "simple", 117, 58, 431, None), ("J-2", "hydrogen", "simple", 52.6, 27.5, 421, None), ("RL10B-2", "hydrogen", "strong", 44, 285, 465.5, None),
    ("RL10A-4-2", "hydrogen", "strong", 42, 84, 450.5, None), ("AJ10-118K", "storable", "none", 9, 65, 320, None), ("Apollo service engine", "storable", "none", 7, 62.5, 314, None),
]


@pytest.mark.parametrize("name, fuel, feed, bar, nozzle, vacuum, sea", REAL, ids=[r[0] for r in REAL])
def test_real_engines_are_met_within_four_percent(name, fuel, feed, bar, nozzle, vacuum, sea):
    e = engines.figures({"fuel": fuel, "feed": feed, "pressure_bar": bar, "throat_m": 0.25, "nozzle": nozzle})
    assert e["isp_vac_s"] == pytest.approx(vacuum, rel=0.04)
    if sea:
        assert e["isp_sea_s"] == pytest.approx(sea, rel=0.04)
        assert e["works_at_sea"]


def test_a_nozzle_for_space_does_not_work_at_sea_level():
    ready = {e["id"]: engines.figures(e) for e in engines.READY}
    assert ready["kerosene-medium"]["works_at_sea"] and not ready["kerosene-space"]["works_at_sea"] and not ready["hydrogen-space"]["works_at_sea"]
    with pytest.raises(CortexaError):
        engines.clean({"fuel": "kerosene", "feed": "none", "pressure_bar": 90, "throat_m": 0.2, "nozzle": 16})


# engines of the register whose fuel, feed and nozzle are known: id, fuel, feed, nozzle
ENGINES = [("merlin-1d", "kerosene", "simple", 16), ("f-1", "kerosene", "simple", 16), ("rd-191", "kerosene", "strong", 37), ("yf-100", "kerosene", "strong", 35), ("raptor-3", "methane", "strong", 34),
           ("rs-25", "hydrogen", "strong", 69), ("j-2", "hydrogen", "simple", 27.5), ("vinci", "hydrogen", "simple", 240), ("le-9", "hydrogen", "simple", 37), ("ce-20", "hydrogen", "simple", 100),
           ("vulcain-2-1", "hydrogen", "simple", 60), ("yf-20b", "storable", "simple", 12.7), ("rd-0124", "kerosene", "strong", 82), ("rl10c", "hydrogen", "simple", 155)]


def test_engines_weigh_between_half_and_double_of_the_mean():
    """The scatter of real engines is that wide; the mean must lie in its middle, not at its edge (A19)."""
    off = []
    for id, fuel, feed, nozzle in ENGINES:
        f = register().get(id)["figures"]
        want, bar = f["thrust_vac_n"]["value"], min((f.get("chamber_bar") or {}).get("value") or 60, engines.FEEDS[feed].highest)
        low, high = 0.02, 1.2
        for _ in range(40):  # the throat that gives the published thrust
            mid = (low + high) / 2
            try:
                more = engines.figures({"fuel": fuel, "feed": feed, "pressure_bar": bar, "throat_m": mid, "nozzle": nozzle})["thrust_vac_n"] > want
            except CortexaError:
                more = True
            low, high = (low, mid) if more else (mid, high)
        off.append(np.log(engines.figures({"fuel": fuel, "feed": feed, "pressure_bar": bar, "throat_m": low, "nozzle": nozzle})["mass_kg"] / f["mass_kg"]["value"]))
    assert np.abs(off).max() < np.log(2.2) and abs(np.mean(off)) < 0.15


def test_stages_weigh_about_what_real_ones_do():
    """Published empty masses of real stages, with their own engines taken out and put back (A19)."""
    fuels = {"rd-180": "kerosene", "f-1": "kerosene", "j-2": "hydrogen", "rs-25": "hydrogen", "vinci": "hydrogen", "vulcain-2-1": "hydrogen", "ce-20": "hydrogen", "rd-191": "kerosene", "yf-20b": "storable", "rl10b-2": "hydrogen"}
    off = {}
    for id in ("atlas-v-n22", "saturn-v", "sls-block-1", "ariane-62", "angara-a5", "long-march-2f", "lvm3"):
        e = register().get(id)
        above = 0.0
        for s in reversed(e["stages"]):
            f = {k: v["value"] for k, v in s["figures"].items()}
            if s["engine"] in fuels and s["figures"]["dry_mass_kg"]["basis"] in ("published", "measured"):
                fuel, r = engines.FUELS[fuels[s["engine"]]], f["diameter_m"] / 2
                body = rockets._body(f["propellant_kg"], fuel, 3, f["propellant_kg"] / fuel.density / 0.96, r, 0.0 if s["role"] == "booster" else above)
                off[f"{id} {s['name']}"] = (body + s["engines"] * register().get(s["engine"])["figures"]["mass_kg"]["value"]) / f["dry_mass_kg"] - 1
            above += f["dry_mass_kg"] + f["propellant_kg"]
    assert len(off) >= 12 and max(map(abs, off.values())) < 0.45, off
    assert abs(np.mean(list(off.values()))) < 0.12


def test_what_was_never_built_is_said():
    with pytest.raises(CortexaError, match="F-1"):
        engines.figures({"fuel": "methane", "feed": "strong", "pressure_bar": 330, "throat_m": 1.0, "nozzle": 34})
    s = rockets.start()
    s["stages"][0]["engine"] = {"fuel": "hydrogen", "feed": "strong", "pressure_bar": 320, "throat_m": 0.2, "nozzle": 60}
    assert any("cooled" in h for h in rockets.work_out(s)["hints"])


def test_circles_fit_without_touching():
    for n in range(1, 38):
        room = 0.5 * 1.05 * (2.2 * n**0.5 + 0.4)
        rings = rockets.arrange(n, 0.5, room)
        assert rings and sum(k for k, _ in rings) == n
        at = [(ring * np.cos(2 * np.pi * i / k), ring * np.sin(2 * np.pi * i / k)) for k, ring in rings for i in range(k)]
        assert all(np.hypot(*p) + 0.5 <= room + 1e-6 for p in at)
        assert all(np.hypot(p[0] - q[0], p[1] - q[1]) > 0.98 for i, p in enumerate(at) for q in at[:i])
    assert rockets.arrange(9, 1.0, 2.0) is None


def boosted(kind="solid", n=2):
    s = rockets.start()
    s["boosters"] = {"kind": kind, "count": n, "propellant_kg": 130e3, "diameter": 2.0 if kind == "solid" else 3.0, "engine": s["stages"][0]["engine"] if kind == "liquid" else None, "engines": 4}
    return s


def test_boosters_burn_together_with_the_stage_between_them():
    s = boosted()
    f, plain = rockets.work_out(s), rockets.work_out(rockets.start())
    assert not f["problems"] and len(f["phases"]) == 3 and f["phases"][0]["drops"] == "boosters"
    burnt = sum(p["propellant_kg"] for p in f["phases"])
    assert burnt == pytest.approx(380e3 + 92e3 + 260e3)
    assert f["phases"][0]["thrust_vac_n"] > plain["phases"][0]["thrust_vac_n"] and f["speed_ms"] > plain["speed_ms"]


@pytest.mark.parametrize("spec", [rockets.start(), boosted(), boosted("liquid", 4)], ids=["plain", "solid", "liquid"])
def test_every_rocket_has_a_shape_that_matches_its_figures(spec):
    f = rockets.work_out(spec)
    r = rocket_shape.recipe(spec, f)
    parts = recipe.resolve(r)
    facts = recipe.facts(r)
    assert facts["stages"][0]["name"] in ("Stage 1", "Boosters") and facts["own_works"]
    tops = [p["at"][2] + p["size"].get("height", 0) for p in parts]
    assert max(tops) == pytest.approx(f["height_m"], abs=0.3)
    assert any(p["id"].startswith("nose_") for p in parts) and any(p["id"].startswith("cargo_") for p in parts)
    assert any(p["id"].startswith("booster_") for p in parts) == bool(spec["boosters"])


def fly(shared, spec, load=5000.0, fault=None):
    return plan.fly(shared.astro, shared.astro.et(frozen.ARRANGEMENT), {"rocket": {"facts": rockets.facts(spec, rockets.work_out(spec)), "name": "Own rocket", **({"fault": fault} if fault else {})},
                    "pad": {"world": "earth", "latitude": 28.6, "longitude": -80.6, "height": 3.0}, "payload_kg": load, "steps": []})


@needs_data
def test_what_is_let_go_comes_down_and_the_nose_opens_above_the_air(shared):
    o = fly(shared, boosted())
    assert o["ok"], o["why"]
    c, up = o["climb"], o["stretches"][0]
    assert [d["part"] for d in c["dropped"]] == [0, 1, "fairing"] and all(d["lands"] for d in c["dropped"][:2])
    for d in c["dropped"]:
        assert len(d["t"]) == len(d["path"])
        here = [np.interp(d["t0"], up["t"], axis) for axis in zip(*up["path"], strict=True)]
        assert np.linalg.norm(np.subtract(d["path"][0], here)) < 1e3  # it starts where the rocket is
    i = next(k for k, t in enumerate(up["t"]) if t >= c["nose_off_s"])
    assert 80e3 < up["height"][i] < 160e3


@needs_data
def test_one_engine_of_nine_can_be_spared_and_the_only_one_cannot(shared):
    whole, hurt = fly(shared, rockets.start()), fly(shared, rockets.start(), fault={"stage": 0, "share": 0.4})
    assert whole["ok"] and hurt["ok"] and hurt["climb"]["margin_ms"] < whole["climb"]["margin_ms"]
    alone = fly(shared, rockets.start(), fault={"stage": 1, "share": 0.4})
    assert not alone["ok"] and alone["why"]


def test_the_same_trial_always_gives_the_same_answer_and_names_its_limit(db, store, project):
    """D-81: nothing is left to chance, and what fails says which published limit it broke."""
    t = trials.Trials(db, store)
    e = {"fuel": "methane", "feed": "strong", "pressure_bar": 320, "throat_m": 0.2, "nozzle": 30}
    burns = [t.burn(project_id=project["id"], name="A", spec=e, seconds=100) for _ in range(3)]
    assert {b["verdict"] for b in burns} == {"holds"} and len({b["metrics"]["headline"]["thrust"] for b in burns}) == 1
    thin, strong = (t.squeeze(project_id=project["id"], name="B", spec=rockets.start() | {"margin": m}) for m in (1.2, 1.4))
    assert thin["verdict"] != "holds" and "NASA-STD-5001B" in thin["assessment"]["summary"]
    assert strong["verdict"] == "holds"
